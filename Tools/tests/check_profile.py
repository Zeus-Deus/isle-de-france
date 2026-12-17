"""Pass-name proof for a profiler-only run, not a frame-time benchmark."""
from pathlib import Path
import sys,re,json
p=Path(sys.argv[1]);s=p.read_text(errors='replace');rows=s.splitlines()
# Inspect GPU scopes, not project settings, command-line text or shader precache records.
scopes=[x for x in rows if re.search(r'(LogRHI|LogVulkanRHI|LogGPUProfiler|LogRenderCore|LogGPUStats|LogRenderer|LogGpuProfiler)',x) and re.search(r'[0-9]\.[0-9]+\s*(?:ms|%|│|\|)',x,re.I)]
assert any('Lumen' in x for x in scopes),'No profiled Lumen work'
rt=[x for x in scopes if re.search(r'HardwareRayTracing|HardwareRayTrace|HWRT|Hardware Ray Tracing|TraceHardware',x,re.I)]
assert rt,'No traced hardware ray pass in profiler'
assert any('ScreenProbeGather' in x.replace(' ','') for x in scopes),'No indirect screen probes'
print('GPU profiler',len(scopes),'timed scopes;',len(rt),'hardware ray tracing scopes')
for i in rt[:3]:print(i.strip()[:190])
