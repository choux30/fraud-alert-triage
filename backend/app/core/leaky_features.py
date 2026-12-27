"""Evaluation-only negative control. NEVER import on the serving path."""

from collections import Counter, defaultdict
from statistics import median, pstdev

from .generator import Tx


def contaminate(tx: list[Tx], matrix):
    by_account = defaultdict(list)
    daily = Counter((t.account, t.day) for t in tx)
    for t in tx:
        by_account[t.account].append(t.cents)
    stats = {a: (median(v), sum(v) / len(v), pstdev(v)) for a, v in by_account.items()}
    out = matrix.copy()
    for i, t in enumerate(tx):
        m, mu, sd = stats[t.account]
        out[i, 1] = t.cents / m
        out[i, 2] = (t.cents - mu) / (sd or 1)
        out[i, 8] = daily[t.account, t.day]
    return out
