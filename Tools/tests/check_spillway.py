"""Join the invented volcanic pressure works. Reject nominally mounted but unshaded geometry."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);lib=json.loads((p/'manifest.json').read_text());mats={q['name']:q for q in lib['materials']}
assert 'M_Spillway'in mats,'missing damp stone and slip response'
m=mats['M_Spillway'];assert m['kind']=='surface' and not (m['double']or m['mask']or m['nanite'])
b=m['blocks'][0];assert b['outputs']==['Albedo','Nrm','Rough','Spec','Cavity']
for key,value in dict(Source='Vertex',Family='Alpha',Point='Original',Flecks='T_Patch',Lava='T_Dolerite',LavaN='T_DoleriteN',SandN='T_SandN').items():assert b['inputs'][key]==value and key in b['code']
for use in ('waterMark','lateral','Family','Texture2DSample','Parameters.TangentToWorld','ceramic','Nrm=normalize','Cavity=','Rough=','Spec='):assert use in b['code'],use
parts={u['name']:u for u in lib['meshes']};selected='Invert Threshold Sluice Toggle Flume Runs Outfalls SleeveRock LightTrap Cistern Quays Returns Dresser'.split()
assert all('SM_'+u in parts for u in selected),'a joint is missing'
counts=np.zeros(5,int)
for name in selected:
 a=parts['SM_'+name];assert a['mat']=='M_Spillway' and not a['nanite'] and not a['collision']
 v,f=load(p/a['file']);tag=v[:,17];index=np.rint((tag-.1)*5.).astype(int);assert index.min()>=0 and index.max()<5 and abs(.2*index+.1-tag).max()<.001
 assert not np.ptp(index[f],axis=1).any() and np.unique(f).size==len(v)
 assert np.min(np.linalg.norm(np.cross(v[f[:,1],:3]-v[f[:,0],:3],v[f[:,2],:3]-v[f[:,0],:3]),axis=1))>1.e-11
 counts+=np.bincount(index[f[:,0]],minlength=5)
 if name=='Sluice':assert np.max(abs(np.ptp(v[:,:3],axis=0)-[.54,3.15,3.04]))<.002
 if name=='Toggle':assert .43<np.ptp(v[:,2])<.54 and np.ptp(v[:,1])<.1
print('Families, triangles',counts,counts.sum());assert min(counts)>300
print('Controlled surface and thirteen meshes, before importing. Confirm physical grip, door sweep and witness light in the game.')
