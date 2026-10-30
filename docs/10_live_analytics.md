# Actual PostgreSQL analytics - October 28, 2026

Update on October 30, 2026: [Overview PostgreSQL integration](11_overview_postgresql.md) supersedes the earlier sample-only Overview boundary below. The report below records the October 28 milestone.

## Outcome and saved milestone

The frontend checkpoint was committed as a5df143 and pushed to origin/codex/analytics-dashboard. New work adds authenticated read-only seller and cohort endpoints, a fixed local proxy, explicit actual/sample selection, SQL/Python reconciliation and reproducible benchmarks. No persistent database records, credentials or migrations were changed.

## Start the system (PowerShell)

Keep PostgreSQL running. Restart an older API and dashboard server with Ctrl+C before starting these commands in separate terminals from the repository root.

Terminal 1:

```powershell
.\venv\Scripts\python.exe scripts/serve.py
```

Terminal 2:

```powershell
.\venv\Scripts\python.exe scripts/serve_dashboard.py
```

Terminal 3, create a 15-minute LOCAL DEMO analyst token and copy it to the clipboard:

```powershell
.\venv\Scripts\python.exe scripts/dev_token.py 11111111-1111-1111-1111-111111111111 --role analyst | Set-Clipboard
```

Open http://127.0.0.1:5173, go to Seller analytics or Cohorts, paste the token in Actual seller and cohort analytics and click Connect PostgreSQL. JWT_SECRET and API database settings must already be configured in .env. The demo UUID identifies a local testing principal; this command is trusted local token issuance, not production account registration. Never give JWT_SECRET to the frontend. Production tokens must come from a trusted identity service.

Refresh actual data queries the database again; returning to a previously loaded range can reuse its in-memory result with the displayed query timestamp. Use sample data explicitly disconnects and clears the token/cache. Reloading the tab also clears its token. Expired or buyer tokens show an access error and never substitute sample figures. Database credentials are never sent to the browser.

## Beginner explanation / Tagalog

Dati, sample JSON ang binabasa ng Pareto at heatmap. Ngayon, puwede nang actual database results ang gamitin. Ang analyst token ang pansamantalang patunay na pinapayagan kang makakita ng marketplace-wide analytics. Iba ito sa buyer token, na para lang sa sariling buyer actions/profile.

Workflow: browser -> local dashboard proxy -> analyst authorization -> read-only PostgreSQL query -> aggregate JSON -> chart. Walang raw buyer identities na ibinabalik ng cohort endpoint. Ang Overview ay sample pa rin. Ang Data Quality ay actual saved ingestion reports, hindi current database reconciliation.

Sa cohorts, hinahanap muna ang pinakaunang observed eligible purchase ng canonical user_id sa available history, bago ilapat ang acquisition filter. Hindi customer_token ang ginagamit dahil puwedeng mag-iba iyon sa bawat checkout. M0 includes the first purchase; repeat-buyer KPI includes multiple eligible purchases within M0 as well as later months.

## API and scope

- GET /api/v1/analytics/sellers?start=2018-01-01&end=2018-08-31
- GET /api/v1/analytics/cohorts?start=2018-01-01&end=2018-08-31
- Optional cohort parameters: observation_end (no later than available coverage/today), horizon (1-24, default 12).
- Both require a valid signed analyst JWT with issuer, audience, UUID subject and expiry. Existing buyer tokens remain valid for buyer routes; analyst tokens are rejected there.
- Inclusive UTC purchase dates become a half-open timestamp range. Maximum range is 120 calendar months. PostgreSQL parameters are bound, not interpolated.
- Each endpoint uses a repeatable-read, read-only transaction and a five-second per-statement timeout. Responses include no-store and query/coverage metadata. The API currently uses the existing application pool inside enforced read-only transactions; it is not claiming a separate SELECT-only database login.
- Seller values are exact integer centavos; aggregates beyond JavaScript safe integer precision are rejected. No payment join multiplies item amounts. Seller names are IDs because the source has no business-name column; names are not invented.
- Cohort output contains aggregate counts only. First observed purchase means first in available history, not guaranteed lifetime acquisition. Current recorded statuses exclude canceled/unavailable orders.
- Default actual cohort follow-up ends at the selected end date, capped by latest database purchase and today. In this database a 2026 test order exists; it must not silently extend 2018 cohort follow-up. Explicit API cutoff may differ and is always returned. No observed orders after cutoff are used. Empty future cells differ from observed zero; partial final months are marked.
- Chart rendering groups large seller populations into at most 30 adjacent rank bands. The 80% seller count is calculated on individual positive-GMV sellers. Seller table renders the first 100 matches; search covers the entire result, and CSV includes all matches.
- Overview still uses synthetic orders. Data Quality still uses actual saved run reports. Source labels and exports identify these scopes separately.

## Local proxy and security boundary

GET /api/analytics/sellers and /api/analytics/cohorts forward only to fixed /api/v1/analytics routes on 127.0.0.1:8000. Use --api-port to change that loopback port. No arbitrary target URL, cookies, token persistence, raw-record route or permissive CORS was added. Local Host/Origin checks apply. Tokens travel in Authorization headers, not URLs or access logs. API errors do not expose SQL/passwords. This remains a trusted local development server; external hosting requires HTTPS, an identity service, analyst provisioning and deployment access controls.

## Verified actual results

Range: January 1-August 31, 2018. Observation cutoff: August 31, 2018.

- 2,351 sellers; booked GMV BRL 7,272,917.39, excluding freight and canceled/unavailable orders.
- 496 positive-GMV sellers reach 80% of seller GMV (21.1% of active positive-GMV sellers).
- 51,393 first-observed cohort buyers; 1,040 repeat buyers; eight monthly cohorts.
- Database coverage: September 5, 2016-October 23, 2026. This includes local test activity and must not be presented as untouched original Olist source coverage.
- Every seller count/GMV/freight value and every observed cohort cell matched independent Python aggregation of current PostgreSQL rows. This script should be run while marketplace writes are quiescent; separate verification connections are not a single cross-process snapshot.

Twenty EXPLAIN ANALYZE runs, SQL execution time only (not HTTP/browser latency):

| Query / scope | p95 ms |
|---|---:|
| New dashboard sellers, Jan-Aug 2018 | 109.881 |
| New dashboard cohorts, Jan-Aug 2018 | 230.485 |
| Existing seller analytics, full history | 330.814 |

These workloads have different scopes and cannot be used to claim the full-history seller workload was optimized. The existing <=200 ms full-history target remains open. Results are local measurements, not production guarantees.

## Tests and reproducibility

```powershell
node --test frontend/tests/*.test.mjs
.\venv\Scripts\python.exe -m pytest -m "not integration" -q
$env:ANALYTICS_SQL_TESTS='1'
.\venv\Scripts\python.exe -m pytest tests/test_analytics_sql.py -q
.\venv\Scripts\python.exe scripts/verify_analytics.py --runs 20
```

28 JavaScript tests; 71 Python non-integration tests; two opt-in real PostgreSQL SQL checks using session-only temporary tables. Existing 20 disposable-database integration cases were not rerun because persistent transaction/migration code was unchanged. One existing Starlette/httpx TestClient deprecation warning remains; dependency migration was not mixed into this change.

Browser verified actual seller/cohort values, 30-band chart, canonical cohort cutoff/future masks, PostgreSQL CSV source labels, invalid-token rejection with chart/export disabled, explicit sample recovery, cleared password input and 390px mobile overflow containment. No JavaScript console errors were observed.

## File manifest and next work

app/auth.py: shared signed-claim validation with separate buyer/analyst authorization. app/main.py: analytics routing and controlled query-timeout error. app/routers/analytics.py: parameter validation, exact money, read-only snapshots and aggregate contracts. queries/dashboard_sellers.sql and dashboard_cohorts.sql: actual aggregations. scripts/dev_token.py: local role option. scripts/serve_dashboard.py: fixed loopback proxy. scripts/verify_analytics.py: independent reconciliation and scope-labeled SQL benchmarks. frontend/live.mjs: memory-only analyst session, bounded cache, cancellation and explicit failures. frontend/app.js, analytics.mjs, index.html and insights.css: actual-source rendering, rank bands, controls, capped table and source-aware exports. Tests cover authorization, dates, SQL accounting/canonical history, proxy boundaries and sample regression. scripts/build_analytics_pdf.py renders this versioned document into the Linear handoff PDF under output/pdf (requires requirements-docs.txt or the bundled PDF runtime).

Next: integrate Overview with authorized aggregate endpoints; optimize and remeasure full-history seller analytics; provide a dedicated least-privilege analytics login/pool for deployment; run 100-iteration/concurrent HTTP benchmarks; add an optional saved-report-versus-current-database reconciliation view. No deployment or production identity integration is claimed complete.
