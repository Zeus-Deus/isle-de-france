"""The wave sheets are raster-only. Their full flat BLAS must not evict real coastal detail."""
from pathlib import Path
import sys,json
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
work=(root/'Source/MorneWorkshop/ShoreWorkshop.cpp').read_text()
assert 'bSupportRayTracing=false' in work and 'support_ray_tracing' in work,'raster-only expedition sea still builds always-resident acceleration structures'
runtime=(root/'Source/Morne/Fieldwork.cpp').read_text()
assert 'FarWater->SetVisibleInRayTracing(false)' in runtime
for key in ('SM_SeaBay','SM_SeaCrossing','SM_Swell'):
 assert '"'+key+'"' in work.split('bSupportRayTracing=false')[0].split('Settings.DistanceFieldResolutionScale')[-1]
if len(sys.argv)>2:
 report=json.loads(Path(sys.argv[2]).read_text())
 for name in ('SM_SeaBay','SM_SeaCrossing','SM_Swell'):
  assert not report[name]['support_ray_tracing'] and not report[name]['nanite'] and report[name]['material']=='M_WestPass'
 assert report['SM_DialHand']['support_ray_tracing'] and report['SM_DialHand']['material']=='M_Stride'
print('No flat TLAS proxy on the three already raster-only sheets. Preserve hardware GI on solids.')
