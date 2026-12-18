"""The watch face and moving hands need light in the closed lock, not the other survey tools."""
from pathlib import Path
import sys,json,numpy as np,hashlib
src=Path(__file__).resolve().parents[1]/'expedition';sys.path.insert(0,str(src))
from assets import load
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_bytes())
sel={a['name']:a for a in m['meshes'] if a['name'].startswith('SM_Depth')}
assert set(sel)=={'SM_DepthBody','SM_DepthAir','SM_DepthNeedle'}
assert all(f['mat']=='M_DepthEnamel'for f in sel.values()), 'dial disappears into the common metal in the lock'
assert not any(f['mat']=='M_DepthEnamel'for f in m['meshes']if f['name'] not in sel)
mat,=[v for v in m['materials'] if v['name']=='M_DepthEnamel'];assert len(mat['blocks'])==2
metal,ink=mat['blocks'];assert metal['code']==(src/'shaders/metal.hlsl').read_text() and metal['outputs']==['Albedo','Nrm','Rough','Spec','Metal']
assert ink['outputs']==['Glow'] and ink['inputs']=={'Finish':'UV1','Tone':'Vertex'}
assert ink['code']==(src/'shaders/enamel.hlsl').read_text(encoding='ascii') and 'View.'not in ink['code']
for k,mesh in sel.items():
    v,t=load(p/mesh['file']);u=v[:,13];lit=u<0
    assert lit.sum()>14 and .5>=-u.min()>.025 and u.max()<=1.
    assert np.all(lit[t].min(axis=1)==lit[t].max(axis=1)),'light leaks down a shared edge'
    if k=='SM_DepthBody':
        x,y,z=v[lit,:3].T*1000
        assert np.max(np.hypot(x+1,z+54))<25.1 and y.min()>48.8 and y.max()<49.8
        assert lit.sum()>2500 and np.all(v[lit,12]<.10)
    else:assert v[lit,1].min()>.00029 and v[lit,1].max()<.00067
    print(k,'inked vertices',int(lit.sum()),'of',len(v))
if len(sys.argv)>2:
    report=json.loads(Path(sys.argv[2]).read_bytes());assert report['M_DepthEnamel']['shader_digests']==[hashlib.md5(b['code'].encode('ascii')).hexdigest()for b in mat['blocks']]
    assert all(report[k]['material']=='M_DepthEnamel'for k in sel)
print('No camera-relative light or new backlight on the metalwork; inspect the actual indications.')
