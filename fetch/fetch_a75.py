"""Fetch ENTSO-E Actual Generation per Production Type (A75/A16) for the nine
Nordic bidding zones used by khepri (NO1-NO5, SE1-SE4).

This is the fetch code behind the raw CSVs that `src/khepri/ci.py` reads from
KHEPRI_RAW. It merges the four pieces of code that produced the published raw
data on 29 June 2026 (kept verbatim, sanitised, in `original-2026-06-29/`).
The data logic is unchanged from those originals:

  * `EntsoePandasClient.query_generation(<EIC>, start, end)` with entsoe-py
    0.8.0, i.e. documentType=A75, processType=A16, no psrType filter;
  * one request per zone and calendar year, window [YYYY-01-01T00:00Z,
    YYYY+1-01-01T00:00Z) in UTC;
  * if the result has MultiIndex columns, keep only the 'Actual Aggregated'
    columns and flatten them to the production-type name;
  * `DataFrame.to_csv` to `{ZONE}_generation_{YEAR}.csv`.

Only retrying, logging and the skipping of existing files differ from the
originals (see fetch/QUERIES.md).

Usage:
    export ENTSOE_API_KEY=...          # Transparency Platform token
    export KHEPRI_RAW=/path/to/raw     # output directory (read by ci.py)
    python fetch/fetch_a75.py                      # all nine zones, 2021-2025
    python fetch/fetch_a75.py --zones NO1 SE3 --years 2025

The token is read only from the environment variable ENTSOE_API_KEY. It is
never printed, logged or written to the fetch log; error text is scrubbed
before it is shown.
"""

import argparse
import datetime as dt
import hashlib
import json
import logging
import os
import re
import sys
import time

import pandas as pd
import requests
from entsoe import EntsoePandasClient

# Bidding-zone EIC codes (in_Domain). They are sent to the API as given here.
# NO codes are identical to entsoe-py 0.8.0 `mappings.Area.NO_1..NO_5`;
# SE codes are identical to the SE fetch of 29 June 2026 and to ADR-0006.
ZONES = {
    "NO1": "10YNO-1--------2",
    "NO2": "10YNO-2--------T",
    "NO3": "10YNO-3--------J",
    "NO4": "10YNO-4--------9",
    "NO5": "10Y1001A1001A48H",
    "SE1": "10Y1001A1001A44P",
    "SE2": "10Y1001A1001A45N",
    "SE3": "10Y1001A1001A46L",
    "SE4": "10Y1001A1001A47J",
}
YEARS = [2021, 2022, 2023, 2024, 2025]

THROTTLE_S = 5      # pause between requests (as in all originals)
BACKOFF_S = 90      # pause before a retry of a transient error
MAX_ATTEMPTS = 3    # attempts per zone-year
LOG_NAME = "_fetchlog_a75.jsonl"

# entsoe-py logs request parameters (including the token) at DEBUG level.
logging.getLogger("entsoe").setLevel(logging.WARNING)


def scrub(text, token):
    """Remove the token from any text before it is printed or logged."""
    text = str(text)
    if token:
        text = text.replace(token, "[REDACTED]")
    return re.sub(r"(securityToken=)[^&\s'\"]+", r"\1[REDACTED]", text)


def is_transient(exc):
    """One retry rule: HTTP 429, any 5xx, and a 400 whose body says
    'Timeout deadline' (transient on the ENTSO-E side)."""
    if not isinstance(exc, requests.HTTPError) or exc.response is None:
        return False
    status = exc.response.status_code
    if status == 429 or 500 <= status < 600:
        return True
    return status == 400 and "Timeout deadline" in (exc.response.text or "")


def http_status(exc):
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        return exc.response.status_code
    return None


def file_digest(path, algo):
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def log(out_dir, entry):
    entry = {"ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), **entry}
    with open(os.path.join(out_dir, LOG_NAME), "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(json.dumps(entry, ensure_ascii=False), flush=True)


def fetch_zone_year(client, token, out_dir, zone, year, force):
    eic = ZONES[zone]
    fp = os.path.join(out_dir, f"{zone}_generation_{year}.csv")
    if not force and os.path.exists(fp) and os.path.getsize(fp) > 0:
        log(out_dir, {"zone": zone, "year": year, "status": "skipped-exists"})
        return True
    start = pd.Timestamp(f"{year}-01-01T00:00Z")
    end = pd.Timestamp(f"{year + 1}-01-01T00:00Z")
    base = {"zone": zone, "eic": eic, "year": year,
            "start": start.isoformat(), "end": end.isoformat()}
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            df = client.query_generation(eic, start=start, end=end)
            if isinstance(df.columns, pd.MultiIndex):
                keep = [col for col in df.columns if col[1] == "Actual Aggregated"]
                df = df[keep]
                df.columns = [col[0] for col in df.columns]
            df.to_csv(fp)
            log(out_dir, {**base, "status": "ok", "attempt": attempt,
                          "rows": len(df), "cols": list(df.columns),
                          "file": os.path.basename(fp),
                          "md5": file_digest(fp, "md5"),
                          "sha256": file_digest(fp, "sha256")})
            return True
        except Exception as e:  # noqa: BLE001 - logged, scrubbed, then decided
            transient = is_transient(e)
            log(out_dir, {**base, "status": "error", "attempt": attempt,
                          "http": http_status(e), "transient": transient,
                          "error": f"{type(e).__name__}: {scrub(e, token)[:200]}"})
            if transient and attempt < MAX_ATTEMPTS:
                time.sleep(BACKOFF_S)
                continue
            return False
    return False


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--zones", nargs="+", default=list(ZONES), choices=list(ZONES))
    p.add_argument("--years", nargs="+", type=int, default=YEARS)
    p.add_argument("--out", default=os.environ.get("KHEPRI_RAW"),
                   help="output directory (default: $KHEPRI_RAW)")
    p.add_argument("--force", action="store_true",
                   help="overwrite existing files (default: skip them)")
    a = p.parse_args(argv)

    token = os.environ.get("ENTSOE_API_KEY")
    if not token:
        sys.exit("ENTSOE_API_KEY is not set")
    if not a.out:
        sys.exit("set KHEPRI_RAW or pass --out")
    os.makedirs(a.out, exist_ok=True)

    client = EntsoePandasClient(api_key=token)
    jobs = [(z, y) for y in a.years for z in a.zones]
    failed = []
    for i, (zone, year) in enumerate(jobs):
        if not fetch_zone_year(client, token, a.out, zone, year, a.force):
            failed.append(f"{zone} {year}")
        if i < len(jobs) - 1:
            time.sleep(THROTTLE_S)
    print(f"done: {len(jobs) - len(failed)}/{len(jobs)} ok"
          + (f"; failed: {', '.join(failed)}" if failed else ""), flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
