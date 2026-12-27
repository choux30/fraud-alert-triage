# Synthetic data card

habits-1, seed 42. Every parameter is invented for this exercise. No customer, merchant or transaction data was used. The observed 1,634 / 403,934 rate describes this file only. IDs double as stable ingestion order within a second. Time starts on day 1 UTC. There is no transaction history available before day 1, even for older accounts.

Of 8,000 accounts, 616 open during the window. The other accounts predate it. 792 are active from 22 through 04 UTC. Others start between 06 and 10 for 12 hours. 2,284 have log spread above 0.82. Amount medians range from $15 to $180 and spreads from 0.28 to 1.04. Poisson activity averages 0.29 per active day. Each habit has six preferred categories, one or two devices, three channels and a home cell with occasional trips. Location cells lie on an imaginary 100 km grid line. Generator parameters never enter the feature store.

|Pattern|Days inclusive|Transactions|Mechanism|
|---|---|---:|---|
|Amount spike v1|1–109|411|5–15 times habit median|
|Amount spike v2|110–180|268|2–3.5 times habit median|
|Odd hour|1–180|178|Normal size outside habitual hours|
|Velocity burst|1–180|214|6–12 rising payments in under two hours|
|Account takeover|1–180|195|Unfamiliar category and device over three days|
|Card testing|1–180|203|8–20 tiny payments then a larger one|
|Slow drip|1–180|165|Five near-median payments in a new category on consecutive days|

Both spike versions retain the same device and occur during active hours. Only size changes at the shift. This isolates the intervention and gives the second model no guaranteed advantage. Pattern targets are rounded up to complete episodes. No post-run tuning to amplify decay. Independent episodes may overlap, and a deliberately narrow category mix can make simulated fraud unusually easy to recognize.
