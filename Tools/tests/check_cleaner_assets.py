"""Validate the transfer mesh, scoped material graph and CPU swim envelope.

Pass a standalone or merged expedition art directory; with no arguments
build in a temporary directory. Optional trace from check_cleaner.cc.
"""
import argparse
import json
from pathlib import Path
import sys
import tempfile
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import Assets, load


def warp(v, phase, effort):
    """Independent local-space evaluation of cleaner_swim.hlsl (metres)."""
    s, tag = v[:,12:14].astype(float).T
    q = np.clip((s-.30)/.70,0,1)
    reach = np.where((abs(tag)>=1) & (abs(tag)<=2), abs(tag)-1, 0.)
    beat = 2*np.pi*phase
    wave = np.sin(beat-2.85*q)
    sweep = (.0026+.0074*effort)*q*q*wave
    scull = reach*(.0011+.0009*effort)
    return np.column_stack((.0016*effort*q**3*wave**2,
                            sweep+np.sign(tag)*scull*np.sin(beat+.71),
                            .54*scull*np.cos(beat+.71)))


def inspect(folder):
    book = json.loads((folder/'manifest.json').read_text())

    def one(section, name):
        rows = [r for r in book[section] if r['name']==name]
        assert len(rows)==1, (name,len(rows))
        return rows[0]

    shape = one('meshes','SM_Cleaner')
    assert shape['mat']=='M_Cleaner' and not shape['nanite'] and not shape['collision']
    mat = one('materials','M_Cleaner')
    assert mat['kind']=='surface' and mat['double'] and mat['instance'] and not mat['mask']
    skin,bend = mat['blocks']
    assert skin['outputs']==['Albedo','Nrm','Rough','Spec'] and bend['outputs']==['Bend']
    assert skin['inputs']==dict(Chart='UV',Rig='UV1',Tissue='Vertex',Film='Alpha')
    assert bend['inputs']==dict(Rig='UV1',Stroke='S:0',Effort='S:0')
    for node in mat['blocks']:
        assert all(k in node['code'] for k in node['inputs']) and 'return ' in node['code']
    assert 'GetLocalToWorld3x3(Parameters)' in bend['code']
    v,t = load(folder/shape['file'])
    assert len(t)<=8500 and np.isfinite(v).all() and len(np.unique(t))==len(v)
    p,n,u = (v[:,i:i+3].astype(float) for i in (0,3,6))
    length = lambda a: np.linalg.norm(a,axis=-1)
    assert np.allclose(length(n),1) and np.allclose(length(u),1)
    assert abs((n*u).sum(1)).max()<1.e-4 and (abs(v[:,9])==1).all()
    assert np.all((v[:,10:12]>0) & (v[:,10:12]<1)) and np.all((v[:,14:]>=0) & (v[:,14:]<=1))
    uv = v[t,10:12].astype(float)
    assert abs(np.linalg.det(uv[:,1:]-uv[:,:1])).min()>1.e-10, 'collapsed chart'
    a,b,c = p[t].transpose(1,0,2)
    cross = np.cross(b-a,c-a)
    assert length(cross).min()>1.e-12 and ((cross*n[t].mean(axis=1)).sum(1)>0).all()
    # One closed body, two corneal domes and seven double-sided fin sheets.
    # Require consistent winding everywhere, one simple rim per open disk.
    edges = np.concatenate([t[:,[i,(i+1)%3]] for i in range(3)])
    assert len(np.unique(edges,axis=0))==len(edges)
    undirected,count = np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    assert count.max()==2
    graph = coo_matrix((np.ones(len(edges)),edges.T),shape=(len(v),)*2)
    total,part = connected_components(graph,directed=False)
    assert total==10
    body = int(part[p[:,0].argmax()])
    for k in range(total):
        lines = part[undirected[:,0]]==k
        rim = undirected[lines & (count==1)]
        faces = part[t[:,0]]==k
        chi = (part==k).sum()-lines.sum()+faces.sum()
        if k==body:
            assert chi==2 and not len(rim) and (a[faces]*cross[faces]).sum()>0
        else:
            assert chi==1 and len(rim) and (np.unique(rim,return_counts=True)[1]==2).all()
    x,y,z = p.T
    assert abs(x.max()-.041)<1.e-7 and abs(x.min()+.041)<.00015 and np.ptp(z)>.012
    s,tag = v[:,12:14].T
    assert np.allclose(s,.5-x/.082,atol=1.e-6)
    assert (tag[part==body]==0).all() and (abs(tag)<=5).all()
    for side in (-1,1):
        eye = (tag==4) & (y*side>0)
        assert .0028<np.ptp(x[eye])<.005 and v[eye,17].min()<.15
        assert np.count_nonzero(tag*side==2)>=20
        fan = side*tag==2
        assert z[fan].max()>0. and z[fan].min()>-.0052, 'pectoral obscures pelvic'
        assert abs(y[fan]).max()<.008, 'pectoral spread'
    # The dark caudal continuation should not flash blue at the wrist.
    root = (tag==5)&(s<.825)
    assert root.sum()>30 and v[root,16].max()<.11
    assert np.allclose(warp(v,0.,1.),warp(v,1.,1.))
    # Analytic displacement envelope plus sampled triangle orientation.
    q = np.clip((s-.30)/.70,0,1)
    reach = np.where((abs(tag)>=1)&(abs(tag)<=2),abs(tag)-1,0.)
    bound = length(np.stack((.0016*q**3,.010*q*q+.002*reach,.00108*reach),axis=1))
    assert bound.max()<.0102 and length(p).max()<.043
    for phase in np.arange(32)/32:
        for effort in (0.,.5,1.):
            moved = p+warp(v,phase,effort)
            assert length(moved).max()<.05 and length(moved-p).max()<.0102
            A,B,C = moved[t].transpose(1,0,2)
            assert ((np.cross(B-A,C-A)*cross).sum(1)>0).all(), 'folded fin'
    print(f'Cleaner: {len(v)} vertices, {len(t)} triangles, {total} islands; mm bounds',
          (1000*p.min(0)).round(2),(1000*p.max(0)).round(2))
    return v,t


def swept_clearance(v, rows):
    """For every close pair find a separating plane for each client island.

    Use the actual grazer, including cupped fins and lid, and outer bounds
    on BOTH shaders for any phase. This deliberately does not tie the old
    shoal shader's Time or object-position phase to the simulation clock.
    """
    from scipy.spatial.transform import Rotation
    import shoal

    assert rows.shape[1]==23 and np.isfinite(rows).all()
    assert (rows[:,13]==1.).all()
    gap = rows[:,7:10]-rows[:,15:18]
    near = np.linalg.norm(gap,axis=1)<.17
    poses = rows[near]
    def basis(angles):
        return Rotation.from_euler('ZYX',angles*[1,-1,-1],degrees=True).as_matrix()
    to_client = basis(poses[:,18:21])
    turns = np.einsum('bji,bjk->bik',basis(poses[:,10:13]),to_client)
    offset = np.einsum('bi,bij->bj',gap[near],to_client)
    planes = np.array([[0,1,k] for k in (0,.05,.10,.2,.6,1.,1.5,2.,2.5,3.)]+[[1,1,0],[1,.5,0]],float)
    planes /= np.linalg.norm(planes,axis=1)[:,None]
    fish = shoal.Fish(1)
    fish.body()
    for side in (-1,1):
        fish.eye(side)
        fish.fin('scull',side)
        fish.fin('pelvic',side)
    for k in ('tail','ridge','anal'):
        fish.fin(k)
    assert '1.6 * q*q' in shoal.BEND and '0.24 * Fins.y' in shoal.BEND
    top = []
    for p,_,_,rig,_ in fish.parts:
        sweep = .016*rig[:,0]**2+.0024*abs(rig[:,1])
        top.append((p@planes.T+sweep[:,None]*abs(planes[:,1])).max(0))
        assert (np.linalg.norm(p,axis=1)+sweep).max()*poses[:,21].max()<.12
    top = np.asarray(top)
    s,tag = v[:,12:14].astype(float).T
    q = np.clip((s-.30)/.70,0,1)
    reach = np.where((abs(tag)>=1)&(abs(tag)<=2),abs(tag)-1,0.)
    envelope = np.stack((.0016*q**3,.010*q*q+.002*reach,.00108*reach),axis=1)
    p = v[:,:3].astype(float)
    assert np.linalg.norm(abs(p)+envelope,axis=1).max()<.05
    low = np.empty((len(poses),len(planes)))
    for i,turn in enumerate(turns):
        axis = turn@planes.T
        low[i] = (p@axis-envelope@abs(axis)).min(0)+offset[i]@planes.T
    slack = (low[:,None,:]-top*poses[:,21,None,None]).max(2)
    worst,island = np.unravel_index(slack.argmin(),slack.shape)
    print('Swept plane clearance by island (mm)',(1000*slack.min(0)).round(3))
    assert slack.min()>.0001, ('unresolved separation',poses[worst,:7],island,slack.min())

    return poses,offset,turns,fish


def contact(v, file):
    rows = np.loadtxt(file)
    assert set(rows[:,0])=={15,24,30,60,120} and set(rows[:,1])==set(range(5))
    assert set(rows[:,3])=={36,37} and set(rows[:,4])=={1,2,3}
    poses,offset,turns,fish = swept_clearance(v,rows)
    # Cast along -Y through the lip to the actual cheek triangles. This
    # portion of the client must have zero flex, including corner vertices.
    working = (poses[:,4]==2)&(poses[:,5]>=1.14)
    tip = (offset+.041*turns[:,0,:])[working]/poses[working,21,None]
    p,t,_,rig,_ = fish.parts[0]
    tri = p[t]
    keep = (tri[:,:,1].min(1)>0)&(rig[t,0].max(1)==0)
    tri = tri[keep]
    tip_xz = tip[:,[0,2]]
    hits = np.full(len(tip),np.inf)
    for a,b,c in tri:
        u,w = b-a,c-a
        det = u[0]*w[2]-u[2]*w[0]
        if abs(det)<1.e-12: continue
        delta = tip_xz-a[[0,2]]
        r = (delta[:,0]*w[2]-delta[:,1]*w[0])/det
        j = (delta[:,1]*u[0]-delta[:,0]*u[2])/det
        take = (r>=0)&(j>=0)&(r+j<=1.)
        hits[take] = np.minimum(hits[take],tip[take,1]-a[1]-r[take]*u[1]-j[take]*w[1])
    mm = hits*poses[working,21]*1000
    assert np.isfinite(mm).all() and mm.min()>.2 and mm.max()<7.5
    assert (mm<2.).mean()>.20 and np.ptp(tip[:,0])>.015
    print(f'{len(poses)} close poses; {len(mm)} lip rays; lateral film {mm.min():.3f}–{mm.max():.3f} mm,',
          f'{(mm<2.).mean():.1%} below 2 mm')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('art',type=Path,nargs='?')
    parser.add_argument('--trace',type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        folder = args.art or Path(work)
        if not args.art:
            import cleaner
            lib = Assets(folder)
            cleaner.build(lib)
            assert not lib.textures and not (folder/'manifest.json').exists()
            lib.commit()
        v,_ = inspect(folder)
        if args.trace:
            contact(v,args.trace)


if __name__=='__main__':
    main()
