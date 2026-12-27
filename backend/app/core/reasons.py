"""Analyst copy. Signed impacts explain ranking direction, not causality."""

import numpy as np

from .features import FeatureVector
from .generator import CATEGORIES, CHANNELS
from .models import design, predict


def contributions(model, X):
    if "coef" in model:
        return design(X, "v1") * model["coef"]
    neutral = X[:, :18].copy()
    neutral[:] = [0, 1, 0, 0, 0, 0.2, 0, 3, 0, 2, 0, 0, 30, 2, 1, 1, 0, 1]
    neutral[:, 7] = 90 / np.maximum(1, X[:, 18])
    neutral[:, 8] = X[:, 18] / 90
    neutral[:, 9] = X[:, 18] * 7 / 90
    neutral[:, 10] = np.nan_to_num(X[:, 25]) / 3
    matrix = np.repeat(X, 18, axis=0)
    matrix[np.arange(len(matrix)), np.tile(np.arange(18), len(X))] = neutral.ravel()
    return predict(model, X)[:, None] - predict(model, matrix).reshape(-1, 18)


def reasons(x, f, flags, impacts):
    def item(code, text, impact=None):
        return dict(code=code, text=text, impact=impact)

    rule_copy = {
        "travel": f"Locations were {f.distance:,} km apart within an hour.",
        "testing": f"{f.tiny + int(x.cents < 200)} payments under $2 in 24 hours, including this payment if under $2.",
        "wake": f"After {f.gap or 0:.0f} quiet days, spending reached {f.ratio or 0:.1f}× the account median of ${f.med or 0:.2f}.",
    }
    reasons = [item(code, rule_copy[code]) for code in flags]
    if f.thin:
        reasons.append(
            item(
                "thin",
                f"Insufficient history for a baseline. Only {f.n} prior payments in 90 days.",
            )
        )

    def render(code):
        return {
            "ratio": f"${x.cents / 100:,.2f} is {f.ratio or 0:.1f}× the 90-day median of ${f.med or 0:.2f}.",
            "z": f"${x.cents / 100:,.2f} against an average of ${f.mean or 0:.2f} and a standard deviation of ${f.sd or 0:.2f}.",
            "hour": f"At {x.ts // 3600 % 24:02d}:00 UTC, {f.hour or 0:.0f} hours from the closest usual hour.",
            "new_category": f"{CATEGORIES[x.category]} appeared in {round((f.share or 0) * f.n)} of {f.n} earlier payments.",
            "share": f"{CATEGORIES[x.category]} accounted for {f.share or 0:.0%} of {f.n} prior payments.",
            "new_channel": f"{CHANNELS[x.channel]} was {'absent from' if f.new_channel else 'used in'} the last {f.n} payments.",
            "gap": f"Last payment {f.gap or 0:.1f} days ago, with {f.n} payments in 90 days.",
            "count24": f"{f.count24} prior payments in 24 hours against {f.n / 90:.2f} per day.",
            "count7": f"{f.count7} prior payments this week against {f.n * 7 / 90:.1f} per week.",
            "sum24": f"${f.sum24:.2f} in the previous 24 hours across {f.count24} payments.",
            "new_device": f"{'New' if f.new_device else 'Recognized'} device among {f.devices} previously used in 90 days.",
            "age": f"Device first seen {f.age or 0:.1f} days ago in the 90-day history.",
            "categories7": f"{f.categories7} categories across {f.count7} payments in seven days.",
            "cells7": f"{f.cells7} locations across {f.count7} payments in seven days.",
            "ratio7": f"${x.cents / 100:.2f} is {f.ratio7 or 0:.1f}× the weekly median of ${f.week_med or 0:.2f}.",
            "tiny": f"{f.tiny} of {f.count24} prior payments in 24 hours were under $2.",
            "cumulative": f"Three-day spend is {f.cumulative or 0:.1f}× the usual ${f.typical or 0:.2f}.",
        }[code]

    for j in np.argsort(-impacts, kind="stable"):
        if len(reasons) >= 3:
            break
        if j == 0 or f[j] is None:
            continue
        code = FeatureVector._fields[j]
        reasons.append(item(code, render(code), float(impacts[j])))
    return reasons[:3]
