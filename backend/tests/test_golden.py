"""Hand-designed histories. Competing expected dollars fix the one available slot."""

import json
from pathlib import Path

import numpy as np
import pytest

from app.core.alerts import score
from app.core.features import compute_features
from app.core.generator import DAY, Tx
from app.core.models import load
from app.core.policy import Policy, hits, select

HERE = Path(__file__).parent
models = {v: load(HERE.parents[1] / "artifacts", v) for v in ("v1", "v2")}


def build(kind, offset):
    t = 100 * DAY + (2 if kind == "owl" else 12) * 3600
    typical = 4000 + offset * 100
    h = [
        Tx(j, 1, t - (21 - j) * 3 * DAY, typical + (j % 5 - 2) * 350, j % 3, 1, 1, 1)
        for j in range(1, 21)
    ]
    x = Tx(99, 1, t, typical, 0, 1, 1, 1)
    if kind == "spike":
        x = x._replace(cents=typical * 10)
    if kind == "thin":
        h = h[:3]
    if kind == "testing":
        h.extend(x._replace(id=30 + j, ts=t - 900 + j * 60, cents=99) for j in range(7))
        x = x._replace(cents=70)
    if kind == "travel":
        h.append(x._replace(id=30, ts=t - 900, cell=20))
    if kind.startswith("wake"):
        h = [z._replace(ts=t - (81 - z.id) * DAY) for z in h]
        if kind == "wake_large":
            x = x._replace(cents=4 * typical)
    if kind == "ramp":
        h = [z._replace(cents=typical + 80 * z.id) for z in h]
        x = x._replace(cents=typical + 1680)
    if kind == "adapted":
        h = [z._replace(cents=typical + (z.id % 5 - 2) * 1450) for z in h]
        x = x._replace(cents=round(2.5 * typical), device=5, category=10)
    if kind.startswith("drip"):
        x = x._replace(category=9)
        if kind == "drip_late":
            h.extend(x._replace(id=30 + j, ts=t - (4 - j) * DAY) for j in range(4))
    if kind == "odd":
        x = x._replace(ts=t + 10 * 3600)
    return x, h


def run(kind, offset, version, floor):
    x, h = build(kind, offset)
    detail = score(x, h, models[version])
    s = detail["score"]
    p = Policy(2, 0.5) if kind == "sample" else Policy(1, 0)
    choice = select(
        np.array([s, 0.1]),
        np.array([x.cents / 100, floor * 10]),
        np.array([bool(detail["rules"]), False]),
        x.day,
        p,
    )
    source = choice.sources[choice.ids.index(0)] if 0 in choice.ids else None
    return (
        [bool(source), source, detail["reasons"][0]["code"] if source else None],
        s * x.cents / 100,
        detail,
    )


@pytest.mark.parametrize("row", json.loads((HERE / "golden/cases.json").read_text()))
def test_golden(row):
    kind, i, v, floor, expected = row
    got, _, info = run(kind, i, v, floor)
    assert got == expected
    rr = info["reasons"]
    impacts = [r["impact"] for r in rr if r["impact"] is not None]
    assert impacts == sorted(impacts, reverse=True)
    assert all(r["text"] and "fraud detected" not in r["text"].lower() for r in rr)
    if kind == "thin":
        assert rr[0]["code"] == "thin"
    if kind in ("testing", "travel", "wake_large"):
        x, h = build(kind, i)
        assert not hits(x, compute_features(x, h), Policy(rules=()))
