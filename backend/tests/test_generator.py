from collections import Counter, defaultdict
from statistics import median

from app.core.generator import PATTERNS, generate


def test_seed():
    assert generate(n=120) == generate(n=120)
    assert generate(n=120) != generate(seed=3, n=120)


def test_population():
    a, t, y = generate()
    c = Counter((e.pattern, e.version) for e in y if e.fraud)
    assert 0.0038 < sum(c.values()) / len(y) < 0.0043
    assert len(t) == len(y) and len(a) == 8000
    ranges = {(p.name, p.version): p for p in PATTERNS}
    for key, p in ranges.items():
        assert abs(c[key] / sum(c.values()) - p.share) < 0.02
    by_account = defaultdict(list)
    spikes = defaultdict(list)
    for x, e in zip(t, y):
        assert x.id == e.id and e.fraud == (e.pattern != "normal")
        if e.fraud:
            p = ranges[e.pattern, e.version]
            assert p.first <= x.day <= p.last
        else:
            by_account[x.account].append(x.cents)
    for x, e in zip(t, y):
        if e.pattern == "amount_spike":
            spikes[e.version].append(x.cents / median(by_account[x.account]))
    assert median(spikes[1]) > 7 and 2 < median(spikes[2]) < 4
