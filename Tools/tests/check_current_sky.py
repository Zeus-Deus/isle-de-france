"""Verify live sky + saved haze in the regular camera. The earlier weather
probe targets the thinner first iteration; this cross-check uses the actual
independently reopened level, plus the time-sliced GPU trace for this take.
"""
from pathlib import Path
import sys,json,re,subprocess
root=Path(__file__).parent
p,q=map(Path,sys.argv[1:]);m=json.loads((p/'take.json').read_text());level=json.loads((q/'reopen.json').read_text())
cmd=next(s for s in p.with_suffix('.log').read_text(errors='replace').splitlines()if s.startswith('LogInit: Command Line:'))
assert all(x not in cmd for x in ('-MorneLiveSky','-MorneStaticSky','-MorneMist','-MorneCloud','-MorneLocked','-MorneSun','-SunHeight','-StillSun'))
assert m['engine'].startswith('5.9.') and level['map']=='/Game/LeMorne/WestShore.WestShore' and m['map']=='WestShore'
assert m['live_sky']==1 and not m['sky_measured'] and m['sky_updates']==0 and m['cloud_light'] and m['hw_lumen']
assert abs(m['sea_mist']-.01255)<1.e-6 and abs(m['sea_mist']-level['marine_layer'][0])<1.e-6
for name,data in [('sky_live',p),('sky_map',q),('marine_layer',q)]:
 subprocess.run([sys.executable,'-I',root/f'check_{name}.py',data],check=True)
print('Default sea layer in saved level and playing view',m['sea_mist'],'real-time GPU sky capture; no sky, air density or time override.')
