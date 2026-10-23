# 05 V2 - Python ingestion, validation and identity resolution

Updated: 2026-10-23. Supersedes archived staging SQL. This document describes the implemented pipeline, not an assertion that production has been deployed.

## Inputs and execution

Six CSVs: customers, orders, items, payments, products and sellers. Geolocation, reviews and category translations remain outside the active importer. Read all columns as strings with UTF-8 BOM support to preserve ZIPs and decimal text. Unknown columns are ignored; missing required columns fail the run.

Run `python olist_cleaner.py --dry-run` to validate without database access. Set `INGEST_DATABASE_URL` to an explicit `postgresql+psycopg://` URL and omit `--dry-run` to load an already migrated PostgreSQL database. Use `--raw-dir`, `--quarantine-dir` and `--source-timezone` to override defaults. SQLite is deliberately not a production compatibility test.

## Canonical identity and geography

Keep source `customer_unique_id` in `users.user_unique_id`. Generate an internal UUID per accepted source identity; preserve original customer_id as `orders.customer_token`. On subsequent loads, look up the existing source identity and map orders to its stored UUID. Masters are inserted only; existing orders and their children are immutable snapshots and are not supplemented on rerun. Changed existing source records require a separately reviewed correction migration, not an implicit upsert.

Choose the lexicographically smallest complete `(ZIP, city, state)` address per buyer. This is deterministic under reordering and preserves one coherent source address; it is not claimed to be the latest residence. Preserve ZIP leading zeroes with zfill(5), reject malformed ZIPs and uppercase state codes. Invalid/missing buyer identities, malformed UUIDs and duplicate keys are recorded as rejections.

## Validation policy

Money uses Decimal from source strings, is finite/nonnegative, fits NUMERIC(10,2), and is never silently rounded. Sequence/installment fields must fit positive SMALLINTs. Historical installment zero is explicitly normalized to one and recorded. Unknown or invalid nullable product dimensions/metadata become NULL with normalization events, never invented one-unit measurements.

Dates use `pd.to_datetime(..., errors='coerce')`. Naive timestamps default to America/Sao_Paulo; this is an explicit source-timezone assumption, configurable per run. Ambiguous/nonexistent DST times and malformed nonempty dates are rejected. Optional blank dates remain NULL; purchase time is required. A delivery estimate at a nonexistent local midnight is quarantined rather than silently shifted. Confirm the dataset timezone convention before production ingestion.

Reject orphaned children. A rejected financial child poisons its complete parent order even when remaining lines would happen to balance. Accepted orders must have both item and payment records and exact equality of total item price plus freight against allocated payments. Unbalanced or incomplete historical orders, together with all their accepted children, are quarantined. Source values are never rewritten to force balance.

## Audit and persistence

Each run writes `data/quarantine/<run-id>/quarantine.jsonl` and an atomically replaced summary.json. Events identify source table, CSV row, reason, severity and original record values. Normalization and rejection counts are distinct and may exceed unique rejected-row counts. Access to these files must be restricted because they contain source records. Missing required headers fail before a row-level report is available.

Audit files are written before target loading and retained when loading fails. All target writes use one SQLAlchemy transaction. A PostgreSQL advisory transaction lock serializes import runs, not normal checkout. Batches of 1000 rows use INSERT ... ON CONFLICT DO NOTHING. Existing identities are reused; existing order children are skipped as a unit. The returned inserted_counts distinguish new rows from accepted input rows. Concurrent modifications by arbitrary administrators are outside this insert-only contract.

Historical imports create status baseline events through the audit trigger but do not invent past transitions or pending financial liabilities. Pending liabilities are created only by live checkout. The raw CSVs remain the authoritative source for quarantined exceptions.

## Tests and evidence

See tests/test_cleaner.py and tests/test_postgres.py for invalid identifiers, money, geography, source timezone, quarantine durability, repeat ingestion and PostgreSQL integrity. Verification counts and measured performance/recovery results are recorded in docs/07_change_log_2026-10-23.md. No source records are removed from the raw CSVs.
