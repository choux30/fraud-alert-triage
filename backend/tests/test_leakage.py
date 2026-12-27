import numpy as np

from app.core.features import backfill, compute_features
from app.core.generator import DAY, Tx
from app.core.leaky_features import contaminate

stream = [Tx(i, 1, i * DAY, 1000 + i * 50, i % 2, 0, 10, 2) for i in range(1, 16)]


def test_mutation():
    x = stream[11]
    baseline = compute_features(x, stream)
    original = contaminate(stream, backfill(stream))[11]
    changed = stream[:12] + [stream[-1]._replace(cents=900000, ts=x.ts + 2)]
    for variant in (changed, stream[:12], stream[::-1]):
        assert compute_features(x, variant) == baseline
        assert np.allclose(
            backfill(variant)[variant.index(x)], baseline.numeric(), equal_nan=True
        )
    assert not np.allclose(
        original, contaminate(changed, backfill(changed))[11], equal_nan=True
    )


def test_tie_and_thin():
    x = stream[4]
    v = compute_features(
        x, stream + [x._replace(id=0), x._replace(id=99), x._replace(account=2, id=1)]
    )
    assert v.n == 5 and v.thin and v.ratio is None and v.hour is None
    assert compute_features(stream[10], stream).med == 12.75
