from dataclasses import dataclass

import numpy as np

RULES = {"travel": 800, "testing": 8, "wake": 60}


@dataclass(frozen=True)
class Policy:
    budget: int = 200
    exploration: float = 0.05
    version: int = 1
    rules: tuple = tuple(RULES.items())
    templates: str = "copy-1"


def hits(x, f, policy=Policy()):
    result = []
    for name, v in policy.rules:
        if name == "travel" and f.distance > v:
            result.append(name)
        if name == "testing" and f.tiny + int(x.cents < 200) >= v:
            result.append(name)
        if name == "wake" and (f.gap or 0) >= v and (f.ratio or 0) > 3:
            result.append(name)
    return result


@dataclass
class Selection:
    ids: list[int]
    sources: list[str]
    threshold: float | None
    pool: int


def select(scores, amounts, flags, day, policy=Policy(), seed=42) -> Selection:
    n = min(len(scores), policy.budget)
    k = n - int(n * policy.exploration + 0.5)
    order = np.argsort(-scores * amounts, kind="stable")
    model = set(order[:k])
    forced = np.flatnonzero(flags)
    forced = forced[np.argsort(-amounts[forced], kind="stable")]
    chosen = np.concatenate((forced, order[~flags[order]]))[:k].tolist()
    sources = [
        "both" if flags[i] and i in model else "rule" if flags[i] else "model"
        for i in chosen
    ]
    threshold = float(scores[chosen[-1]]) if chosen else None
    pool = np.setdiff1d(np.arange(len(scores)), chosen)
    if n > k:
        chosen.extend(
            np.random.default_rng(seed + day)
            .choice(pool, n - k, replace=False)
            .tolist()
        )
        sources += ["exploration"] * (n - k)
    return Selection(chosen, sources, threshold, len(pool))
