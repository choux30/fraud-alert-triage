import json
from pathlib import Path

import numpy as np
import pytest
from test_leakage import stream

from app.core.features import backfill, compute_features
from app.core.models import load, predict
from app.core.policy import Policy, hits, select
from app.core.reasons import contributions, reasons

ROOT = Path(__file__).parents[2] / "artifacts"


@pytest.mark.parametrize("budget", [1, 50, 100, 150, 200, 500])
def test_budget(budget):
    x = np.linspace(0.1, 0.9, 321)
    pick = select(x, x, x < 0.12, 1, Policy(budget))
    k = min(budget, len(x))
    assert len(set(pick.ids)) == len(pick.ids) == k
    assert pick.sources.count("exploration") == int(0.05 * k + 0.5)
    assert (
        pick.threshold == x[pick.ids[k - int(0.05 * k + 0.5) - 1]]
        and sum(pick.sources.count(s) for s in ["model", "rule", "both", "exploration"])
        == k
    )


@pytest.mark.parametrize("v", ["v1", "v2"])
def test_model(v, tmp_path):
    model = load(ROOT, v)
    x = stream[11]._replace(cents=12000)
    f = compute_features(x, stream)
    single = predict(model, [f.numeric()])[0]
    for events in (
        stream[:11] + [x],
        stream + [x],
        stream[::-1] + [x],
        stream + [x, stream[-1]._replace(cents=700000)],
    ):
        assert predict(model, backfill(events))[events.index(x)] == pytest.approx(
            single
        )
    rr = reasons(x, f, hits(x, f), contributions(model, np.array([f.numeric()]))[0])
    assert len(rr) == 3 and rr[0]["impact"] >= rr[1]["impact"] >= rr[2]["impact"]
    assert all("fraud detected" not in r["text"].lower() for r in rr)
    data = json.loads((ROOT / f"{v}.json").read_bytes())
    data["model"]["base"] += 1
    (tmp_path / f"{v}.json").write_text(json.dumps(data))
    with pytest.raises(ValueError):
        load(tmp_path, v)


def test_reason_templates():
    from app.core.features import FeatureVector

    v = compute_features(stream[-1], stream)
    for index in range(1, 18):
        impact = np.eye(18)[index]
        r = reasons(stream[-1], v, [], impact)[0]
        assert r["code"] == FeatureVector._fields[index]
        assert any(char.isdigit() for char in r["text"])
        assert "fraud detected" not in r["text"].lower()


def test_rule_overlap():
    s = np.array([0.9, 0.8, 0.7, 0.1])
    a = np.ones(4)
    enabled = select(s, a, np.array([True, False, False, True]), 1, Policy(3, 0))
    assert enabled.ids == [0, 3, 1] and enabled.sources == ["both", "rule", "model"]
    off = select(s, a, np.zeros(4, dtype=bool), 1, Policy(3, 0, rules=()))
    assert off.ids == [0, 1, 2] and off.sources == ["model"] * 3
    assert set(enabled.ids) - set(off.ids) == {3}
