# Recovered from the Claude Code session log of 29 June 2026 (the code ran
# inline or from a temporary file that no longer exists). Kept verbatim; the
# only edits are sanitising: no token was in the code (it read the token from
# the environment); temporary/absolute paths are replaced by placeholders
# such as "$VENV". entsoe-py 0.8.0. Superseded by ../fetch_a75.py.
#
# A - NO1-NO5 2025, first run. Started 2026-06-29T09:57:01Z (Bash).
# Wrote: NO1_generation_2025.csv (09:57:44Z, 1 957 999 B), NO2_... (09:58:22Z,
#   1 948 312 B), NO3_... (09:58:49Z, 2 115 971 B). The shell timed out after
#   2 min (exit 143) before NO4; the 'w' log was never flushed, so _fetchlog.txt
#   was left empty and these three files have no logged md5.
# md5 check (18 Dec 2026): sizes equal those reported by the session at
#   09:59:53Z; current md5 NO1 5d008fbaa22b4f29acc5a83abc60cc3c,
#   NO2 499cc7069478947ece2b698a66c29092, NO3 ff8de07b36b8fa5524b6ed1243bcb6f2.
#   NO1 2025 re-fetched on 18 Dec 2026 with ../fetch_a75.py is byte-identical
#   (sha256 aaac9bf846a607604dc3086e297141f071158dd4c0e4c33527a084e527d909f3).
# The trailing NO4 gas-share block is analysis, not fetch logic.
#
set -a; . ~/.config/khepri/entsoe.env 2>/dev/null; set +a
mkdir -p ~/khepri-data/raw/entsoe-rest
"$VENV"/bin/python << 'PYEOF'
import os, time, hashlib, pandas as pd
from entsoe import EntsoePandasClient
OUT=os.path.expanduser('~/khepri-data/raw/entsoe-rest')
LOG=open(os.path.join(OUT,'_fetchlog.txt'),'w')
c=EntsoePandasClient(api_key=os.environ['ENTSOE_API_TOKEN'])
start=pd.Timestamp('2025-01-01T00:00Z'); end=pd.Timestamp('2026-01-01T00:00Z')
zones=['NO_1','NO_2','NO_3','NO_4','NO_5']
results={}
for i,z in enumerate(zones):
    zid=z.replace('_','')  # NO1
    for attempt in (1,2):
        try:
            df=c.query_generation(z, start=start, end=end)
            # håndter consumption-kolonner (aggregated/consumption tuple-kolonner) -> behold generation
            if isinstance(df.columns, pd.MultiIndex):
                # kolonner som (type,'Actual Aggregated') vs (type,'Actual Consumption')
                keep=[col for col in df.columns if col[1]=='Actual Aggregated']
                df=df[keep]; df.columns=[col[0] for col in df.columns]
            fp=os.path.join(OUT,f'{zid}_generation_2025.csv')
            df.to_csv(fp)
            m=hashlib.md5(open(fp,'rb').read()).hexdigest()
            idx=df.index
            res=int((idx[1]-idx[0]).total_seconds()//60) if len(idx)>1 else '?'
            nan_pct=df.isna().mean().mean()*100
            results[zid]=df
            LOG.write(f"{zid} 2025 HTTP200 intervals={len(idx)} res={res}min cols={len(df.columns)} md5={m}\n")
            print(f"{zid}: intervaller={len(idx)} res={res}min typer={len(df.columns)} NaN={nan_pct:.1f}% md5={m[:12]}")
            print(f"     typer: {list(df.columns)}")
            break
        except Exception as e:
            msg=str(e)[:160]
            LOG.write(f"{zid} attempt{attempt} ERROR {type(e).__name__} {msg}\n")
            if '429' in msg and attempt==1:
                print(f"{zid}: 429 — backoff 60s, ett retry"); time.sleep(60); continue
            print(f"{zid}: FEIL {type(e).__name__} {msg}"); break
    time.sleep(5)  # throttle mellom soner
LOG.close()
print("\n=== NO4 gass-sesongsjekk (kvartalsvis andel av total MWh) ===")
if 'NO4' in results:
    d=results['NO4'].copy()
    gas_col=[c for c in d.columns if 'Fossil Gas' in str(c)]
    if gas_col:
        gas=d[gas_col[0]].fillna(0); tot=d.fillna(0).sum(axis=1)
        q=pd.DataFrame({'gas':gas,'tot':tot})
        q['quarter']=q.index.quarter
        for qq in [1,2,3,4]:
            sub=q[q['quarter']==qq]
            share=sub['gas'].sum()/sub['tot'].sum()*100 if sub['tot'].sum()>0 else float('nan')
            gmean=sub['gas'].mean()
            print(f"  Q{qq} 2025: gass-andel {share:.2f}%  | gass-snitt {gmean:.1f} MW  (n={len(sub)})")
        print(f"  HELÅR: gass-andel {gas.sum()/tot.sum()*100:.2f}%  gass-snitt {gas.mean():.1f} MW")
    else:
        print("  NO4: ingen Fossil Gas-kolonne!")
PYEOF
