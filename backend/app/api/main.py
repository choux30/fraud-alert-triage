"""Read-only scores and explicitly authorized analyst actions."""

import os
import secrets
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import JSONResponse
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from app.core.alerts import score
from app.core.generator import Tx
from app.core.policy import RULES

from . import store as db

app = FastAPI(title="Tripwire • synthetic review only")


def allowed(key, name):
    expected = os.getenv(name, "")
    return bool(
        key and expected and secrets.compare_digest(key.encode(), expected.encode())
    )


def reader(x_api_key: str = Header(default="")):
    if not any(allowed(x_api_key, n) for n in ("READER_API_KEY", "WRITER_API_KEY")):
        raise HTTPException(401, "Reader key required")


def writer(x_api_key: str = Header(default="")):
    if not allowed(x_api_key, "WRITER_API_KEY") or allowed(x_api_key, "READER_API_KEY"):
        raise HTTPException(403, "Distinct writer key required")


@app.exception_handler(ValueError)
def conflict(request, exc):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(LookupError)
def missing(request, exc):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.get("/health")
def health():
    with db.connect() as c:
        if c.execute(
            "SELECT has_table_privilege(current_user,'ground_truth','SELECT')"
        ).fetchone()[0]:
            raise HTTPException(503, "Serving role too privileged")
    return {"status": "ok"}


@app.get("/queue", dependencies=[Depends(reader)])
def queue(day: int = Query(174, ge=1, le=180)):
    with db.connect() as c:
        return db.read_queue(c, day)


@app.get("/cases/{case_id}", dependencies=[Depends(reader)])
def case(case_id: str):
    with db.connect() as c:
        row = c.execute("SELECT day FROM cases WHERE id=%s", (case_id,)).fetchone()
        if not row:
            raise LookupError("Unknown case")
        return next(k for k in db.read_queue(c, row[0])["cases"] if k["id"] == case_id)


class Decision(BaseModel):
    outcome: Literal["confirmed", "legitimate", "inconclusive"]
    reason: str = Field("", max_length=500)


@app.post("/cases/{case_id}/disposition", dependencies=[Depends(writer)])
def disposition(case_id: str, body: Decision):
    with db.connect() as c:
        return db.decide(c, case_id, body.outcome, body.reason.strip())


class ScoreRequest(BaseModel):
    id: int = Field(gt=0)
    version: Literal["v1", "v2"] | None = None


@app.post("/score", dependencies=[Depends(reader)])
def scoring(body: ScoreRequest):
    with db.connect() as c:
        row = c.execute("SELECT * FROM transactions WHERE id=%s", (body.id,)).fetchone()
        if not row:
            raise LookupError("Unknown synthetic transaction")
        x = Tx(*row)
        history = [
            Tx(*r)
            for r in c.execute(
                "SELECT * FROM transactions WHERE account=%s AND (ts,id)<(%s,%s) ORDER BY ts,id",
                (x.account, x.ts, x.id),
            )
        ]
        m = db.load(db.ART, body.version) if body.version else db.model_for(c)
        p = db.policy_for(c, x.day)
        return dict(model=m["version"], policy=p.version, **score(x, history, m, p))


@app.post("/replay", dependencies=[Depends(writer)])
def replay(day: int = Query(ge=1, le=180)):
    with db.connect() as c:
        return dict(created=db.replay(c, day))


class Change(BaseModel):
    budget: int = Field(ge=1, le=500)
    exploration: float = Field(0.05, ge=0, le=0.5)
    effective: int = Field(ge=1, le=180)
    rules: list[Literal["travel", "testing", "wake"]] = ["travel", "testing", "wake"]
    reason: str = Field(min_length=1, max_length=500)


@app.post("/policy", dependencies=[Depends(writer)])
def policy(body: Change):
    with db.connect() as c:
        db.lock(c)
        v, last = c.execute(
            "SELECT max(version),max(effective) FROM policy_versions"
        ).fetchone()
        if (
            not body.reason.strip()
            or body.effective <= last
            or c.execute(
                "SELECT 1 FROM cases WHERE day>=%s", (body.effective,)
            ).fetchone()
        ):
            raise ValueError("A reason and an unscored future day are required")
        c.execute(
            "INSERT INTO policy_versions VALUES(%s,%s,%s,%s,'copy-1',%s,%s)",
            (
                v + 1,
                body.budget,
                body.exploration,
                Jsonb({k: RULES[k] for k in body.rules}),
                body.effective,
                body.reason,
            ),
        )
        db.audit(c, dict(action="policy", version=v + 1, reason=body.reason))
        return dict(version=v + 1)


class Release(BaseModel):
    version: Literal["v1", "v2"]
    action: Literal["promotion", "rollback"]
    reason: str = Field(min_length=1, max_length=500)


@app.post("/registry", dependencies=[Depends(writer)])
def release(body: Release):
    with db.connect() as c:
        db.switch(c, body.version, body.action, body.reason)
    return body


@app.get("/registry", dependencies=[Depends(reader)])
def registry():
    with db.connect() as c:
        return dict(
            models=[
                r[0]
                for r in c.execute(
                    "SELECT row_to_json(m) FROM model_versions m ORDER BY version"
                )
            ],
            policies=[
                r[0]
                for r in c.execute(
                    "SELECT row_to_json(p) FROM policy_ranges p ORDER BY version"
                )
            ],
            history=[
                r[0]
                for r in c.execute(
                    "SELECT event FROM audit_log WHERE event->>'action' IN ('promotion','rollback','policy') ORDER BY seq"
                )
            ],
        )


@app.get("/reports/{name}", dependencies=[Depends(reader)])
def reports(
    name: Literal["budget-curve", "adaptation", "blind-spot", "burden", "evidence"],
):
    r = db.report()
    keys = {
        "budget-curve": ["budget"],
        "adaptation": ["weeks", "shift", "models"],
        "blind-spot": ["blind", "comparison", "retraining"],
        "burden": ["burden"],
    }
    if name == "evidence":
        return r
    return dict(
        start=1 if name == "adaptation" else 138,
        end=180,
        generator=r["generator"],
        seed=r["seed"],
        active=r["active"],
        **{k: r[k] for k in keys[name]},
    )
