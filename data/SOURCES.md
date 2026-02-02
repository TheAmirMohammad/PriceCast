# Data sources

Daily spot prices from the U.S. Energy Information Administration (EIA), redistributed by FRED
(Federal Reserve Bank of St. Louis). Keyless CSV download. Retrieved 2026-11-18.

| key | series | FRED id | unit |
|---|---|---|---|
| wti | WTI crude oil spot, Cushing | DCOILWTICO | USD/barrel |
| brent | Brent crude oil spot, Europe | DCOILBRENTEU | USD/barrel |
| henry_hub | Henry Hub natural gas spot | DHHNGSP | USD/MMBtu |

URL pattern: `https://fred.stlouisfed.org/graph/fredgraph.csv?id=<FRED id>`.
Snapshots in `data/raw/` are committed so backtests are reproducible; `pricecast ingest --online`
refreshes them. EIA data is public domain; FRED asks for source attribution. Values can be revised
by the source: ingest keeps the latest value and reports the revision count.
