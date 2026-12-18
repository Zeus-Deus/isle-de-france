"""A displaced, unlit-by-sky spiral on actual water, not an image overlay."""
from pathlib import Path
import sys,math,json,re
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
recipe=(root/'Tools/expedition/courtpool.py').read_text();body=(root/'Tools/expedition/shaders/pool.hlsl').read_text(encoding='ascii')
source=(root/'Source/Morne/TideCourt.cpp').read_text()
assert 'Pool->CreateDynamicMaterialInstance(0)' in source and 'Ripples.Tick(' in source,'no player influence on pool'
vertex=body.split('// Facets')[0]
assert 'poolHeight+=' in vertex and 'wakeSlope' in vertex and 'normalSlope+=wakeSlope' in body
assert 'T_Sky' not in body+recipe and 'Glow=float3(0.,0.,0.)' in body
assert 'poolHeight' in recipe and 'world_normal=True' in recipe and 'Pool->SetVisibleInRayTracing(false)' in source
params=['PassageA','PassageB','PassageC','PassageD']
for name in params:
    assert name in vertex and name in recipe and ('TEXT("'+name+'")')in source,name
k,omega,speed=[float(re.search(r'float '+key+'=([0-9.]+);',vertex)[1]) for key in ('wakeK','wakeOmega','wakeSpeed')]
assert 10.<k<22. and abs(omega**2-9.81*k-.000073*k**3)<.12
assert abs(speed-(9.81+3*.000073*k*k)/(2.*omega))<.003
scatter=list(map(float,re.search(r'Scatter=float3\((.*?)\)',body)[1].split(',')))
assert all(0.<v<.00000065 for v in scatter),'room has the ambient scatter of open air'
if len(sys.argv)>2:
    art=json.loads((Path(sys.argv[2])/'manifest.json').read_text())
    mat=next(m for m in art['materials'] if m['name']=='M_CourtPool');assert mat['blocks'][0]['code']==body
    for graph in mat['blocks']:
        assert all(graph['inputs'][name]=='V:0,0,-1'for name in params)
        assert 'wakeSpeed' in graph['code']
print('Finite wake packets on world-space vertex height and optical normal: wavelength %.3f m, group speed %.3f m/s.'%(2*math.pi/k,speed))
