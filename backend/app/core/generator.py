"""Entirely invented spending histories. Times are UTC seconds from day 1."""

from dataclasses import dataclass
from typing import NamedTuple

import numpy as np

VERSION = "habits-1"
DAY = 86400
CATEGORIES = (
    "Groceries",
    "Transit",
    "Dining",
    "Home",
    "Digital",
    "Travel",
    "Outdoor",
    "Books",
    "Electronics",
    "Apparel",
    "Gifts",
    "Services",
)
CHANNELS = ("In store", "Online", "Mobile")


class Account(NamedTuple):
    id: int
    opened: int
    owl: bool
    variable: bool


class Tx(NamedTuple):
    id: int
    account: int
    ts: int
    cents: int
    category: int
    channel: int
    device: int
    cell: int

    @property
    def day(self):
        return self.ts // DAY + 1


class Truth(NamedTuple):
    id: int
    fraud: bool
    pattern: str
    version: int


@dataclass(frozen=True)
class Pattern:
    name: str
    version: int
    first: int
    last: int
    share: float


PATTERNS = [
    Pattern("amount_spike", 1, 1, 109, 0.42 * 109 / 180),
    Pattern("amount_spike", 2, 110, 180, 0.42 * 71 / 180),
    Pattern("odd_hour", 1, 1, 180, 0.11),
    Pattern("velocity_burst", 1, 1, 180, 0.13),
    Pattern("account_takeover", 1, 1, 180, 0.12),
    Pattern("card_testing", 1, 1, 180, 0.12),
    Pattern("slow_drip", 1, 1, 180, 0.10),
]


def generate(
    seed: int = 42, version: str = VERSION, n: int = 8000
) -> tuple[list[Account], list[Tx], list[Truth]]:
    if version != VERSION:
        raise ValueError(version)
    r = np.random.default_rng(seed)
    accounts = []
    rows = []
    habits = []
    for i in range(1, n + 1):
        opened = int(r.integers(1, 157) if r.random() < 0.08 else -r.integers(10, 900))
        owl = bool(r.random() < 0.1)
        spread = float(r.uniform(0.28, 1.04))
        accounts.append(Account(i, opened, owl, spread > 0.82))
        median = r.integers(1500, 18001)
        cats = r.permutation(12)
        cell = r.integers(0, 100)
        start, width = (22, 7) if owl else (int(r.integers(6, 11)), 12)
        first = max(1, opened)
        habits.append((first, median, cats, cell, start, width))
        k = int(r.poisson(0.29 * (181 - first)))
        days = r.integers(first - 1, 180, k)
        times = days * DAY + (start * 3600 + r.integers(0, width * 3600, k)) % DAY
        amounts = np.maximum(
            30, r.lognormal(np.log(median), spread, k).round().astype(int)
        )
        cats_used = r.choice(cats[:6], k, p=[0.36, 0.23, 0.17, 0.12, 0.08, 0.04])
        channels = r.choice(3, k, p=[0.54, 0.31, 0.15])
        devices = i * 10 + (r.random(k) < (0.21 if i % 3 else 0)).astype(int)
        cells = cell + np.where(r.random(k) < 0.035, r.integers(1, 20, k), 0)
        for t, a, c, h, d, location in zip(
            times, amounts, cats_used, channels, devices, cells
        ):
            rows.append(
                (int(t), i, int(a), int(c), int(h), int(d), int(location), "normal", 0)
            )
    target = len(rows) * 0.004 / 0.996
    for p in PATTERNS:
        count = 0
        while count < round(target * p.share):
            name = p.name
            i = int(r.integers(1, n + 1))
            first, m, cats, cell, start, width = habits[i - 1]
            duration = {"account_takeover": 3, "slow_drip": 5}.get(name, 1)
            if first > p.last - duration + 1:
                continue
            day = int(r.integers(max(first, p.first), p.last - duration + 2))
            hour = (start + int(r.integers(width))) % 24
            offset = int(r.integers(3600))
            device = i * 10
            cat = cats[0]
            step = 0
            if name == "amount_spike":
                factors = [r.uniform(5, 15) if p.version == 1 else r.uniform(2, 3.5)]
            elif name == "odd_hour":
                hour = (start + width + int(r.integers(1, 23 - width))) % 24
                factors = [r.uniform(0.8, 1.2)]
            elif name == "velocity_burst":
                factors = np.linspace(0.55, 3.6, int(r.integers(6, 13))).tolist()
                step = 520
            elif name == "account_takeover":
                device += 3
                cat = cats[9]
                step = DAY
                factors = [1.2, 2.8, 5.5]
            elif name == "card_testing":
                factors = (r.integers(20, 200, int(r.integers(8, 21))) / m).tolist() + [
                    7.0
                ]
                step = 75
            else:
                step = DAY
                cat = cats[10]
                factors = r.uniform(0.88, 1.12, 5).tolist()
            t = (day - 1) * DAY + min(
                hour * 3600 + offset,
                DAY - 1 - ((len(factors) - 1) * step if step < DAY else 0),
            )
            for j, factor in enumerate(factors):
                rows.append(
                    (
                        int(t + j * step),
                        i,
                        round(m * factor),
                        int(cat),
                        1,
                        device,
                        int(cell),
                        name,
                        p.version,
                    )
                )
            count += len(factors)
    rows.sort()
    tx = [
        Tx(idx, i, t, a, c, h, d, location)
        for idx, (t, i, a, c, h, d, location, _, _) in enumerate(rows, 1)
    ]
    labels = [Truth(idx, p != "normal", p, v) for idx, (*_, p, v) in enumerate(rows, 1)]
    return accounts, tx, labels
