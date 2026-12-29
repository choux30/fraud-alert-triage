Tripwire uses synthetic transactions only and ranks alerts for human analysts. It never blocks a transaction, freezes an account, declines a customer, or moves money. Humans make every decision about a real account. A real service would need an appeal process that this demo does not provide.

# Tripwire | Fraud alert triage

**[Live demo](https://tripwire.kaseymerschoff.com/)** · Offline replay of saved synthetic results; the full service runs locally.

An analyst has 200 review slots per day. A fraud pattern changes on day 110. Most payments never get a label. Which cases should the analyst open, and how can the team tell what the ranking misses?

**Start with [Tripwire.html](Tripwire.html).** Download the file and open it in a browser. Choose account 1942 on day 174. One decision covers nine alerts. Try changing the review budget, then compare the random sample with the hidden labels. The offline demo works without a server, uses no credentials and resets on reload.

## The decision

Keep logistic regression as the default for this synthetic replay. The boosted model found more events. The logistic model ranked more fraud dollars within capacity. Selecting on the 21 post-shift validation days, v1 flagged $25,292.33 of $34,555.70 versus $21,595.74 for v2. The held-out comparison below uses 99,751 synthetic transactions on days 138–180. No money was recovered.

|Model|Injected fraud flagged|Precision at 8,600 reviews|Value out of $91,622.68|False alerts|Flagged per analyst hour|
|---|---:|---:|---:|---:|---:|
|v1 · logistic regression|263 / 476 (55.3%)|3.06%|$64,557.62 (70.5%)|8,337|$75.07|
|v2 · histogram gradient boosting|329 / 476 (69.1%)|3.83%|$63,244.47 (69.0%)|8,271|$73.54|

The selection rule values dollars. Someone primarily concerned with the number of affected payments would have a reason to prefer v2. Both rankings flag thousands of legitimate payments. The next decision would need evidence about the cost of asking customers to explain them.

## 1. A future-looking baseline inflated recall

On the same test days, a deliberately flawed logistic model flagged 280 of 476 events in 8,600 reviews, versus 263 for the time-aware model. Its full-window account statistics and same-day counts included future payments. Recall rose to 58.8%, yet fraud value fell to $61,735.73 and 8,320 legitimate payments were selected. Only the event count looked better. The negative control lives in a separate evaluation module. A mutation test proves that future edits change its features while the deployed features and scores remain unchanged.

## How data moves

```mermaid
flowchart TD
    A[Seeded generator] --> T[Transactions]
    A --> H[Evaluation-only labels]
    T --> F[Prior account history]
    F --> X[Feature snapshots]
    H --> E[Offline training and replay]
    X --> E
    E --> M[Signed model versions]
    X --> S[Scoring]
    M --> S
    S --> P[Rules and daily budget]
    P --> Q[Ranked reviews]
    P --> R[Random sample]
    R --> C[Account cases]
    Q --> C
    C --> D[Analyst dispositions]
    D --> V[Training view]
    D --> L[Audit log]
```

- **Time.** Batch and online scoring share a feature function. It filters by account, earlier timestamp and ingestion order. Under ten prior payments in 90 days, deviations are unavailable. The model can still use counts and an explicit thin-history indicator.
- **Labels.** Initial offline fits have access to planted truth. The retraining experiment uses simulated analyst decisions. The API and training roles have no ground-truth grants. A restricted training view exposes conclusive decisions and how they were obtained. Unknown stays unknown.
- **Capacity.** Rule hits take priority by amount. Remaining slots rank by score times amount. Ten of 200 reviews go to randomly sampled payments below the priority line. The cutoff is recorded after selection. Account grouping does not refund slots.
- **Reasons.** Hard rules and missing-history context precede the strongest available model signals. v1 uses signed coefficient terms. v2 measures score changes after replacing one input with a reference value. These approximations do not establish causality. The service and schema require an explanation before admission.
- **Accountability.** The API records policy changes, scoring runs, cases, overrides, decisions and model transitions in a hash chain. Grouped cases get a single final outcome. A human analyst reviews a flagged payment without making an accusation about the customer.

See [policy notes](docs/policy-notes.md) for exact definitions, rule precedence, confidence intervals and audit limits.

## 2. What another 50 reviews buy

At 100 daily slots, v1 flagged 54.2% of planted dollars. At 200 it flagged 70.5%, and at 400 it flagged 86.1%. Going from 200 to 250 added $3,266.54 across 43 days, 215 assumed analyst hours and 2,134 false alerts. Marginal returns fluctuate because the daily exploration sample changes.

![Value rises from about $37,000 at 50 reviews to about $81,000 at 500.](docs/budget.png)

Days 138–180, 476 fraud events totaling $91,622.68. Truth precision divides flagged injected fraud by reviews. The analyst column uses simulated positive dispositions, including errors, divided by reviews.

|Daily slots|Reviews|Hits|Truth precision|Analyst positives|Recall|Value flagged|False alerts|
|---:|---:|---:|---:|---:|---:|---:|---:|
|50|2,150|165|7.67%|157 (7.30%)|34.7%|$37,089.13|1,985|
|100|4,300|204|4.74%|197 (4.58%)|42.9%|$49,696.32|4,096|
|150|6,450|239|3.71%|234 (3.63%)|50.2%|$58,141.91|6,211|
|200|8,600|263|3.06%|258 (3.00%)|55.3%|$64,557.62|8,337|
|250|10,750|279|2.60%|274 (2.55%)|58.6%|$67,824.16|10,471|
|300|12,900|306|2.37%|303 (2.35%)|64.3%|$73,306.74|12,594|
|350|15,050|324|2.15%|323 (2.15%)|68.1%|$76,873.26|14,726|
|400|17,200|337|1.96%|337 (1.96%)|70.8%|$78,885.21|16,863|
|450|19,350|344|1.78%|348 (1.80%)|72.3%|$79,940.23|19,006|
|500|21,500|351|1.63%|357 (1.66%)|73.7%|$80,620.55|21,149|

At 200 per day, the sources reconcile to 8,045 model-only alerts, 81 rule-only alerts, 44 detected by both paths and 430 random reviews. v2 had 8,045 model-only, 64 rule-only, 61 both and 430 random. Counts measure overlap. They do not establish the net benefit of any rule.

## 3. Smaller spikes changed the ranking

On days 98–109, v1 flagged 103 of 135 fraud events (76.3%). On days 110–130, the share fell to 97 of 177 (54.8%). The simulator reduced spike amounts from 5–15× to 2–3.5× habitual spend. Both versions already used normal hours. The v2 candidate flagged 113 of those 177 events (63.8%), recovering 9.0 percentage points of recall at the expense of flagged value. This is a simulated change with substantial week-to-week noise.

![Weekly recall declines after the planted shift. Both rankings use 200 reviews daily.](docs/adaptation.png)

The chart includes in-sample training diagnostics. The week beginning day 106 straddles the change, so the comparison above splits at the exact date. Weekly pattern counts are available in the demo.

|Days|Reviews|Fraud|v1 hits|v1 recall|v2 hits|v2 recall|
|---|---:|---:|---:|---:|---:|---:|
|1–7|1,400|34|21|61.8%|24|70.6%|
|8–14|1,400|56|38|67.9%|43|76.8%|
|15–21|1,400|43|27|62.8%|32|74.4%|
|22–28|1,400|89|46|51.7%|67|75.3%|
|29–35|1,400|51|36|70.6%|45|88.2%|
|36–42|1,400|81|55|67.9%|71|87.7%|
|43–49|1,400|51|42|82.4%|51|100.0%|
|50–56|1,400|39|33|84.6%|39|100.0%|
|57–63|1,400|56|38|67.9%|54|96.4%|
|64–70|1,400|57|44|77.2%|56|98.2%|
|71–77|1,400|70|48|68.6%|67|95.7%|
|78–84|1,400|57|33|57.9%|55|96.5%|
|85–91|1,400|62|46|74.2%|58|93.5%|
|92–98|1,400|74|55|74.3%|69|93.2%|
|99–105|1,400|81|62|76.5%|76|93.8%|
|106–112|1,400|49|36|73.5%|44|89.8%|
|113–119|1,400|51|21|41.2%|35|68.6%|
|120–126|1,400|78|48|61.5%|52|66.7%|
|127–133|1,400|51|30|58.8%|28|54.9%|
|134–140|1,400|54|25|46.3%|39|72.2%|
|141–147|1,400|81|41|50.6%|48|59.3%|
|148–154|1,400|73|34|46.6%|45|61.6%|
|155–161|1,400|67|33|49.3%|44|65.7%|
|162–168|1,400|72|41|56.9%|51|70.8%|
|169–175|1,400|126|87|69.0%|96|76.2%|
|176–180|1,000|31|15|48.4%|25|80.6%|

## 4. Zero sampled cases still left 213 hidden events

On days 138–180, v1’s 430 random reviews yielded zero confirmations. That point estimate implies zero misses. The approximate 95% Wilson interval of 0–0.885% spans roughly zero to 807 events among 91,151 unreviewed payments. Hidden truth was 213 / 91,151 (0.234%). The point estimate understated the rate by 0.234 percentage points. The sample cost 43 analyst hours. Keep sampling and pool more days before interpreting small changes.

Label sources were 8,170 ranked reviews, 430 sample reviews, 25 simulated disputes and 91,126 unlabeled payments. At assumed 95% sensitivity and 99.9% specificity, the analyst simulation confirmed 251 of the 263 selected fraud payments plus seven false confirmations. At 90% sensitivity, 241 of the 263 were correctly confirmed.

Refitting logistic regression on only the 6,270 ranked reviews from days 98–130 raised test precision from 263 / 8,600 to 265 / 8,600. The sample estimate rose from 0 / 430 to 1 / 430, but hidden misses actually fell from 213 to 211. **This run does not establish worsening blind spots.** One additional sample hit changed the conclusion. The weekly comparison in the demo exposes that uncertainty.

## 5. The slow-drip pattern

A payment-size rule above 3× the 90-day median missed all 47 slow-drip transactions on days 138–180. v1 flagged one and v2 flagged 44, none through random sampling. Repeated activity in an unfamiliar category is deliberately distinctive here. Architecture and features change together, so this comparison cannot isolate the effect of one feature.

## 6. Who bears false alerts?

The denominator is legitimate transactions in each overlapping segment on days 138–180. Each customer count includes distinct accounts with at least one legitimate payment in the denominator. Abstentions include all payments in that segment lacking a reliable baseline.

|Segment|False / legitimate|Per 1,000|Accounts flagged / eligible|Abstentions / all|
|---|---:|---:|---:|---:|
|All accounts|8,337 / 99,275|84.0|4,695 / 8,000|1,448 / 99,751|
|New · under 30 days|137 / 1,157|118.4|77 / 193|1,064 / 1,176|
|Night owls|750 / 9,816|76.4|438 / 792|140 / 9,870|
|High variance|3,228 / 28,209|114.4|1,603 / 2,284|424 / 28,385|
|Thin history|177 / 1,437|123.2|103 / 234|1,448 / 1,448|

New and high-variance accounts carried greater burden than the overall average. The expected excess for night owls did not appear. Hour distance is measured against each account’s observed hours, which may explain the result. Withholding deviations for thin histories does not eliminate the burden. Segment flags stay out of both models.

## Reproduce the work

Use Python 3.12. These commands work from the unzipped project root on a Mac with Python installed.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e './backend[dev]'
python scripts/regenerate_and_evaluate.py
```

The last command regenerates the ledger, trains both models, checks the numeric exports, runs daily evaluation and prints the tables. Compare the new report and offline data under `reproduced/` with `artifacts/report.json` and `frontend/src/data.json`. The signing key changes on each run. Regenerate charts from the checked-in report with `python scripts/figures.py`.

For the local database and web application, install Docker Desktop, copy the example environment file and replace the two placeholder API keys with distinct local values. Keep the bundled seed at 42 for this signed release.

```bash
cp .env.example .env
docker compose up --build
```

The first start migrates PostgreSQL and loads 403,934 payments plus feature snapshots for both schemas. Wait for the API to start. Open [the local app](http://localhost:8080) and select **Synthetic demo** to connect to the API. Use the writer key for persistent decisions. The three bundled replay days are 174–176. New policy and replay experiments are available in [local API docs](http://localhost:8000/docs). The reports remain fixed to the recorded benchmark. Use `docker compose down` to stop services and keep the database volume.

For frontend development run `cd frontend`, `npm ci` and `npm run dev` with Node 24. The application starts with in-memory demo data. A production build with `npm run build` produces the standalone HTML under `dist/`. [Verification](docs/verification.md) distinguishes measured checks from pending checks. [Review notes](docs/review.md) contain draft résumé bullets and a walkthrough.

## Experimental limits

Everything here describes habits-1, seed 42. The [data card](docs/data-card.md) describes the invented habits and injections. Neither pattern frequency, analyst behavior, calibrated loss, real fraud performance, fairness nor impact on customers can be inferred from this replay.

Training days 1–90, validation days 98–130 and test days 138–180 leave seven unused target days between splits. Two 90-day embargoes would exceed the 180-day stream even before reserving targets. The implementation follows the specified dates. Transactions from earlier splits may form valid historical context. No later payment or label enters a transaction’s features. This measures continuing accounts, with no claim of independent histories. Pre-training-period scoring in the weekly chart is diagnostic only.

Possible next experiments include a longer replay with disjoint history windows, measuring the privacy cost of shared-device features, and testing late events under a fixed scoring latency budget. Any real application would also require independently reviewed labels, an appeals process and evidence about customer harm.
