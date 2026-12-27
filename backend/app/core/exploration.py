"""Only evaluation creates simulated dispositions. Unobserved rows stay unlabeled."""

from math import sqrt

import numpy as np

from .models import fit


def wilson(k, n):
    if not n:
        raise ValueError("No exploration evidence")
    z = 1.96
    q = k / n
    delta = z * sqrt(q * (1 - q) / n + z * z / (4 * n * n))
    return [
        max(0, (q + z * z / (2 * n) - delta) / (1 + z * z / n)),
        min(1, (q + z * z / (2 * n) + delta) / (1 + z * z / n)),
    ]


def retrain(X, dispositions):
    if any(
        row[2] not in ("alert", "exploration", "dispute") or row[1] not in (0, 1)
        for row in dispositions
    ):
        raise ValueError("Missing provenance or conclusive outcome")
    return fit(
        X[[d[0] for d in dispositions]], np.array([d[1] for d in dispositions]), "v1"
    )
