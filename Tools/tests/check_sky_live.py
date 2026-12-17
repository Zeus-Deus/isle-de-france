"""Verify live sky using actual GPU passes, not a component flag or a
software read of stale capture-only spherical harmonics. In realtime mode the
sky irradiance lives on the GPU. A CPU SH read is only valid in static mode.
"""
from pathlib import Path
import sys,json,re
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());txt=(p.parent/(p.name+'.log')).read_text(errors='replace');assert m['working_hdr'] and m['rt_lumen_active']
assert m.get('live_sky') and not m.get('sky_measured',False),'no real-time sky capture'
scopes=[x.split(' ms |')[-1].strip(' |')for x in txt.splitlines() if 'LogRHI: Display:' in x and ' ms |' in x];hits=[s for s in scopes if re.search('^CaptureConvolveSkyEnvMap$|CaptureSky|RealTime.*Capture|Sky.*Capture|RealTime.*SkyLight|SkyLight.*RealTime',s,re.I)];print('Live sky timed passes',hits[:6]);assert hits and 'LumenScreenProbeGather' in scopes,'no live sky dispatch'
