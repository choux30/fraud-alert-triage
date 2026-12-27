"""Offline replay. No imports from this module on the request path."""

from collections import Counter

import numpy as np

from .exploration import retrain, wilson
from .generator import VERSION
from .models import predict
from .policy import RULES, Policy, select


def require_shift(start):
    if start < 110:
        raise ValueError("Response window starts before adaptation")


def evaluate(a, t, y, X, scores, seed):
    days = np.array([x.day for x in t])
    acct = np.array([x.account - 1 for x in t])
    dollars = np.array([x.cents / 100 for x in t])
    truth = np.array([e.fraud for e in y])
    pattern = np.array([e.pattern for e in y])
    flags = (
        (X[:, 23] > RULES["travel"])
        | ((X[:, 16] + (dollars < 2)) >= RULES["testing"])
        | ((X[:, 7] >= RULES["wake"]) & (X[:, 1] > 3))
    )
    rng = np.random.default_rng(seed + 88)
    u = rng.random(len(t))
    # Fraud sensitivity is varied, specificity fixed at 99.9%.
    confirm = np.where(truth, u < 0.95, u < 0.001)
    dispute = truth & (rng.random(len(t)) < 0.12)
    bounds = np.searchsorted(days, np.arange(1, 182))

    def window(start, end):
        return np.arange(bounds[start - 1], bounds[end])

    def replay(s, b=200):
        src = np.zeros(len(t), np.int8)
        lines = []
        for day in range(1, 181):
            idx = window(day, day)
            pick = select(s[idx], dollars[idx], flags[idx], day, Policy(b), seed)
            src[idx[pick.ids]] = [
                1 + ["model", "rule", "both", "exploration"].index(j)
                for j in pick.sources
            ]
            lines.append(pick.threshold)
        return src, lines

    def stats(src, start, end):
        w = window(start, end)
        reviewed = w[src[w] > 0]
        hit = reviewed[truth[reviewed]]
        allfraud = w[truth[w]]
        caught = round(float(dollars[hit].sum()), 2)
        return dict(
            start=start,
            end=end,
            n=len(w),
            fraud=len(allfraud),
            total=round(float(dollars[allfraud].sum()), 2),
            reviews=len(reviewed),
            hits=len(hit),
            caught=caught,
            precision=len(hit) / len(reviewed),
            recall=len(hit) / max(1, len(allfraud)),
            perHour=caught * 10 / len(reviewed),
            falseAlerts=len(reviewed) - len(hit),
            confirmed=int(confirm[reviewed].sum()),
            sensitivity90=int((u[hit] < 0.90).sum()),
            sensitivity95=int(confirm[hit].sum()),
            sources=dict(
                zip(
                    ["model", "rule", "both", "exploration"],
                    np.bincount(src[w], minlength=5)[1:].tolist(),
                )
            ),
        )

    def slices(src, start, end):
        w = window(start, end)
        aa = acct[w]
        results = []
        for name, mask in [
            ("All accounts", np.ones(len(w), bool)),
            ("New · under 30 days", days[w] - np.array([r.opened for r in a])[aa] < 30),
            ("Night owls", np.array([r.owl for r in a])[aa]),
            ("High variance", np.array([r.variable for r in a])[aa]),
            ("Thin history", X[w, 0] == 1),
        ]:
            ix = w[mask]
            good = ix[~truth[ix]]
            false = good[src[good] > 0]
            results.append(
                dict(
                    name=name,
                    n=len(ix),
                    legit=len(good),
                    flagged=len(false),
                    customers=len(set(acct[false])),
                    accounts=len(set(acct[good])),
                    rate=len(false) * 1000 / max(1, len(good)),
                    thin=int(X[ix, 0].sum()),
                    sample=int((src[false] == 4).sum()),
                )
            )
        return results

    def blind(src, start, end):
        w = window(start, end)
        sample = w[src[w] == 4]
        unseen = w[src[w] == 0]
        k = int(confirm[sample].sum())
        missed = int(truth[unseen].sum())
        lo, hi = wilson(k, len(sample))
        rate = k / len(sample)
        actual = missed / len(unseen)
        disputes = int(dispute[unseen].sum())
        return dict(
            start=start,
            end=end,
            sample=len(sample),
            positive=k,
            verified=int(truth[sample].sum()),
            unreviewed=len(unseen),
            missed=missed,
            trueRate=actual,
            estimate=rate,
            low=lo,
            high=hi,
            scaled=rate * len(unseen),
            gap=rate - actual,
            covered=lo <= actual <= hi,
            provenance=dict(
                alert=int(((src[w] > 0) & (src[w] < 4)).sum()),
                exploration=len(sample),
                dispute=disputes,
                unlabeled=len(unseen) - disputes,
            ),
        )

    def response(src, start, end):
        require_shift(start)
        return stats(src, start, end)

    picks = {v: replay(s) for v, s in scores.items()}
    models = []
    for v in ["v1", "v2"]:
        src, lines = picks[v]
        models.append(
            dict(
                version=v,
                algorithm="Logistic regression"
                if v == "v1"
                else "Histogram gradient boosting",
                train=[1, 90],
                schema=v,
                generator=VERSION,
                validation=stats(src, 98, 130),
                before=stats(src, 98, 109),
                after=response(src, 110, 130),
                test=response(src, 138, 180),
                burden=slices(src, 138, 180),
                lines=lines,
            )
        )
    # Predeclared validation criterion. Reserve days 138–180 for the final comparison.
    active = max(models, key=lambda m: m["after"]["caught"])["version"]
    src = picks[active][0]
    curve = [
        dict(budget=b, **stats(replay(scores[active], b)[0], 138, 180))
        for b in range(50, 501, 50)
    ]
    weeks = []
    for start in range(1, 181, 7):
        end = min(start + 6, 180)
        w = window(start, end)
        weeks.append(
            dict(
                start=start,
                end=end,
                mix=dict(Counter(pattern[w[truth[w]]].tolist())),
                **{v: stats(picks[v][0], start, end) for v in ["v1", "v2"]},
            )
        )
    # Emulate selective labels from v1 during validation only.
    baseline = picks["v1"][0]
    w = window(98, 130)
    observations = [
        (int(i), int(confirm[i]), "alert") for i in w if 0 < baseline[i] < 4
    ]
    selective = retrain(X, observations)
    refit = replay(predict(selective, X))[0]
    comparison = []
    for start in range(138, 181, 7):
        end = min(180, start + 6)
        comparison.append(
            dict(
                start=start,
                end=end,
                **{
                    v: dict(
                        metrics=stats(run, start, end), blind=blind(run, start, end)
                    )
                    for v, run in [("original", baseline), ("refit", refit)]
                },
            )
        )
    subset = window(138, 180)
    drip = subset[pattern[subset] == "slow_drip"]
    return dict(
        generator=VERSION,
        seed=seed,
        transactions=len(t),
        frauds=int(truth.sum()),
        accounts=len(a),
        active=active,
        models=models,
        budget=curve,
        weeks=weeks,
        shift=110,
        blind=blind(src, 138, 180),
        burden=slices(src, 138, 180),
        leakage=stats(picks["leaky"][0], 138, 180),
        comparison=comparison,
        trainingRows=len(observations),
        retraining={
            v: dict(metrics=stats(run, 138, 180), blind=blind(run, 138, 180))
            for v, run in [("original", baseline), ("refit", refit)]
        },
        drip=dict(
            n=len(drip),
            amount=int((X[drip, 1] > 3).sum()),
            v1=int((baseline[drip] > 0).sum()),
            v2=int((picks["v2"][0][drip] > 0).sum()),
            explored=int((picks["v2"][0][drip] == 4).sum()),
        ),
        days=[stats(src, d, d) for d in range(174, 181)],
    )
