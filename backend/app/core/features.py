"""Single feature contract for historical replay and individual scores."""

from collections import defaultdict
from math import sqrt
from statistics import median
from typing import NamedTuple

import numpy as np

from .generator import DAY, Tx


class FeatureVector(NamedTuple):
    thin: int
    ratio: float | None
    z: float | None
    hour: float | None
    new_category: int | None
    share: float | None
    new_channel: int | None
    gap: float | None
    count24: int
    count7: int
    sum24: float
    new_device: int | None
    age: float | None
    categories7: int
    cells7: int
    ratio7: float | None
    tiny: int
    cumulative: float | None
    # The following fields are for rules and explanations only.
    n: int
    med: float | None
    mean: float | None
    sd: float | None
    week_med: float | None
    distance: int
    devices: int
    typical: float | None

    def numeric(self):
        return np.array(self, dtype=float)


WIDTH = {"v1": 11, "v2": 18}


def compute_features(x: Tx, history: list[Tx]) -> FeatureVector:
    past = sorted(
        (p for p in history if p.account == x.account and (p.ts, p.id) < (x.ts, x.id)),
        key=lambda p: (p.ts, p.id),
    )
    h = [p for p in past if x.ts - p.ts <= 90 * DAY]
    n = len(h)
    thin = n < 10
    week = [p for p in h if x.ts - p.ts <= 7 * DAY]
    recent = [p for p in week if x.ts - p.ts <= DAY]
    vals = [p.cents / 100 for p in h]
    a = x.cents / 100
    m = median(vals) if not thin else None
    avg = sum(vals) / n if not thin else None
    sd = sqrt(sum((v - avg) ** 2 for v in vals) / n) if avg else None
    hr = x.ts // 3600 % 24
    distance = min(
        (min((hr - p.ts // 3600) % 24, (p.ts // 3600 - hr) % 24) for p in h), default=0
    )
    devices = [p for p in h if p.device == x.device]
    k = sum(p.category == x.category for p in h)
    wm = median([p.cents / 100 for p in week]) if week and not thin else None
    gap = (x.ts - past[-1].ts) / DAY if past else None
    typical = sum(vals) / 30 if not thin else None
    return FeatureVector(
        int(thin),
        a / m if m else None,
        (a - avg) / sd if sd and avg else None,
        None if thin else distance,
        None if thin else int(k == 0),
        None if thin else k / n,
        None if thin else int(all(p.channel != x.channel for p in h)),
        gap,
        len(recent),
        len(week),
        sum(p.cents for p in recent) / 100,
        None if thin else int(not devices),
        (x.ts - devices[0].ts) / DAY if devices and not thin else None,
        len({p.category for p in week}),
        len({p.cell for p in week}),
        a / wm if wm else None,
        sum(p.cents < 200 for p in recent),
        (a + sum(p.cents / 100 for p in week if x.ts - p.ts <= 3 * DAY)) / typical
        if typical
        else None,
        n,
        m,
        avg,
        sd,
        wm,
        max(
            (100 * abs(p.cell - x.cell) for p in recent if x.ts - p.ts <= 3600),
            default=0,
        ),
        len({p.device for p in h}),
        typical,
    )


def backfill(tx: list[Tx]) -> np.ndarray:
    histories: dict[int, list[Tx]] = defaultdict(list)
    result = np.empty((len(tx), len(FeatureVector._fields)))
    for i, x in sorted(enumerate(tx), key=lambda item: (item[1].ts, item[1].id)):
        result[i] = compute_features(x, histories[x.account])
        histories[x.account].append(x)
    return result
