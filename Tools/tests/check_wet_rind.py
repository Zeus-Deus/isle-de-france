"""Dry origins and unaltered wet toes in the native chart. Restrict additional
spindrift to velocities measured off the centre of emergent basalt, not a
constant offset on the waterline in a hero image or a random pulse.
"""
from pathlib import Path
import sys,json,numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());q={z['name']:z for z in m['materials']}
for key in ('M_Basalt','M_Reef','M_Ledge'):
 b=q[key]['blocks'][0];assert b['inputs']['WetContact']=='T_FootingWater' and 'breakerMass' in b['code'] and 'retreat' in b['code'],'oil sheen lacks visible dry interval'
 assert not any(v in b['inputs'].values() for v in ('CameraOrigin','Eye'))
 assert 'Glow' not in b['outputs']
if '--reopen' in sys.argv:
 a=json.loads((p/'package-scan.json').read_text())['textures']['T_FootingWater'];assert a['resident'] and a['raw_mips'] and a['w']==4096 and a['h']==1024 and not a['srgb']
print('Saturated skin drains from shoulders; velocity lookup survives on all rock types')
