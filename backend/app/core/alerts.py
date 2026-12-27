from collections import defaultdict

import numpy as np

from .features import compute_features
from .generator import CATEGORIES, CHANNELS
from .models import predict
from .policy import Policy, hits, select
from .reasons import contributions, reasons


def admit(items):
    if not items or any(not r.get("text", "").strip() for r in items):
        raise ValueError("Reasons required")


def detail(x, f, s, flags, impacts):
    rr = reasons(x, f, flags, impacts)
    admit(rr)
    return dict(
        id=x.id,
        time=f"{x.ts // 3600 % 24:02d}:{x.ts // 60 % 60:02d}",
        amount=x.cents / 100,
        category=CATEGORIES[x.category],
        channel=CHANNELS[x.channel],
        score=float(s),
        median=f.med,
        sd=f.sd,
        reasons=rr,
        rules=flags,
    )


def score(x, history, model, policy=Policy()):
    f = compute_features(x, history)
    X = np.array([f.numeric()])
    return detail(
        x, f, predict(model, X)[0], hits(x, f, policy), contributions(model, X)[0]
    )


def queue(day, tx, model, policy=Policy(), seed=42):
    history: dict[int, list] = defaultdict(list)
    events = []
    features = []
    timelines = {}
    for x in sorted(tx, key=lambda p: (p.ts, p.id)):
        h = history[x.account]
        if x.day == day:
            events.append(x)
            features.append(compute_features(x, h))
            if x.account not in timelines:
                timelines[x.account] = [
                    dict(
                        day=t.day, amount=t.cents / 100, category=CATEGORIES[t.category]
                    )
                    for t in h[-8:]
                ]
        if x.day <= day:
            h.append(x)
    if not events:
        raise ValueError("No transactions on replay day")
    X = np.array(features, float)
    scores = predict(model, X)
    flags = [hits(x, f, policy) for x, f in zip(events, features)]
    amounts = np.array([x.cents / 100 for x in events])
    sel = select(scores, amounts, np.array([bool(f) for f in flags]), day, policy, seed)
    impacts = contributions(model, X[sel.ids])
    groups: dict[int, dict] = {}
    for rank, (i, source) in enumerate(zip(sel.ids, sel.sources), 1):
        x = events[i]
        case = groups.setdefault(
            x.account,
            dict(
                id=f"TW-{day}-{x.account:04}",
                account=x.account,
                day=day,
                expected=0.0,
                alerts=[],
                timeline=timelines[x.account],
                audit=[],
                outcome=None,
            ),
        )
        item = detail(x, features[i], scores[i], flags[i], impacts[rank - 1])
        item.update(source=source, rank=rank)
        case["alerts"].append(item)
        case["expected"] += float(scores[i] * amounts[i])
    for case in groups.values():
        case["alerts"].sort(key=lambda j: -j["amount"] * j["score"])
        case["audit"] = [
            dict(
                action="queued",
                case=case["id"],
                day=day,
                model=model["version"],
                policy=policy.version,
                count=len(case["alerts"]),
            )
        ]
    return dict(
        day=day,
        budget=policy.budget,
        rate=policy.exploration,
        model=model["version"],
        policy=policy.version,
        threshold=sel.threshold,
        cases=sorted(groups.values(), key=lambda c: -c["expected"]),
    )
