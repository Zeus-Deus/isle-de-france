"""Guard real UE5.9 geometry residency, independent of the upload policy.
A clean fixed-step frame does not qualify a normal game window: the renderer
can draw warnings at a different stage. Also check the window separately.
"""
from pathlib import Path
import sys,json,re
p=Path(sys.argv[1]);meta=json.loads((p/'take.json').read_text());log=p.with_suffix('.log').read_text(errors='replace')
assert meta['packaged'] and meta['ray_tracing'] and meta['hw_lumen']
assert meta.get('rt_resident_pool_mb',0)*.20>303.175, 'the resident set consumes the streaming allowance'
assert meta['rt_resident_pool_mb']<=2048 and meta['rt_resident_lods']>=1
assert meta['rt_resident_warning_percent']==20, 'do not hide the residency warning'
assert f"r.RayTracing.ResidentGeometryMemoryPoolSizeInMB:{meta['rt_resident_pool_mb']}" in log
assert not re.search('DisableAllScreenMessages|RayTracing.ShowOnScreenWarnings[ :=]+0',log,re.I)
print('Ray-tracing geometry budget, MiB',meta['rt_resident_pool_mb'],'resident LODs',meta['rt_resident_lods'],'standard warning threshold',meta['rt_resident_warning_percent'])
