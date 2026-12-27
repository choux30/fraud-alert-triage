# Review draft

## Suggested résumé bullets

- Built a FastAPI and React fraud-review simulator that ranked 403,934 synthetic transactions across 8,000 accounts and compared fraud value, recall and false alerts at ten daily review budgets.
- Tested time-aware features against a deliberately leaky baseline, measured a 21.5 percentage-point drop in recall after a simulated pattern shift and quantified missed fraud with a randomized review sample.

## Interview walkthrough

1. Open day 174 and select account 1942. Compare the nine alerts with earlier activity. Mark the case legitimate, explain the decision and reopen it under Reviewed to inspect the audit trail.
2. Try 100, 200 and 400 daily reviews. Explain why increased capture also creates more false alerts and consumes more analyst hours.
3. Compare v1 and v2 after day 110. Discuss how choosing by dollars rather than event count affects small payments.
4. Open Blind spots. Explain how zero observed cases can coexist with 213 missed events and why the estimate changed after one sample hit.
5. Open Burden and compare new accounts and night owls. Discuss why a team would need independent dispute data, appeals, human quality audits and shadow evaluation before considering real use.

The README, bullet wording, publication, hosting and pinning remain subject to owner review. No résumé has been changed.
