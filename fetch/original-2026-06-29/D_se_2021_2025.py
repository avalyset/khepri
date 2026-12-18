# Recovered from the Claude Code session log of 29 June 2026 (the code ran
# inline or from a temporary file that no longer exists). Kept verbatim; the
# only edits are sanitising: no token was in the code (it read the token from
# the environment); temporary/absolute paths are replaced by placeholders
# such as "$VENV". entsoe-py 0.8.0. Superseded by ../fetch_a75.py.
#
# D - SE1-SE4 2021-2025. Written as a temporary script (fetch_se.py) at
# 2026-06-29T19:03:40Z and started unchanged at 19:03:49Z with
#   nohup python3 fetch_se.py > ~/khepri-data/se/fetch_se.log 2>&1 &
# Wrote: SE{1..4}_generation_{2021..2025}.csv, 20 files, 19:04:26Z-19:10:52Z,
#   to a separate directory (~/khepri-data/se/raw/entsoe-rest).
# md5 check (18 Dec 2026): md5 in se/fetchlog.json equals the file for 20 of
#   20; se/done.marker reports 20/20 ok.

"""
SE1-SE4 generasjonsdata 2021-2025 fra ENTSO-E.
Kjøres med nohup i bakgrunn. Skriver fetchlog.json og done.marker ved ferdigstillelse.

Token-hygiene: token leses fra env, printes ALDRI.
Rate-limit: 5s throttle mellom hvert sone-år-kall. 429-backoff 90s, maks 3 retry.
"""

import os
import sys
import json
import time
import hashlib
import traceback
from pathlib import Path
from datetime import datetime

import pandas as pd
from dotenv import load_dotenv
from entsoe import EntsoePandasClient

# --- Konfig ---
load_dotenv(os.path.expanduser("~/.config/khepri/entsoe.env"))
TOKEN = os.environ.get("ENTSOE_API_TOKEN")
if not TOKEN:
    print("FEIL: ENTSOE_API_TOKEN ikke satt", flush=True)
    sys.exit(1)
print(f"Token: SET len={len(TOKEN)}", flush=True)

OUT_DIR = Path(os.path.expanduser("~/khepri-data/se/raw/entsoe-rest"))
OUT_DIR.mkdir(parents=True, exist_ok=True)

LOG_PATH = Path(os.path.expanduser("~/khepri-data/se/fetchlog.json"))
DONE_MARKER = Path(os.path.expanduser("~/khepri-data/se/done.marker"))

# EIC-koder per sone (verifisert mot ADR-0006)
ZONES = {
    "SE1": "10Y1001A1001A44P",
    "SE2": "10Y1001A1001A45N",
    "SE3": "10Y1001A1001A46L",
    "SE4": "10Y1001A1001A47J",
}

YEARS = [2021, 2022, 2023, 2024, 2025]

THROTTLE_S = 5
BACKOFF_S = 90
MAX_RETRY = 3

fetchlog = []

def md5file(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def log_entry(zone, year, http_status, note="", md5=""):
    entry = {
        "ts": datetime.utcnow().isoformat() + "Z",
        "zone": zone,
        "year": year,
        "http": http_status,
        "note": note,
        "md5": md5,
    }
    fetchlog.append(entry)
    LOG_PATH.write_text(json.dumps(fetchlog, indent=2))
    print(json.dumps(entry), flush=True)

def fetch_zone_year(client, zone, eic, year):
    start = pd.Timestamp(f"{year}-01-01", tz="UTC")
    end   = pd.Timestamp(f"{year+1}-01-01", tz="UTC")
    for attempt in range(1, MAX_RETRY + 1):
        try:
            df = client.query_generation(eic, start=start, end=end, psr_type=None)
            # entsoe-py returnerer DataFrame eller MultiIndex-DF
            if isinstance(df.columns, pd.MultiIndex):
                # Fjern Actual Consumption-lag om det finnes
                df = df.xs("Actual Aggregated", axis=1, level=1, drop_level=True) if "Actual Aggregated" in df.columns.get_level_values(1) else df
                # Prøv å ta første nivå
                try:
                    df = df.xs("Actual Aggregated", axis=1, level=1)
                except Exception:
                    df.columns = df.columns.get_level_values(0)
            out_path = OUT_DIR / f"{zone}_generation_{year}.csv"
            df.to_csv(out_path)
            md5 = md5file(out_path)
            log_entry(zone, year, 200, f"rows={len(df)} cols={list(df.columns)[:8]}", md5)
            return True
        except Exception as e:
            err_str = str(e)
            http = 429 if "429" in err_str else (401 if "401" in err_str else 0)
            note = f"attempt={attempt} err={err_str[:120]}"
            log_entry(zone, year, http, note)
            if http == 429:
                print(f"429 rate-limit — venter {BACKOFF_S}s", flush=True)
                time.sleep(BACKOFF_S)
            elif attempt == MAX_RETRY:
                print(f"FEIL etter {MAX_RETRY} forsøk: {zone} {year}", flush=True)
                return False
            else:
                time.sleep(THROTTLE_S)
    return False

def main():
    client = EntsoePandasClient(api_key=TOKEN)
    total = 0
    ok = 0
    for zone, eic in ZONES.items():
        for year in YEARS:
            total += 1
            success = fetch_zone_year(client, zone, eic, year)
            if success:
                ok += 1
            if total < len(ZONES) * len(YEARS):
                print(f"Throttle {THROTTLE_S}s ...", flush=True)
                time.sleep(THROTTLE_S)
    summary = {"total_calls": total, "ok": ok, "failed": total - ok, "done_at": datetime.utcnow().isoformat() + "Z"}
    DONE_MARKER.write_text(json.dumps(summary, indent=2))
    print(f"\nFERDIG: {ok}/{total} sone-år hentet. done.marker skrevet.", flush=True)

if __name__ == "__main__":
    main()
