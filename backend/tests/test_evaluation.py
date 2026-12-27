import pytest

from app.api.store import report
from app.core.evaluation import require_shift
from app.core.exploration import retrain, wilson


def test_blind_spot():
    r = report()
    b = r["blind"]
    assert b["unreviewed"] + b["sample"] + 8170 == r["models"][0]["test"]["n"]
    assert sum(b["provenance"].values()) == r["models"][0]["test"]["n"]
    assert wilson(0, 430)[1] > 0
    with pytest.raises(ValueError):
        retrain(None, [(0, 1, None)])
    with pytest.raises(ValueError):
        retrain(None, [(0, None, "alert")])


def test_shift():
    with pytest.raises(ValueError):
        require_shift(109)
    require_shift(110)
    for m in report()["models"]:
        assert m["before"]["end"] == 109 and m["after"]["start"] == 110
        assert sum(m["test"]["sources"].values()) == m["test"]["reviews"]
