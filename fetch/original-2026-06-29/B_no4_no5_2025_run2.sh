# Recovered from the Claude Code session log of 29 June 2026 (the code ran
# inline or from a temporary file that no longer exists). Kept verbatim; the
# only edits are sanitising: no token was in the code (it read the token from
# the environment); temporary/absolute paths are replaced by placeholders
# such as "$VENV". entsoe-py 0.8.0. Superseded by ../fetch_a75.py.
#
# B - NO4 and NO5 2025, re-run of A for the zones A did not reach.
# Started 2026-06-29T10:00:23Z (Bash). Skips files that exist.
# Wrote: NO4_generation_2025.csv (10:01:22Z), NO5_generation_2025.csv (10:01:51Z).
# md5 check (18 Dec 2026): md5 in _fetchlog.txt equals the file for both
#   (NO4 1158f66691a7f2ab9706767fddc8c49a, NO5 a34e754cfdbd663d5ce8dd701bb63da3).
#
set -a; . ~/.config/khepri/entsoe.env 2>/dev/null; set +a
"$VENV"/bin/python << 'PYEOF'
import os, time, hashlib, pandas as pd
from entsoe import EntsoePandasClient
OUT=os.path.expanduser('~/khepri-data/raw/entsoe-rest')
c=EntsoePandasClient(api_key=os.environ['ENTSOE_API_TOKEN'])
start=pd.Timestamp('2025-01-01T00:00Z'); end=pd.Timestamp('2026-01-01T00:00Z')
log=open(os.path.join(OUT,'_fetchlog.txt'),'a')
for z in ['NO_4','NO_5']:
    zid=z.replace('_','')
    fp=os.path.join(OUT,f'{zid}_generation_2025.csv')
    if os.path.exists(fp) and os.path.getsize(fp)>0:
        print(f"{zid}: finnes alt, hopper over"); continue
    for attempt in (1,2):
        try:
            df=c.query_generation(z, start=start, end=end)
            if isinstance(df.columns, pd.MultiIndex):
                keep=[col for col in df.columns if col[1]=='Actual Aggregated']
                df=df[keep]; df.columns=[col[0] for col in df.columns]
            df.to_csv(fp)
            m=hashlib.md5(open(fp,'rb').read()).hexdigest()
            log.write(f"{zid} 2025 HTTP200 intervals={len(df)} md5={m}\n"); log.flush()
            print(f"{zid}: skrevet, intervaller={len(df)}")
            break
        except Exception as e:
            msg=str(e)[:160]
            if '429' in msg and attempt==1:
                print(f"{zid}: 429 backoff 60s"); time.sleep(60); continue
            print(f"{zid}: FEIL {type(e).__name__} {msg}"); break
    time.sleep(5)
log.close()
print("OK fetch-fase ferdig")
PYEOF
