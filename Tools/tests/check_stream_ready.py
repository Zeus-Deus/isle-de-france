"""The live relay must not paint a fallback between sampled screenshots.
Look in the actual game log after the broker opens as well as observer samples.
Do not use this instead of checking the visible stream or browser cadence.
"""
from pathlib import Path
import sys,re,json
p=Path(sys.argv[1]);log=p.read_text(errors='replace');start='LEMURIA stream prewarm complete 1'
assert log.count(start)==1,'no unique game admission'
head,live=log.split(start)
forbidden=('Ray Tracing PSO is not ready','LEMURIA late work','Failed to compile Material','Default Material will be used','Preparing Mesh','LogMaterial: Error:','LogShaderCompilers: Error:','Ensure condition failed','Fatal error:')
reject={s:live.count(s) for s in forbidden if s in live}
assert not re.search('DisableAllScreenMessages|RayTracing.ShowOnScreenWarnings[ :=]+0',log,re.I)
observed=dirty=0
for folder in sys.argv[2:]:
    root=Path(folder);series=list(root.glob('*.jsonl'));assert series,root.name
    for data in series:
        for row in data.read_text().splitlines():
            q=json.loads(row);observed+=1
            if q['pending']:dirty+=1
print('Off-clock RT fallbacks',head.count(forbidden[0]),'during play',reject,'checked',observed,'with work pending',dirty)
assert not dirty and not reject,'unfinished materials were exposed to the player'
assert 'LEMURIA live admission' in head and 'pending=0' in head.split('LEMURIA live admission')[-1]
assert 'LogExit: Exiting.' in live and p.with_suffix('.rc').read_text().strip()=='0','no clean shutdown'
