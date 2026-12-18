# ENTSO-E API queries behind the raw data

The per-zone results in this repository are computed from ENTSO-E Transparency
Platform data set **Actual Generation per Production Type**. The raw
CSVs are not committed (licence and size; see `.gitignore`). They are fetched
with [`fetch_a75.py`](fetch_a75.py), and this file records the exact queries.

## Query

One HTTP `GET` per zone and calendar year to `https://web-api.tp.entsoe.eu/api`,
issued by `entsoe-py==0.8.0` (`EntsoePandasClient.query_generation`, pinned in
`requirements.txt`), with these parameters:

| Parameter | Value |
|---|---|
| `documentType` | `A75` (Actual generation per type) |
| `processType` | `A16` (Realised) |
| `in_Domain` | the zone's EIC code (table below) |
| `periodStart` | `YYYY01010000` (UTC) |
| `periodEnd` | `(YYYY+1)01010000` (UTC) |
| `psrType` | not set, so all production types are returned |
| `securityToken` | the user's API token, read from `ENTSOE_API_KEY`; never logged |

| Zone | `in_Domain` (EIC) | Time zone of the CSV index |
|---|---|---|
| NO1 | `10YNO-1--------2` | Europe/Oslo |
| NO2 | `10YNO-2--------T` | Europe/Oslo |
| NO3 | `10YNO-3--------J` | Europe/Oslo |
| NO4 | `10YNO-4--------9` | Europe/Oslo |
| NO5 | `10Y1001A1001A48H` | Europe/Oslo |
| SE1 | `10Y1001A1001A44P` | Europe/Stockholm |
| SE2 | `10Y1001A1001A45N` | Europe/Stockholm |
| SE3 | `10Y1001A1001A46L` | Europe/Stockholm |
| SE4 | `10Y1001A1001A47J` | Europe/Stockholm |

The EIC codes are the bidding-zone codes in entsoe-py 0.8.0 (`mappings.Area`);
for SE they are also recorded in `docs/decisions/0006-se-per-sone.md`.
`10YSE-1--------K` is the Swedish country aggregate and is **not** used.

**Periods:** 2021, 2022, 2023, 2024 and 2025, one request per zone-year, for
both countries. **Resolution:** as published, not resampled. In the raw data
used for the published results, 2021-2024 are hourly (8 760 or 8 784 rows; SE
2022 has 8 759 rows, with one 2-hour step in the returned series). 2025 mixes
60- and 15-minute intervals (27 912 rows per NO zone, 10 923 rows per SE zone).

## From response to CSV

entsoe-py parses the XML into a DataFrame indexed by interval start in the
zone's local time. If the columns are a MultiIndex (production type ×
`Actual Aggregated` / `Actual Consumption`), only `Actual Aggregated` is kept
and the columns are flattened to the production-type name. The frame is
written with `DataFrame.to_csv` to:

    $KHEPRI_RAW/{ZONE}_generation_{YEAR}.csv      e.g. NO1_generation_2025.csv

## Link to KHEPRI_RAW

`src/khepri/ci.py:26` reads the directory from the environment variable
`KHEPRI_RAW`; `ci.py`, `drift.py` and `forecast.py` open
`{ZONE}_generation_{YEAR}.csv` in it. `fetch_a75.py` writes all nine zones to
that one directory (`--out`, default `$KHEPRI_RAW`):

```bash
export ENTSOE_API_KEY=...            # ENTSO-E Transparency Platform token
export KHEPRI_RAW=/path/to/entsoe-csvs
python fetch/fetch_a75.py            # NO1-NO5 and SE1-SE4, 2021-2025
```

Each written file gets a line in `$KHEPRI_RAW/_fetchlog_a75.jsonl` with the
zone, EIC, period, row count, columns, md5 and sha256. Existing files are
skipped unless `--force` is given. ENTSO-E can revise published data, so a later
fetch may differ from the files used for the published results. Compare the
logged checksums before you rely on a new fetch.

## Relation to the original fetch code

The published raw data were fetched on 29 June 2026 by four pieces of code,
kept verbatim (sanitised) in [`original-2026-06-29/`](original-2026-06-29/),
each with a header that states when it ran, which files it wrote and how the
md5 of those files checks out:

| | Code | Data |
|---|---|---|
| A | `A_no_2025_run1.sh` | NO1-NO3 2025 |
| B | `B_no4_no5_2025_run2.sh` | NO4-NO5 2025 |
| C | `C_no_2021_2024.py` | NO1-NO5 2021-2024 |
| D | `D_se_2021_2025.py` | SE1-SE4 2021-2025 |

`fetch_a75.py` merges A-D with the **same data logic**: the same query, the same
UTC calendar-year window, the same `Actual Aggregated` column filter (D wrote
it with `xs`, which gives the same columns) and the same CSV writer and file
name. The EIC code is now passed directly for every zone. A-C passed the zone name (`NO_1`), which entsoe-py 0.8.0 maps to the same
code, and D already passed the EIC. Only the following differ:

- **Retries:** one rule replaces the four variants. Up to 3 attempts with a
  90 s pause, on HTTP 429, any 5xx, and a 400 whose body contains
  `Timeout deadline`. In the originals: A and B made one retry after 60 s on
  a 429. C made up to 3 attempts, pausing 90 s after a 429. D made up to 3
  attempts on any error (90 s after a 429, 5 s otherwise). entsoe-py's own
  retry of connection errors (default 3 tries, 10 s apart) is unchanged.
- **Logging:** one JSON-lines fetch log with md5 and sha256 per file, with the
  token scrubbed from all error text. This replaces `_fetchlog.txt` (A-C) and
  `se/fetchlog.json` (D).
- **Existing files** are skipped by default, as in B and C. A and D
  overwrote them.
- The NO4 gas-share printout at the end of A is analysis, not fetch logic,
  and is left out.

The pause of 5 s between requests is unchanged.

**Check, 18 December 2026:** `fetch_a75.py` re-fetched NO1 and SE3 for 2025.
Both files were byte-identical to the raw files used for the published results
(sha256 NO1 `aaac9bf846a607604dc3086e297141f071158dd4c0e4c33527a084e527d909f3`,
SE3 `01ab164a9364a17f403d7f5947c41932122b52f505f48a6955cd3fd8bc7daf20`).
That covers 27 912 and 10 923 rows, and March 2025 is identical cell by cell.
