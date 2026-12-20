"""Check actual indexed exports and material bindings; does not launch the game."""
from pathlib import Path
import sys
import json
import numpy as np
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load


def geometry(art,name):
    v,t=load(art/(name+'.bin'))
    assert np.isfinite(v).all() and 0<len(t)<30000 and t.max()<len(v)
    assert len(np.unique(t))==len(v)
    assert np.allclose(np.linalg.norm(v[:,3:6],axis=1),1.,atol=1.e-5)
    assert np.allclose(np.linalg.norm(v[:,6:9],axis=1),1.,atol=1.e-5)
    assert np.max(abs(np.sum(v[:,3:6]*v[:,6:9],axis=1)))<.001
    assert set(v[:,9])<={-1.,1.}
    assert v[:,14:].min()>=0 and v[:,14:].max()<=1
    p=v[:,:3].astype(float)*1000
    a,b,c=p[t].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    assert np.linalg.norm(n,axis=1).min()>1.e-6
    side=(n*v[t,3:6].sum(1)).sum(1)
    print(name,len(v),len(t),'reversed normals',np.sum(side<=0),flush=True)
    assert (side>0.).all()
    # Closed outward components; seams have duplicate chart vertices.
    _,j=np.unique(p,axis=0,return_inverse=True)
    f=j.reshape(-1)[t]
    edges=np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]])).astype(np.int64)
    assert np.array_equal(np.sort(edges[:,0]*len(v)+edges[:,1]),np.sort(edges[:,1]*len(v)+edges[:,0]))
    # Outward winding for every closed component, not just the global sum.
    from scipy.sparse.csgraph import connected_components
    from scipy.sparse import coo_matrix
    graph=coo_matrix((np.ones(t.size),(t.ravel(),np.roll(t,1,1).ravel())),shape=(len(p),len(p)))
    _,parts=connected_components(graph,directed=False)
    assert np.bincount(parts[t[:,0]],weights=np.sum(a*n,axis=1)).min()>0.
    assert np.all(np.ptp(v[t,13],axis=1)==0.)
    ua,ub,uc=v[t,10:12].transpose(1,0,2)
    e,f=ub-ua,uc-ua
    assert np.min(np.abs(e[:,0]*f[:,1]-e[:,1]*f[:,0]))>1.e-9, 'collapsed pigment UV triangle'
    return v,p,parts


def main(art):
    index=art/'manifest.json'
    data=json.loads(index.read_text()) if index.exists() else {}
    assets={m['name']:m for m in data.get('meshes',[])}
    assert 'SM_SandRunner' in assets, 'No articulated eight-footed animal in the exported strand inventory'
    item=assets['SM_SandRunner']
    assert item['mat']=='M_SandRunner' and not item['nanite'] and not item['collision']
    v,p,parts=geometry(art,'SM_SandRunner')
    assert set(v[:,13])==set(range(1,18))
    assert np.all((v[:,12]>=0)&(v[:,12]<=1))
    assert 95<np.ptp(p[:,0])<135 and 41<p[:,2].max()<63
    for k in range(2,10):
        mask=v[:,13]==k
        assert set(v[mask,12])=={0,1} and abs(p[mask,2].min())<1.e-5
        assert p[mask,2].max()>30.
    for k in (10,11):assert p[v[:,13]==k,2].max()>46.
    for k in (12,13):assert set(v[v[:,13]==k,12])=={0,1}
    assert np.ptp(p[v[:,13]==14,2])>np.ptp(p[v[:,13]==16,2])
    assert 'SM_SandRefuge' in assets,'No physical shade, support or traces at the landing'
    refuge=assets['SM_SandRefuge']
    assert refuge['mat']=='M_SandRunner' and not refuge['collision'] and not refuge['nanite']
    rv,rp,_=geometry(art,'SM_SandRefuge')
    assert (rv[:,13]==0).all()
    assert rp[:,2].max()>70 and rp[:,2].max()<146
    inside=(abs(rp[:,1])<54)&(abs(rp[:,0])<88)
    assert inside.sum()>90 and np.min(rp[inside,2])>48
    assert (rp[:,0]>195).sum()>240
    # A salt-stripped fold has a distinct fibrous response, not the same
    # isotropic shell grain as the animal and the displaced sand.
    assert (rv[:,12]==1).any() and (rv[:,12]==0).any()
    assert 'T_StrandFibre' in {m['name'] for m in data['textures']},'unweathered uniform bark'
    # Relief in silhouette, not painted hinges: check actual disconnected
    # tubercles across the branchial field and the carpus on both hands.
    dorsal=(v[:,13]==1)&(p[:,2]>27.)
    print('dorsal sculpt elements',len(np.unique(parts[dorsal])))
    assert len(np.unique(parts[dorsal]))>=26,'bare smooth carapace with no dorsal granules'
    for tag in (15,17):
        assert len(np.unique(parts[v[:,13]==tag]))>=3,'moving finger has no articulated hinge or tooth'
    mat,=[m for m in data['materials'] if m['name']=='M_SandRunner']
    skin,bend=mat['blocks']
    assert mat['instance'] and not mat['nanite'] and not mat['double']
    assert skin['outputs']==['Albedo','Nrm','Rough','Spec','Cavity'] and bend['outputs']==['Bend']
    for node in (skin,bend):
        for name,value in node['inputs'].items():
            assert name in node['code'] and value!='Time'
        assert len([v for v in node['inputs'].values() if v.startswith('V:')])==8
        assert node['inputs']['Rig']=='UV1'
    assert all(skin['inputs'][k]==param for k,param in bend['inputs'].items())
    for key in ('Fibre','Grit'):
        image=skin['inputs'][key]
        record,=[m for m in data['textures'] if m['name']==image]
        assert record['mode']=='data'
        with Image.open(art/record['file']) as im:
            assert im.mode=='RGB' and np.asarray(im).std()>12
    print('geometry, UV rig and lit bindings OK')


if __name__=='__main__':main(Path(sys.argv[1]))
