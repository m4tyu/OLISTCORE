# Analytical views - 2026-10-27

Update on 2026-10-28: [Actual PostgreSQL seller/cohort integration](10_live_analytics.md) supersedes the sample-only integration boundaries below. Overview remains sample-based.

## Sources and workflow

Run `.\venv\Scripts\python.exe scripts/serve_dashboard.py` and open http://127.0.0.1:5173. Restart an older preview server to enable the new report endpoint. No PostgreSQL changes or migration are needed for these views.

Marketplace fixture -> analytics.mjs -> Pareto and cohort charts (SYNTHETIC).
Saved data/quarantine/<run UUID>/summary.json and quarantine.jsonl -> quality_reports.py -> GET /api/quality/runs -> quality.mjs (ACTUAL local ingestion evidence).

The quality view is not a current database reconciliation or production API. Report time is filesystem modification time, explicitly labeled; it is not invented ingestion start time. No raw record payload, credentials or arbitrary file paths are returned. This developer-only endpoint uses loopback binding, local Host and Origin checks, no-store responses and no permissive CORS. Production deployment requires analyst authorization, approved aggregate storage and proper access controls.

## Seller Pareto

Seller analytics now ranks positive eligible seller GMV and overlays cumulative share on a separate percentage axis. An 80% reference identifies the minimum measured number of sellers reaching that share; it does not assert an 80/20 distribution. Date filters affect the whole chart; seller text search only affects the table. GMV excludes freight and canceled/unavailable orders. Default sample: 7 of 12 sellers generate 83.4% of GMV.

## Repeat-buyer cohorts

Synthetic canonical buyerId values are assigned using seed 20261027. First eligible purchase is resolved from all available history before the acquisition date filter is applied. M0 includes the first purchase; M1 onward shows unique buyers active in that month divided by the acquisition cohort size. Multiple purchases in a month count once. Unobserved future cells are blank/hatch-marked, not zero; partial observation months receive an asterisk. Repeat-buyer KPI means at least two eligible orders through the observation cutoff, including repeats within M0. Cohorts with less follow-up have less opportunity to repeat and are not directly comparable without matching observation windows. History begins January 2017, so first purchase means first observed purchase, not guaranteed lifetime acquisition.

Default acquisition window January-August 2018: 1,058 buyers, 65 repeat buyers, eight monthly cohorts; observation ends August 31, 2018. Monthly CSV preserves blank future counts and includes observed/partial flags. Live integration must use the canonical buyer identity, not per-checkout customer IDs.

## Actual quality dashboard

Run selector, refresh, actual source/accepted/excluded orders, acceptance rate, entity accepted/inserted counts, rejection reasons and normalization/rejection event totals replace the illustrative quality cards. Default selection prefers the newest saved loaded report. Dry-run reports are labeled and do not imply insertion. Missing inserted counts display a dash. Source orders minus accepted orders measures excluded orders. Rejection events can involve parent and child records and must not be called unique rejected orders.

The existing loaded run e200bd69-c834-4cf0-8bb3-1b850c6274c4 records 99,441 source orders, 98,067 accepted orders, 1,374 excluded orders, 4,352 rejection events and 1,844 normalization events. These are historical run values, not a query of current PostgreSQL contents. Missing or invalid reports show an explicit empty/error message; sample numbers are never substituted. Missing journals leave reason severity unspecified with a warning. Journal/summary event mismatches are flagged.

## Files and verification

- frontend/analytics.mjs: Pareto, cohort and safe actual-quality CSV calculations.
- frontend/app.js, index.html, insights.css: chart rendering, source notices, navigation, date scope and exports.
- frontend/quality.mjs: actual report load/refresh, run selection and failure states.
- scripts/quality_reports.py: size-limited report parsing, UUID/path checks and aggregate allowlist.
- scripts/serve_dashboard.py: fixed local report endpoint; static serving remains restricted to frontend/.
- frontend/tests/analytics.test.mjs: 25 tests passing.
- tests/test_quality_reports.py and tests/test_dashboard_server.py: 20 tests passing, including event-vs-order semantics, missing journals, invalid reports, Host/Origin rejection and raw-route denial.

No database records, migrations, FastAPI routes or credentials were changed. Marketplace charts remain sample-based until read-only authorized analytics endpoints and SQL reconciliation are implemented.
