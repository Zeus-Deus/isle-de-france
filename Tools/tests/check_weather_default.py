"""Validate time-sliced capture as the ordinary no-option path, independent
of the study switch, and keep a fixed fallback on a separate code path.
"""
from pathlib import Path
import sys,json
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());txt=(p.parent/(p.name+'.log')).read_text(errors='replace');assert m['engine'].startswith('5.9.')
assert '-MorneLiveSky' not in txt and '-MorneStaticSky' not in txt
assert m.get('live_sky')==1 and not m.get('sky_measured',False) and m['sky_updates']==0,'default still depends on the very first static sky'
assert 0<m['sea_mist']<.01 and m['cloud_light'] and m['hw_lumen']
print('Live sky by default; no manual once-a-run capture')
