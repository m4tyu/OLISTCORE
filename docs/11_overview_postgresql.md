# Actual Overview integration - October 30, 2026

Subsequent optimization measurements: [performance tuning](12_performance_tuning.md). The numbers below record the Overview integration milestone.

## Result and workflow

Overview now supports the same analyst-authenticated PostgreSQL mode as seller analytics and buyer cohorts. Sample mode remains an explicit option. Data Quality continues to show saved actual ingestion reports; it is not a current database reconciliation page.

Browser -> fixed loopback dashboard proxy -> analyst JWT validation -> repeatable-read read-only PostgreSQL transaction -> aggregate response -> reconciled charts and CSV.

In beginner terms: dati sample JSON ang Overview. Ngayon, kapag nag-Connect PostgreSQL, actual database totals na ang KPI cards, monthly chart, categories, seller origins, top sellers, delivery share at status counts. Hindi kita o profit ang GMV: item prices ito, excluding freight and canceled/unavailable orders. Hindi rin on-time delivery KPI ang delivered share.

## Start or restart

Start PostgreSQL if stopped, then run the API and dashboard in separate terminals. Older running processes must be restarted to load the new route/proxy code. No migrations or ingestion rerun are needed.

```powershell
docker compose up -d postgres
```

API terminal:

```powershell
.\venv\Scripts\python.exe scripts/serve.py
```

Dashboard terminal:

```powershell
.\venv\Scripts\python.exe scripts/serve_dashboard.py
```

Commands terminal - local demo analyst token, valid for 15 minutes:

```powershell
.\venv\Scripts\python.exe scripts/dev_token.py 11111111-1111-1111-1111-111111111111 --role analyst | Set-Clipboard
```

Open http://127.0.0.1:5173/#overview, refresh with Ctrl+Shift+R, paste into Actual marketplace analytics and click Connect PostgreSQL. This now connects Overview directly without redirecting to Sellers. Tokens stay in tab memory, clear on reload/disconnect, and are never stored in URLs or localStorage. Use sample data explicitly switches back. Refresh actual data invalidates the bounded in-memory cache and queries again.

## Metric and API contract

GET /api/v1/analytics/overview?start=2018-01-01&end=2018-08-31 requires the existing analyst role and signed issuer/audience/expiry checks. The local proxy adds only /api/analytics/overview to the fixed loopback route allowlist. Buyer JWTs are rejected. No credentials, CORS exceptions or arbitrary upstream destinations were added.

- Inclusive UTC purchase dates use a half-open timestamp range. Maximum is 120 calendar months.
- Total orders and status counts come from orders. Eligible orders exclude canceled/unavailable. Multi-item and multi-seller orders count once at marketplace level, even if an eligible order has no item rows.
- Booked GMV and allocated freight sum eligible item lines exactly once. Payments are not joined, preventing split-payment multiplication. Integer centavos are retained until display/ratios; amounts beyond exact browser integer precision are rejected.
- AOV equals GMV / eligible orders. Cancellation rate equals canceled / all selected orders, including unavailable in that denominator.
- Empty months remain present with zero values. Empty ranges show zero counts and dashes for undefined ratios, without NaN/Infinity or substitution of sample values.
- Product categories use recorded Portuguese category names; missing categories use Uncategorized. The donut shows the top four plus Other categories (grouped) when there are more than five categories. Grouping preserves all GMV. Seller states represent seller geography, not buyer traffic.
- Top sellers reuse the existing aggregate query in the same database snapshot. Seller IDs are displayed because business names are not present in the source schema.
- Previous-period KPIs are queried from PostgreSQL in the same repeatable-read transaction. The immediately preceding equal-length inclusive window is used only when min/max purchase coverage spans it. Gaps between boundary dates do not prove an ingestion-complete period. No synthetic comparator is used. For January-August 2018, the prior window is May 3-December 31, 2017.
- Response includes source, query timestamp, purchase coverage and no-store. The timestamp identifies query time, not ETL freshness. Cached views retain their original query time until refreshed.
- Monthly CSV uses data_mode=postgresql and a PostgreSQL filename in actual mode; sample mode is explicitly labeled sample. Empty monthly AOV cells stay blank.
- The API uses enforced read-only transactions on the existing application pool. A separate least-privilege analytics login remains deployment work.

## Verified current data

Scope: January 1-August 31, 2018, inclusive UTC purchase dates.

| Metric | Verified value |
|---|---:|
| Total orders | 53,472 |
| Eligible orders | 53,228 |
| Booked GMV (BRL) | 7,272,917.39 |
| AOV (BRL, rounded display) | 136.64 |
| Cancellation rate (unrounded) | 0.4563135847% |
| Product categories | 73 |
| Seller states | 21 |

Every KPI, monthly amount/order count, category/state amount, seller GMV total and prior-period KPI matched an independent Python aggregation of PostgreSQL rows. The database includes local test activity through 2026; this is not untouched original Olist coverage. Separate verification connections assume no concurrent marketplace writes during the check.

Overview SQL p95 was 347.614 ms over 20 EXPLAIN ANALYZE runs on this machine. This measures the Overview aggregation statement only, excluding API network time, the seller query and prior-period query. Performance tuning remains open; the older full-history seller target is not claimed complete.

## Validation and reproducibility

75 Python unit/API/local-server tests passed, 31 JavaScript tests passed, and three real-PostgreSQL SQL checks passed using session-only temporary tables. The existing 20 disposable-database transaction/migration integration cases were not rerun because that code was unchanged. One existing Starlette/httpx TestClient deprecation warning remains.

Browser verified actual Overview connection, GMV/orders switch, January-only filter, a zero-order 2019 range, correct category-source labels, 390px mobile overflow containment, invalid-token errors with charts/export disabled, and explicit sample-mode recovery. CSV content/source semantics were verified by JavaScript tests; a browser download was not part of this run.

```powershell
node --test frontend/tests/*.test.mjs
.\venv\Scripts\python.exe -m pytest -m "not integration" -q
$env:ANALYTICS_SQL_TESTS='1'
.\venv\Scripts\python.exe -m pytest tests/test_analytics_sql.py -q
.\venv\Scripts\python.exe scripts/verify_overview.py --runs 20
```

## Changes and handoff

- app/routers/analytics.py: Overview endpoint, exact money conversion, structured summaries and real prior-period KPIs.
- queries/dashboard_overview.sql and dashboard_overview_kpis.sql: cardinality-safe aggregations, zero-filled monthly buckets and prior totals.
- scripts/serve_dashboard.py: fixed Overview proxy route and filter allowlist.
- frontend/live.mjs: Overview provenance/total reconciliation before rendering.
- frontend/app.js, analytics.mjs and index.html: actual Overview rendering, source-specific comparisons, grouped categories, zero-denominator handling and labeled CSV exports.
- scripts/verify_overview.py: independent reconciliation and repeatable query benchmarks.
- tests/test_analytics.py, test_analytics_sql.py, test_dashboard_server.py and frontend/tests/live.test.mjs: authorization, scope, financial fan-out, empty ranges, breakdown totals, export source and proxy checks.
- scripts/build_analytics_pdf.py: parameterized report source, date and output, retaining the older report defaults.

No persistent database records, schema migrations or credentials were changed. Temporary QA signing credentials were restricted to a separate local API process and were not saved to project files. Evidence is stored under docs/verification/2026-10-30. The PDF is for manual attachment to Linear; nothing was posted externally to Linear.

Next: profile and optimize the Overview and full-history seller queries, benchmark complete authenticated HTTP requests and concurrency, and prepare the portfolio case study/demo using verified actual-data screenshots.
