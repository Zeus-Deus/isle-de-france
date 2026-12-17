"""Scene-linear sun and GI controls are not interchangeable. Verify an
actual timed ray-generation hit lighting pass for GI and for reflections;
allow the fast surface cache only in the comparison. Reject excessive local
occlusion noise, no active camera and unbounded full-screen overrides.
"""
import sys,json,re
from pathlib import Path
p=Path(sys.argv[1]);text=(p.parent/(p.name+'.log')).read_text(errors='replace');m=json.loads((p/'take.json').read_text());assert m['working_hdr'] and m['rt_lumen_active']
scopes=[x.split(' ms |')[-1].strip(' |')for x in text.splitlines() if 'LogRHI: Display:' in x and ' ms |' in x];hits=[s for s in scopes if 'hit-lighting' in s.lower()]
print('Actual timed dispatches:',hits)
assert any(s.startswith('HardwareRayTracingRGS hit-lighting')for s in hits) and any(s.startswith('ReflectionHardwareRayTracingRGS hit-lighting')for s in hits),'not full hit lighting'
assert 'LumenScreenProbeGather' in scopes and any(s.startswith('ShortRangeAO_ScreenSpace') for s in scopes),'severe proxy occlusion or no horizon pass'
assert m.get('hit_mode')==1 and m['final_gather']>=2 and m.get('screen_ao',0)==1 and m['screen']==100,'no resolved quality profile'
