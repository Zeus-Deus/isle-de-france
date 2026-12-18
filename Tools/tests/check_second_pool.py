"""One visible, independent second waterline. The chamber must not reflect the sky."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);lib=json.loads((p/'manifest.json').read_text());mats={q['name']:q for q in lib['materials']}
assert 'M_CourtPool'in mats,'missing independent water surface in the roofed works'
assert 'M_WetPlate' in mats and mats['M_WetPlate']['kind']=='waterlens'
b=mats['M_WetPlate']['blocks'][0];assert b['inputs']['Enclosure']=='V:0,0,0'
code=b['code'];assert 'streetLight' in code and 'Enclosure.x'in code and 'Enclosure.y'in code and 'Enclosure.z'in code
assert 'if(exits' in code and 'innerWindow'in code and 'lampShare'in code and 'fallingSand' in code and 'raceWash' in code
surf=mats['M_CourtPool'];assert surf['kind']=='water' and surf['world_normal'] and not surf['double']
assert surf['blocks'][0]['outputs']==['Albedo','Nrm','Rough','Spec','Alpha','Parallax','Scatter','Absorb','Phase','Bottom','Glow']
assert surf['blocks'][1]['outputs']==['Bend']
for graph in surf['blocks']:
 assert 'T_Sky' not in graph['inputs'].values() and 'T_Sounding'not in graph['inputs'].values()
 assert 'poolHeight'in graph['code'] and 'localXY'in graph['code'] and 'Clock'in graph['code']
q=next(i for i in lib['meshes'] if i['name']=='SM_CourtPool');assert q['mat']=='M_CourtPool' and not q['nanite']
v,f=load(p/q['file']);assert np.max(abs(v[:,2]))<.001 and np.min(v[:,5])>.999
assert 71.4<v[:,0].min()<72.3 and 85.65<v[:,0].max()<86.22 and v[:,1].min()< -8.7 and v[:,1].max()>8.7
assert len(f)>2300 and len(f)<37000
assert v[v[:,0]>79.5,1].min()>-3.91 and v[v[:,0]>79.5,1].max()<-.35
print('Closed pool: no surface above the street, no sea past the baffle. Inspect from below, above, stair and return.')
