# Recovered from the Claude Code session log of 29 June 2026 (the code ran
# inline or from a temporary file that no longer exists). Kept verbatim; the
# only edits are sanitising: no token was in the code (it read the token from
# the environment); temporary/absolute paths are replaced by placeholders
# such as "$VENV". entsoe-py 0.8.0. Superseded by ../fetch_a75.py.
#
# C - NO1-NO5 2021-2024. Written as a temporary script (khepri-fetch-years.py)
# at 2026-06-29T15:10:29Z and started unchanged at 15:10:58Z with
#   set -a; . ~/.config/khepri/entsoe.env; set +a
#   nohup "$VENV"/bin/python khepri-fetch-years.py > khepri-fetch.log 2>&1 &
# Wrote: NO{1..5}_generation_{2021..2024}.csv, 20 files, 15:11:30Z-15:20:31Z.
# md5 check (18 Dec 2026): md5 in _fetchlog.txt equals the file for 20 of 20.
# (A copy with YEARS = [2019, 2020] was run at 15:46Z; outside 2021-2025.)
#
import os, time, hashlib, glob
import pandas as pd
from entsoe import EntsoePandasClient

OUT = os.path.expanduser("~/khepri-data/raw/entsoe-rest")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "_fetchlog.txt"), "a")

c = EntsoePandasClient(api_key=os.environ["ENTSOE_API_TOKEN"])
ZONES = ["NO_1", "NO_2", "NO_3", "NO_4", "NO_5"]
YEARS = [2021, 2022, 2023, 2024]

def fetch(zone, year):
    zid = zone.replace("_", "")
    fp = os.path.join(OUT, f"{zid}_generation_{year}.csv")
    if os.path.exists(fp) and os.path.getsize(fp) > 0:
        print(f"{zid} {year}: finnes, hopper over", flush=True)
        return
    start = pd.Timestamp(f"{year}-01-01T00:00Z")
    end = pd.Timestamp(f"{year+1}-01-01T00:00Z")
    for attempt in (1, 2, 3):
        try:
            df = c.query_generation(zone, start=start, end=end)
            if isinstance(df.columns, pd.MultiIndex):
                keep = [col for col in df.columns if col[1] == "Actual Aggregated"]
                df = df[keep]
                df.columns = [col[0] for col in df.columns]
            df.to_csv(fp)
            m = hashlib.md5(open(fp, "rb").read()).hexdigest()
            LOG.write(f"{zid} {year} HTTP200 intervals={len(df)} cols={len(df.columns)} md5={m}\n")
            LOG.flush()
            print(f"{zid} {year}: OK intervals={len(df)}", flush=True)
            return
        except Exception as e:
            msg = str(e)[:160]
            LOG.write(f"{zid} {year} attempt{attempt} ERROR {msg}\n"); LOG.flush()
            if "429" in msg and attempt < 3:
                print(f"{zid} {year}: 429 backoff 90s", flush=True); time.sleep(90); continue
            print(f"{zid} {year}: FEIL {msg}", flush=True); return

for year in YEARS:
    for zone in ZONES:
        fetch(zone, year)
        time.sleep(5)  # throttle mellom kall
LOG.close()
print("FETCH-FERDIG", flush=True)
