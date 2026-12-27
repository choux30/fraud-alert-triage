"""Rebuild evidence in a separate output directory by default."""

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
os.environ["OMP_NUM_THREADS"] = "2"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
from app.core.features import backfill
from app.core.generator import generate
from app.core.leaky_features import contaminate
from app.core.models import fit, predict, sign


def train(seed, out, cache=None):
    out.mkdir(parents=True, exist_ok=True)
    a, t, y = generate(seed)
    if cache:
        with np.load(cache) as f:
            X, L = f["X"], f["L"]
    else:
        X = backfill(t)
        L = contaminate(t, X)
    train_end = sum(x.day <= 90 for x in t)
    labels = np.array([e.fraud for e in y[:train_end]])
    models = {v: fit(X[:train_end], labels, v) for v in ("v1", "v2")}
    sign(models, out)
    leaky = fit(L[:train_end], labels, "v1")
    scores = {v: predict(m, X) for v, m in models.items()}
    scores["leaky"] = predict(leaky, L)
    return a, t, y, X, models, scores


def main():
    import json

    from app.core.alerts import queue
    from app.core.evaluation import evaluate

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--seed", type=int, default=int(os.getenv("GENERATOR_SEED", 42))
    )
    parser.add_argument("--out", type=Path, default=ROOT / "reproduced")
    args = parser.parse_args()
    a, t, y, X, models, scores = train(args.seed, args.out)
    r = evaluate(a, t, y, X, scores, args.seed)
    (args.out / "report.json").write_text(json.dumps(r, indent=2))
    print(
        r["generator"],
        r["seed"],
        r["transactions"],
        "transactions",
        r["frauds"],
        "injections",
    )
    print(
        "Days 138–180 | budget | hits/reviews | hits/fraud | dollars/total | false alerts"
    )
    for line in r["budget"]:
        print(
            line["budget"],
            f"{line['hits']}/{line['reviews']}",
            f"{line['hits']}/{line['fraud']}",
            line["caught"],
            line["total"],
            line["falseAlerts"],
        )
    for m in r["models"]:
        print(m["version"], m["before"], m["after"], m["test"])
    for key in ("leakage", "drip", "retraining", "blind", "burden"):
        print(key, r[key])
    qs = []
    for day in (174, 175, 176):
        ids = {x.account for x in t if x.day == day}
        qs.append(
            queue(
                day,
                [x for x in t if x.account in ids],
                models[r["active"]],
                seed=args.seed,
            )
        )
    (args.out / "data.json").write_text(
        json.dumps(dict(report=r, queues=qs), separators=(",", ":"))
    )


if __name__ == "__main__":
    main()
