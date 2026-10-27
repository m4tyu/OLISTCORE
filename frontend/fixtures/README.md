# Synthetic sample fixture

sample-orders.json is generated demonstration data, not a subset of the real Olist CSVs. It contains 3,600 synthetic orders with integer-cent item prices/freight, fictional seller names, current status labels and UTC purchase dates. The seed is 42; coverage is January 2017 through August 2018. The Data Quality page now uses actual local reports, separately from this fixture. Obsolete illustrative quality counts were removed from this fixture. Do not present these numbers as PostgreSQL results or the real ingestion audit.

The fixture is versioned to keep the preview deterministic. No identifiers, passwords, buyer tokens or quarantine records are copied from the working database. Any future data adapter must validate its own API contract and analyst authorization.

For the orange reference redesign, item categories were assigned deterministically from each synthetic item price (five illustrative category names). They are not copied from real product records. The assignment changes only category labels; item prices, dates, sellers, statuses and order totals are unchanged.

Synthetic canonical buyerId values were added with seed 20261027, including repeat buyers. They are invented identities, not real Olist customer IDs. Cohort observation ends on 2018-08-31.
