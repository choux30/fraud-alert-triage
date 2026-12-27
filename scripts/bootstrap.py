"""Run as the local database owner once, then exec the API with restricted credentials."""

import os
import secrets
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.api.store import ART, audit, persist, report, switch
from app.core.alerts import queue
from app.core.features import backfill
from app.core.generator import generate
from app.core.models import load
from app.core.policy import RULES


def initialize(c, r):
    c.execute(
        "INSERT INTO policy_versions VALUES(1,200,.05,%s,'copy-1',1,'Initial capacity')",
        (Jsonb(RULES),),
    )
    audit(c, dict(action="policy", version=1, reason="Initial capacity"))
    for m in r["models"]:
        c.execute(
            """INSERT INTO model_versions VALUES(%s,%s,1,90,%s,%s,%s,%s,%s,'Synthetic replay only','shadow')""",
            (
                m["version"],
                m["algorithm"],
                m["schema"],
                r["generator"],
                Jsonb(m["validation"]),
                Jsonb(m["burden"]),
                Jsonb(m["after"]),
            ),
        )
    switch(
        c,
        r["active"],
        "promotion",
        "Highest post-shift validation dollars at 200 reviews",
    )


def seed(c, cache=None):
    r = report()
    s = int(os.getenv("GENERATOR_SEED", "42"))
    if s != r["seed"]:
        raise ValueError("Regenerate the release for this seed first")
    if c.execute("SELECT 1 FROM model_versions").fetchone():
        return
    a, t, y = generate(s)
    print("Loading synthetic ledger", flush=True)
    for table, rows in (("accounts", a), ("transactions", t), ("ground_truth", y)):
        with c.cursor().copy(f"COPY {table} FROM STDIN") as cp:
            for row in rows:
                cp.write_row(row)
    initialize(c, r)
    import numpy as np

    X = backfill(t) if cache is None else np.load(cache)["X"]
    # Store the superset plus rule context. v1 consumes only its prefix.
    with c.cursor().copy(
        "COPY feature_snapshots(id,schema_version,features) FROM STDIN"
    ) as cp:
        for x, row in zip(t, X.tolist()):
            data = str(row).replace("nan", "null")
            cp.write(f"{x.id}\tv1\t{data}\n{x.id}\tv2\t{data}\n")
    for day in [174, 175, 176]:
        accounts = {x.account for x in t if x.day == day}
        persist(
            c,
            queue(
                day,
                [x for x in t if x.account in accounts],
                load(ART, r["active"]),
                seed=s,
            ),
        )
    print("Replay ready", flush=True)


if __name__ == "__main__":
    subprocess.run(["alembic", "upgrade", "head"], cwd=ROOT / "backend", check=True)
    url = os.environ["DATABASE_URL"]
    password = secrets.token_hex(24)
    with psycopg.connect(url) as db:
        db.execute(
            sql.SQL("ALTER ROLE triage_api PASSWORD {}").format(sql.Literal(password))
        )
        seed(db)
    u = urlsplit(url)
    os.environ["DATABASE_URL"] = u._replace(
        netloc="triage_api:" + password + "@" + u.netloc.split("@")[-1]
    ).geturl()
    os.chdir(ROOT / "backend")
    os.execvp(
        "uvicorn",
        ["uvicorn", "app.api.main:app", "--host", "0.0.0.0", "--port", "8000"],
    )
