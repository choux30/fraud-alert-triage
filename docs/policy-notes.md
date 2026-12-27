# How the queue is built

## Capacity and attribution

One slot buys review of one transaction. A case groups all selected payments on one account for one day and records a single outcome. Grouping provides context. It does not create additional slots. A mixed case keeps per-payment source in alerts and marks its overall disposition as alert-driven. The offline replay stores decisions only in memory. The database version commits one final disposition per case.

Policy 1 reserves 5% of capacity, rounded to nearest with ties up, for random sampling. For 200 reviews, first form the model-only top 190 by score × amount. Apply the travel, testing and wake rules to every transaction. Put rule matches first by amount, then fill from the model ranking without duplicates. Ties use stable chronological ingestion order. If rule matches exceed available priority capacity, the largest take precedence. “Both” means the flagged item also made the original model top 190. The reported threshold is the score of the last priority selection before sampling. Because amount and rules affect the order, that score alone cannot reconstruct eligibility.

The remaining 10 reviews are uniform draws without replacement from the rest of that day, seeded by generator seed plus day. This samples below the priority line in expected dollars, not necessarily the lowest probabilities. One hour funds ten reviews in this simulation. No wages, losses avoided or customer friction costs are estimated.

## Explanations

Both models use the same prior events ordered by UTC second, then ingestion ID. Most history ends after 90 trailing days. The inactivity gap retains the most recent prior transaction even if older. The hour feature is circular distance to a previously observed hour. Device age is limited to observed history. Three-day expected spend is the 90-day sum divided by 30. The early window underestimates it.

The feature vector stores unavailable deviations as null. With fewer than ten prior payments in 90 days, newness cannot produce an amount, hour, device or category deviation. Both models receive the thin-history flag. That flag can still correlate with risk, so the burden table is essential. v1 clips large values, log-transforms preceding spend and encodes absent inputs as zero alongside the marker. v2 uses native missing branches. Neither fit uses class weighting or resampling.

For v1, individual terms are coefficient times transformed input in log odds. For v2, the explanation subtracts the score with one feature replaced from the original score. Reference values use normal ratios, no novelty, historical activity and spend, with fixed defaults for shares, category counts and device age. This one-variable approximation ignores interactions. Hard rules and insufficient-history context precede signed contributions. The next highest available terms complete the three explanations. A low-ranked term can be neutral or reduce risk. Random-sample reasons provide context only. Scores are uncalibrated ranking estimates. The interface flags a transaction for human review and never accuses a person.

## Feedback and audit

The initial offline fits use injected labels, an advantage unavailable in practice. The separate refit uses simulated conclusive dispositions from ranked reviews only. Exploration and disputes remain separate measurement channels. Analyst sensitivity is 95%, compared with 90% in a sensitivity run. Specificity is 99.9%. A simulated 12% of unreviewed fraud is disputed. These independent transaction-level draws simplify correlated errors and dispute delays. The backtest uses terminal decisions per payment, while the interactive queue applies one human outcome to a day’s case. Inconclusive and unknown are excluded from training.

The sample proportion and Wilson interval measure observed confirmations. The interval assumes independent trials. Fixed daily sampling fractions vary with daily volume, clusters can inflate uncertainty and reviewer errors affect the estimate. The hidden truth comparison includes every unreviewed payment, even if later disputed. Label-source counts assign later disputes separately.

A database advisory lock serializes state changes. Policies are append-only with effective end dates derived from the next start. A prior day cannot be re-alerted by changing versions. The audit digest links the canonical event and previous digest. The chain reveals modified records when checked against trusted history. It lacks an external checkpoint and cannot protect against a database owner replacing the entire chain.

Model artifacts are numeric JSON with SHA-256 digests and Ed25519 signatures. The repository public key is the local trust anchor. The training command generates a fresh signing key and discards the private key. An attacker able to replace both the key and models is outside this demo’s trust boundary. The service never loads an uploaded model or pickle.
