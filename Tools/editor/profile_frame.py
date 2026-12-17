"""Keep the proof tied to UE's actual timed GPU scopes across async and graphics queues."""
from pathlib import Path
import sys,json,re
p=Path(sys.argv[1]);txt=(p.parent/(p.name+'.log')).read_text(errors='replace');m=json.loads((p/'take.json').read_text());summary=[]
for line in txt.splitlines():
    if 'LogRHI: Display:' not in line or ' ms |' not in line: continue
    values=re.findall(r'([\d.]+) ms \|',line);key=line.rsplit(' ms |',1)[1].strip().rstrip('|').rstrip()
    if not values:continue
    if re.match(r'^(?:LumenSceneLighting$|LumenScreenProbeGather$|LumenReflections$|SLW::LumenReflections$|LumenSceneUpdate:|RayTracingScene$|[A-Za-z]*HardwareRayTracing|LumenDirectLightingHardwareRayTracingCS|DiffuseIndirectComposite\(|SingleLayerWater$|VirtualShadowMapProjection$|ShadowDepths$|BasePass$|TemporalSuperResolution|Tonemap |ScreenProbeGatherScreenData$)',key):
        summary.append(dict(scope=key,inclusive_ms=float(values[-1])))
assert any('HardwareRayTracingCS' in r['scope'] for r in summary) and any('DiffuseIndirect=ScreenProbeGather' in r['scope'] for r in summary)
assert any('SLW::LumenReflections' in r['scope'] for r in summary)
r={'capture':p.name,'engine':m['engine'],'resolution':[m['w'],m['h']],'route':m['route'],'note':'Individual ProfileGPU scopes from parallel queues; overlapping times cannot be summed. Not an FPS benchmark.','timings':summary}
(p/'profile.json').write_text(json.dumps(r,indent=2));print(p.name,len(summary),'named timed GPU scopes')
