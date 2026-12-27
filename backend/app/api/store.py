import json
import os
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

from app.core.alerts import admit, queue
from app.core.audit import digest
from app.core.generator import Tx
from app.core.models import load
from app.core.policy import Policy

ART = Path(__file__).resolve().parents[3] / "artifacts"


def report():
    return json.loads((ART / "report.json").read_text())


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"])


def lock(c):
    c.execute("SELECT pg_advisory_xact_lock(71001)")


def audit(c, event):
    lock(c)
    row = c.execute("SELECT digest FROM audit_log ORDER BY seq DESC LIMIT 1").fetchone()
    prev = row[0] if row else "0" * 64
    return c.execute(
        "INSERT INTO audit_log(event,prev,digest) VALUES(%s,%s,%s) RETURNING seq",
        (Jsonb(event), prev, digest(prev, event)),
    ).fetchone()[0]


def policy_for(c, day):
    v, b, r, rules = c.execute(
        "SELECT version,budget,exploration,rules FROM policy_versions WHERE effective<=%s ORDER BY effective DESC LIMIT 1",
        (day,),
    ).fetchone()
    return Policy(
        b,
        r,
        v,
        tuple(
            sorted(
                rules.items(), key=lambda x: ["travel", "testing", "wake"].index(x[0])
            )
        ),
    )


def model_for(c):
    return load(
        ART,
        c.execute(
            "SELECT version FROM model_versions WHERE status='serving'"
        ).fetchone()[0],
    )


def switch(c, version, action, reason):
    lock(c)
    if action not in ("promotion", "rollback") or not reason.strip():
        raise ValueError("Decision and reason required")
    load(ART, version)
    previous = c.execute(
        "SELECT version FROM model_versions WHERE status='serving'"
    ).fetchone()
    if previous and previous[0] == version:
        raise ValueError("Already serving")
    prior = [
        e[0]["version"]
        for e in c.execute(
            "SELECT event FROM audit_log WHERE event->>'action' IN ('promotion','rollback')"
        )
    ]
    if action == "rollback" and version not in prior:
        raise ValueError("No earlier release")
    row = c.execute(
        "SELECT burden,post_shift FROM model_versions WHERE version=%s", (version,)
    ).fetchone()
    if not row or not row[0] or not row[1] or row[1]["start"] < 110:
        raise ValueError("Missing evaluation gate")
    seq = audit(c, dict(action=action, version=version, reason=reason))
    c.execute("UPDATE model_versions SET status='shadow' WHERE status='serving'")
    field = "promotion_ref" if action == "promotion" else "rollback_ref"
    c.execute(
        f"UPDATE model_versions SET status='serving',{field}=%s WHERE version=%s",
        (seq, version),
    )


def persist(c, q):
    lock(c)
    if c.execute("SELECT 1 FROM cases WHERE day=%s", (q["day"],)).fetchone():
        return False
    for case in q["cases"]:
        c.execute(
            "INSERT INTO cases(id,account,day,expected) VALUES (%s,%s,%s,%s)",
            (case["id"], case["account"], case["day"], case["expected"]),
        )
        for a in case["alerts"]:
            admit(a["reasons"])
            c.execute(
                "INSERT INTO alerts(id,account,case_id,model,policy,score,rank,source,reasons) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    a["id"],
                    case["account"],
                    case["id"],
                    q["model"],
                    q["policy"],
                    a["score"],
                    a["rank"],
                    a["source"],
                    Jsonb(a["reasons"]),
                ),
            )
        audit(c, case["audit"][0])
    audit(
        c,
        dict(
            action="scoring",
            day=q["day"],
            threshold=q["threshold"],
            policy=q["policy"],
            model=q["model"],
        ),
    )
    return True


def replay(c, day):
    lock(c)
    if c.execute("SELECT 1 FROM cases WHERE day=%s", (day,)).fetchone():
        return False
    start = (day - 1) * 86400
    rows = c.execute(
        "SELECT * FROM transactions WHERE ts<%s AND account IN (SELECT account FROM transactions WHERE ts>=%s AND ts<%s)",
        (start + 86400, start, start + 86400),
    )
    return persist(
        c,
        queue(
            day,
            [Tx(*r) for r in rows],
            model_for(c),
            policy_for(c, day),
            report()["seed"],
        ),
    )


def read_queue(c, day):
    event = c.execute(
        "SELECT event FROM audit_log WHERE event->>'action'='scoring' AND event->>'day'=%s",
        (str(day),),
    ).fetchone()
    if not event:
        raise LookupError("Replay this day first")
    q = event[0]
    p = policy_for(c, day)
    q.update(budget=p.budget, rate=p.exploration)
    cases = {
        r[0]: dict(
            id=r[0],
            account=r[1],
            day=day,
            expected=r[3],
            outcome=r[4],
            provenance=r[5],
            override=r[6],
            alerts=[],
            timeline=[],
            audit=[],
        )
        for r in c.execute(
            "SELECT * FROM cases WHERE day=%s ORDER BY expected DESC,id", (day,)
        )
    }
    from app.core.generator import CATEGORIES, CHANNELS

    for row in c.execute(
        """SELECT a.case_id,t.id,t.ts,t.cents,t.category,t.channel,a.score,a.rank,a.source,a.reasons,f.features FROM cases c JOIN alerts a ON c.id=a.case_id JOIN transactions t ON t.id=a.id JOIN feature_snapshots f ON f.id=t.id AND f.schema_version=a.model WHERE c.day=%s ORDER BY t.cents*a.score DESC""",
        (day,),
    ):
        k, i, ts, cents, cat, ch, s, rank, source, rr, f = row
        cases[k]["alerts"].append(
            dict(
                id=i,
                time=f"{ts // 3600 % 24:02d}:{ts // 60 % 60:02d}",
                amount=cents / 100,
                category=CATEGORIES[cat],
                channel=CHANNELS[ch],
                score=s,
                rank=rank,
                source=source,
                reasons=rr,
                median=f[19],
                sd=f[21],
            )
        )
    for k, ts, amount, cat in c.execute(
        "SELECT c.id,t.ts,t.cents,t.category FROM cases c CROSS JOIN LATERAL (SELECT * FROM transactions WHERE account=c.account AND ts<%s ORDER BY ts DESC,id DESC LIMIT 8) t WHERE c.day=%s ORDER BY t.ts,t.id",
        ((day - 1) * 86400, day),
    ):
        cases[k]["timeline"].append(
            dict(day=ts // 86400 + 1, amount=amount / 100, category=CATEGORIES[cat])
        )
    for (ev,) in c.execute(
        "SELECT event FROM audit_log WHERE event->>'case' = ANY(%s) ORDER BY seq",
        (list(cases),),
    ):
        cases[ev["case"]]["audit"].append(ev)
    q["cases"] = list(cases.values())
    return q


def decide(c, k, outcome, reason):
    lock(c)
    if outcome != "confirmed" and not reason.strip():
        raise ValueError("Provide a reason")
    row = c.execute("SELECT outcome FROM cases WHERE id=%s FOR UPDATE", (k,)).fetchone()
    if not row:
        raise LookupError("Unknown case")
    if row[0]:
        raise ValueError("Already reviewed")
    sources = [
        r[0] for r in c.execute("SELECT source FROM alerts WHERE case_id=%s", (k,))
    ]
    provenance = "exploration" if set(sources) == {"exploration"} else "alert"
    c.execute(
        "INSERT INTO dispositions(case_id,outcome,provenance,override) VALUES (%s,%s,%s,%s)",
        (k, outcome, provenance, reason),
    )
    c.execute(
        "UPDATE cases SET outcome=%s,provenance=%s,override=%s WHERE id=%s",
        (outcome, provenance, reason, k),
    )
    if reason:
        audit(c, dict(action="override", case=k, reason=reason))
    audit(c, dict(action="disposition", case=k, outcome=outcome, provenance=provenance))
    return dict(outcome=outcome, provenance=provenance)
