# Verification record

## Local execution

|Check|Result|
|---|---|
|Python 3.12, Ruff, mypy|Lint passed. Type check passed for all 15 application modules.|
|pytest with PostgreSQL 16.16|92 passed, including 70 golden examples. Two dependency warnings related to AnyIO and Starlette TestClient.|
|Data and model reproduction|Full seed-42 rebuild reproduced the checked-in JSON report and three-day browser dataset byte for byte in this environment. The model exporter checks each fit against 3,000 native scikit-learn predictions. Signatures rotate when retraining.|
|PostgreSQL migration and bulk load|Loaded 8,000 accounts, 403,934 synthetic payments, separate truth rows, both feature schemas and the three review days. Tested denied ground-truth access for API and training roles.|
|API smoke test|Uvicorn and PostgreSQL returned healthy status. Day 174 matched all 162 offline account IDs, expected values and group sizes. Confirmed sampling provenance on a legitimate decision. Applied policy 2 to day 177 and replayed exactly 150 alerts. All report routes and the registry returned successfully.|
|Frontend|TypeScript passed, three Vitest tests passed, Vite built a standalone file.|
|Connected browser|Playwright connected the Vite app to the running API, saved an inconclusive decision, refreshed the queue and displayed the updated policy in the registry.|
|Playwright and axe-core|Local Chromium headless, desktop 1420 × 1030 and narrow viewport 390 × 844. Zero reported violations on desktop queue, open case and five report views. Repeated the six top-level views at narrow width. No horizontal page overflow or network requests in the offline run.|
|Keyboard|Opened a grouped case, escaped back to the opener, selected legitimate with the keyboard, verified the required reason, submitted, checked nine reviews and the audit entry, changed the budget slider.|

The 70 golden cases are five spend levels for each of 14 hand-designed scenario and model combinations. These use a controlled competing expected value so they test stable policy decisions. They are separate from the full replay. The adapted-device example also uses an unfamiliar category. It tests behavior under that combination and does not describe every adapted payment.

## Pending checks

Docker Compose startup was not run because the local execution environment had no Docker engine. The services were exercised directly. The [GitHub Actions runs](https://github.com/choux30/fraud-alert-triage/actions/workflows/ci.yml) show the status for each commit. The browser job uses Ubuntu 24.04 because the pinned Playwright release could not install Chromium on the Ubuntu 26.04 runner. The demo remains offline. Manual VoiceOver, physical iPhone, 200% zoom and independent customer-language review remain pending. Automated scans cannot establish complete accessibility.

## Repeat the checks

Use the Python environment from the README. Set DATABASE_URL to an **empty, disposable PostgreSQL 16 test database** with a migration owner able to create roles. The database fixture temporarily truncates the demo tables within a rolled-back transaction. Do not use a shared database.

```bash
cd backend
alembic upgrade head
ruff check .
mypy app
pytest -q
cd ../frontend
npm ci
npm run typecheck
npm test
npm run build
npx playwright install chromium
npm run browser
```

Without DATABASE_URL the database tests skip. The GitHub workflow supplies a dedicated PostgreSQL service. For a local Chromium executable, pass its path to the browser script as the first argument. The standard workflow uses Playwright's managed Chromium.

## Repository record

The original review archive includes the source, signed numeric model releases, a report with all weekly counts and policy cutoffs, the complete offline HTML, two README charts, tests, the CI workflow and a six-commit local Git history in a separate bundle. The bundle contains source history only. To recreate the local Git checkout from the extracted archive, run `git clone tripwire-history.bundle tripwire-checkout` in the outer directory. The regular source directory works without Git. Commits group the features by build phase. Verification reflects the final combined build, not a CI run for each intermediate commit.
