import os
import sys
from contextlib import contextmanager
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb

from app.api import store
from app.api.main import app
from app.core.audit import verify
from app.core.features import backfill
from app.core.generator import DAY, Tx

sys.path.insert(0, str(Path(__file__).parents[2] / "scripts"))
from bootstrap import initialize

pytestmark = pytest.mark.skipif(
    not os.getenv("DATABASE_URL"), reason="Requires a migrated PostgreSQL test database"
)


@pytest.fixture
def database(monkeypatch):
    with store.connect() as c:
        try:
            # Dedicated throwaway schema contents, rollback even after assertion failure.
            c.execute(
                "TRUNCATE accounts,model_versions,policy_versions,audit_log CASCADE"
            )
            initialize(c, store.report())
            c.execute("INSERT INTO accounts VALUES(1,1,false,false)")
            tx = [Tx(i, 1, (i - 1) * DAY, 1000 + i, 1, 1, 1, 2) for i in range(1, 17)]
            for x, f in zip(tx, backfill(tx)):
                c.execute("INSERT INTO transactions VALUES(%s,%s,%s,%s,%s,%s,%s,%s)", x)
                c.execute(
                    "INSERT INTO feature_snapshots(id,schema_version,features) VALUES(%s,'v1',%s)",
                    (x.id, Jsonb([None if v != v else v for v in f.tolist()])),
                )
            c.execute("SET LOCAL ROLE triage_api")

            @contextmanager
            def connection():
                with c.transaction():
                    yield c

            monkeypatch.setattr(store, "connect", connection)
            monkeypatch.setenv("READER_API_KEY", "r")
            monkeypatch.setenv("WRITER_API_KEY", "w")
            yield c
        finally:
            c.rollback()


def test_access(database):
    c = database
    for role in ("triage_api", "triage_train"):
        c.execute("RESET ROLE")
        c.execute(f"SET LOCAL ROLE {role}")
        with pytest.raises(psycopg.errors.InsufficientPrivilege), c.transaction():
            c.execute("SELECT * FROM ground_truth JOIN transactions USING(id)")


def test_flow(database):
    c = database
    t = TestClient(app)
    h = {"x-api-key": "w"}
    assert t.get("/health").json()["status"] == "ok"
    assert t.get("/queue").status_code == 401
    assert t.post("/replay?day=14", headers={"x-api-key": "r"}).status_code == 403
    scores = [t.post("/score", headers=h, json={"id": 14}).json() for _ in range(2)]
    assert (
        scores[0] == scores[1]
        and not c.execute("SELECT * FROM audit_log OFFSET 2").fetchone()
    )
    assert t.post("/replay?day=14", headers=h).json()["created"]
    assert not t.post("/replay?day=14", headers=h).json()["created"]
    q = t.get("/queue?day=14", headers=h).json()
    case = q["cases"][0]
    assert case["alerts"][0]["reasons"] == scores[0]["reasons"]
    path = "/cases/" + case["id"]
    assert t.get(path, headers=h).json() == case
    assert (
        t.post(
            path + "/disposition", headers=h, json={"outcome": "legitimate"}
        ).status_code
        == 409
    )
    assert (
        t.post(
            path + "/disposition",
            headers=h,
            json={"outcome": "legitimate", "reason": "Known device"},
        ).json()["provenance"]
        == "alert"
    )
    assert (
        t.post(
            path + "/disposition", headers=h, json={"outcome": "confirmed"}
        ).status_code
        == 409
    )
    for day, status in [(14, 409), (15, 200)]:
        assert (
            t.post(
                "/policy",
                headers=h,
                json={"effective": day, "budget": 100, "reason": "Staffing"},
            ).status_code
            == status
        )
    assert t.get("/queue?day=14", headers=h).json()["budget"] == 200
    for action, v in [("promotion", "v2"), ("rollback", "v1")]:
        assert (
            t.post(
                "/registry",
                headers=h,
                json=dict(action=action, version=v, reason="Testing"),
            ).status_code
            == 200
        )
        assert (
            c.execute(
                "SELECT count(*) FROM audit_log WHERE event->>'action'=%s AND event->>'version'=%s",
                (action, v),
            ).fetchone()[0]
            == 1
        )
    assert verify(c.execute("SELECT event,prev,digest FROM audit_log ORDER BY seq"))
    with pytest.raises(psycopg.errors.InsufficientPrivilege), c.transaction():
        c.execute("DELETE FROM audit_log")
    c.execute("RESET ROLE")
    c.execute("SET LOCAL ROLE triage_train")
    assert c.execute("SELECT outcome,provenance FROM training_rows").fetchone() == (
        "legitimate",
        "alert",
    )


def test_constraints(database):
    c = database
    c.execute("INSERT INTO cases(id,account,day) VALUES('demo',1,12)")
    with pytest.raises(psycopg.Error), c.transaction():
        c.execute(
            "INSERT INTO dispositions VALUES('demo','confirmed',now(),'alert',NULL)"
        )
    with pytest.raises(psycopg.errors.CheckViolation), c.transaction():
        c.execute(
            "INSERT INTO alerts(id,case_id,policy,reasons) VALUES(1,'demo',1,'[]')"
        )
    c.execute("RESET ROLE")
    for column in ("post_shift", "burden"):
        with pytest.raises(psycopg.errors.CheckViolation), c.transaction():
            c.execute(f"UPDATE model_versions SET {column}=null WHERE status='serving'")


def test_sample_provenance(database):
    from app.core.alerts import queue
    from app.core.policy import Policy

    c = database
    x = Tx(1, 1, 0, 1000, 0, 0, 1, 1)
    q = queue(1, [x], store.model_for(c), Policy(1, 0.5))
    assert store.persist(c, q)
    k = q["cases"][0]["id"]
    assert (
        store.decide(c, k, "legitimate", "Baseline checked")["provenance"]
        == "exploration"
    )
    assert (
        c.execute(
            "SELECT provenance FROM dispositions WHERE case_id=%s", (k,)
        ).fetchone()[0]
        == "exploration"
    )
