# 08 - Analytics dashboard frontend preview

Update on 2026-10-28: [Actual PostgreSQL seller/cohort integration](10_live_analytics.md) supersedes the sample-only integration boundaries below. Overview remains sample-based.

Current extension: [Pareto, cohorts and actual quality reports](09_analytical_views.md). The initial illustrative quality view described below has been replaced; see that document for current behavior.

Date: 2026-10-27. Branch: codex/analytics-dashboard. Phase: local sample-data frontend; live analytics integration is pending.

## Run and architecture

From the repository root, run `.\venv\Scripts\python.exe scripts/serve_dashboard.py` and open http://127.0.0.1:5173. Use `--port` if necessary. Static assets are restricted to frontend/ and the server binds to localhost. The current extension adds an aggregate-only local report endpoint. It does not serve the repository, .env, Python code, CSV inputs or quarantine records. PostgreSQL and the existing FastAPI service are not required. Stop the server with Ctrl+C.

The first phase deliberately uses buildless HTML, CSS and JavaScript modules, following the existing local project workflow without adding a framework or npm dependencies. This is an implementation choice for the preview, not a requirement for later architecture. Node.js 20+ runs the analytics tests. Browser assets and icons are local; there are no CDN, external font, telemetry, token-storage or database requests.

- frontend/index.html: semantic shell, navigation, Overview, seller and data-quality views, date form and metric dialog.
- frontend/styles.css: responsive desktop/tablet/mobile layouts, focus states and reduced-motion support.
- frontend/app.js: UI rendering, dataset loading/retry, date presets, chart tooltips, navigation, search and CSV download.
- frontend/analytics.mjs: pure validation, monetary aggregation, period comparisons and monthly export.
- frontend/fixtures/sample-orders.json: 3,600 synthetic orders and 12 fictional sellers, seed 42, covering 2017-01-01 through 2018-08-31.
- frontend/tests/analytics.test.mjs: calculation and sample-data invariants.
- scripts/serve_dashboard.py and tests/test_dashboard_server.py: isolated local serving and asset/secret-access regression tests.

## Features

Overview includes booked GMV, eligible orders, AOV and cancellation-rate KPI cards; monthly GMV/orders chart with keyboard-focusable data points; top five sellers; current status distribution; CSV export; sample-source notices and metric definitions. Date filters apply consistently to marketplace metrics. The default period is January-August 2018. Presets include 2018, all sample data and the final six months of sample coverage. Seller analytics lists all active sellers with case-insensitive name/state search, allocated freight and GMV share.

The original illustrative Data Quality view has been replaced by actual local ingestion reports from data/quarantine. Source/accepted/excluded order counts and rejection/normalization events are separate. Date filters are disabled on this view because ingestion run scope is different from purchase-date scope. The page explicitly states this and exports a run-level filename.

Loading skeletons and status messages are shown during fetch. Failed/invalid/timed-out sample loading shows an error and retry control; date filters and exports stay disabled until data loads. A valid range with no orders shows an empty state and reset control. Reversed/invalid ranges are rejected before changing the applied filter. Navigation and filters are session-local and reset on reload; there is no persistence or account authentication in this sample preview.

## Metric contract

All calculations retain integer centavos until formatting. Currency is BRL. Date filters are inclusive UTC purchase dates, not delivery dates. Current statuses are not an as-of-date historical reconstruction.

| Metric | Definition |
|---|---|
| Booked GMV | Sum of item price cents for orders not canceled/unavailable; freight excluded. Not settled revenue. |
| Eligible order count | Distinct orders under the same GMV scope. |
| Average order value | Booked GMV / eligible order count. No eligible orders returns null and displays a dash. |
| Cancellation rate | Canceled orders / ALL orders purchased in the range. Empty denominator returns null. |
| Seller order count | Count an eligible order once per seller, even when the seller has multiple lines. A multi-seller order may count for multiple sellers. |
| Seller GMV/freight | Sum only that seller's eligible item lines. Freight is allocated freight, not net margin. |
| Seller share | Seller GMV / selected marketplace GMV; zero total yields zero share. |
| Change badges | Compare with the immediately preceding equal-length inclusive date period only if the dataset covers the whole prior period. Rate changes are percentage points. Cancellation decreases are styled favorably; other KPI increases are styled favorably. This styling is descriptive, not proof of business health. |

CSV exports use sample-identifying filenames and a data_mode column. Overview exports monthly aggregates; seller export respects the search and date range; quality export uses actual selected-run reason event counts. Browser display formatting rounds AOV/percentages; source monetary sums remain integer cents.

## Validation evidence

- 17 Node tests passed: financial exclusions, multi-item/multi-seller counting, date boundaries, cancellation denominator, empty/canceled-only results, bad ranges, prior coverage, sample labels and complete-fixture consistency.
- 5 Python server tests passed: expected asset MIME/no-cache headers and rejection of .env, encoded parent traversal and backend-source requests.
- Browser checks passed for GMV/orders switch, seller search, out-of-range empty state, reversed-date rejection, preset recovery, quality run scope, metric dialog/Escape, sample CSV download, forced dataset-load failure and retry recovery.
- Responsive checks at 1440x1000 and 390x844; no page-level horizontal overflow at the mobile viewport. Wide seller tables scroll within their own container.
- No full database test suite was rerun: backend source, migrations, database records and credentials were not changed by this frontend work.

## Handoff and next phase

This is a functional sample preview, not a live database dashboard, hosted publication or production analytics product. It does not close the existing <=200 ms seller-analytics requirement. The next phase needs analyst authorization and parameterized read-only marketplace endpoints, then frontend integration with server-validated filters, exact monetary representation, freshness reporting and SQL reconciliation tests. Buyer JWTs must not become permission to read the entire marketplace.

An actual credential note was found in README and removed without reproducing its value or changing the database password. If it was ever committed/pushed, removing the latest note does not remove Git history; rotate the exposed credential and review history separately. The preview server never serves README or .env.


## Reference-inspired orange redesign (2026-10-27)

The supplied e-commerce admin screenshot is used as a visual reference: warm beige page background, rounded white workspace, light sidebar, orange navigation/KPI emphasis, compact cards and a denser analytical grid. OLISTCORE branding, metric definitions and explicit sample-data notices remain intact. frontend/reference-theme.css isolates this visual layer from the base layout.

Overview now includes a category GMV donut, delivered-order share semicircle, seller-state GMV bars and a compact order-status stack. Category classifications were added only to the synthetic fixture; they are not real Olist categories. Category and seller-state totals allocate each eligible item price once and reconcile to marketplace GMV. Existing items without category fall back to Uncategorized. Seller origins are seller locations, not visitor/buyer geography; delivered share is current status, not an on-time-delivery KPI or a fabricated target.

The header seller search is functional: enter a seller/state and press Enter to open the filtered seller view. Existing date presets, charts, search, exports, definitions, quality scope and empty/error states remain available. No visitor counts, conversion funnel, abandoned cart, traffic attribution or monthly business target metrics were invented. Actual PostgreSQL integration is still pending.

Added three analytics regressions for category/state allocation, legacy Uncategorized fallback and invalid classification types. The local server test also checks the new theme's CSS MIME type. No backend code, migrations, database records or credentials were changed for this redesign.
