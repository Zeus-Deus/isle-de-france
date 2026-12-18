"""Generate and/or inspect the botanical drop using real ShoreWorkshop inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image


def inspect(folder):
    from assets import load
    book=json.loads((folder/'manifest.json').read_text())
    names={f'SM_{kind}{i}' for kind in ('Pad','Bell','Tussock') for i in range(2)}
    rows=book['meshes']
    assert len(rows)==len(names) and {r['name'] for r in rows}==names, 'Missing botanical meshes'
    mats={m['name']:m for m in book['materials']}
    assert {r['mat'] for r in rows}==set(mats)
    files={'manifest.json'}
    for tex in book['textures']:
        files.add(tex['file'])
        assert tex['mode']=='data'
        with Image.open(folder/tex['file']) as im:
            assert im.mode=='RGBA' and im.size==(2048,1024) and not im.info
            assert np.all(np.std(np.asarray(im),axis=(0,1))>4)
    assert len(book['textures'])==1
    for m in mats.values():
        assert m['instance'] and not (m['mask'] or m['nanite'] or m['world_normal'])
        b,=m['blocks']
        assert set(b['inputs'].values())=={'UV','UV1','Vertex','Alpha','T_CollineCuticle'}
        assert b['outputs'][0]=='Albedo' and {'Spec','Nrm','Rough','Cavity'}<=set(b['outputs'])
        assert 'return ' in b['code'] and ('LightThrough' in b['outputs'])==m['double']
    digests=set()
    for r in rows:
        name=r['name']; files.add(r['file'])
        assert not (r['nanite'] or r['collision'])
        m=mats[r['mat']]; leaf='Pad' not in name
        assert m['double']==leaf and m['kind']==('leaves' if leaf else 'surface')
        v,t=load(folder/r['file']); p=v[:,:3].astype(float)
        assert np.isfinite(v).all() and len(np.unique(t))==len(p) and t.max()<len(p)
        assert 4000<len(t)<=25000, (name,len(t))
        assert len(np.unique(np.sort(t,axis=1),axis=0))==len(t)
        a,b,c=p[t].transpose(1,0,2); fn=np.cross(b-a,c-a)
        area2=np.linalg.norm(fn,axis=1)
        assert np.min(area2)>1e-10,(name,area2.min())
        n=v[:,3:6]; tangent=v[:,6:9]
        for arr in (n,tangent):assert np.max(abs(np.linalg.norm(arr,axis=1)-1))<2e-5
        assert np.max(abs((n*tangent).sum(axis=1)))<1e-4
        assert np.all(abs(v[:,9])==1)
        dot=((fn/area2[:,None])*n[t].mean(axis=1)).sum(axis=1)
        assert (dot<0).mean()<.001,(name,(dot<0).sum())
        assert np.all((v[:,10:]>=0)&(v[:,10:]<=1))
        uv=v[:,10:12]; du=uv[t[:,1]]-uv[t[:,0]]; dv=uv[t[:,2]]-uv[t[:,0]]
        assert np.min(abs(du[:,0]*dv[:,1]-du[:,1]*dv[:,0]))>1e-12
        assert np.all(np.ptp(v[:,14:],axis=0)>.025)
        assert -.4<p[:,2].min()<-.02 and .25<p[:,2].max()<3.2
        assert np.linalg.norm(p[p[:,2]<0,:2],axis=1).min()<.065
        assert np.all(np.ptp(p,axis=0)>.23)
        digests.add(hashlib.sha256(p.tobytes()).hexdigest())
        print(name,len(v),len(t),'min/max',p.min(0).round(3),p.max(0).round(3),'radius',round(float(np.linalg.norm(p[:,:2],axis=1).max()),3),'normal outliers',int((dot<=0).sum()),'area m2',round(float(area2.sum()/2),3))
    assert len(digests)==6 and {x.name for x in folder.iterdir()}==files
    size=sum((folder/f).stat().st_size for f in files)
    assert size<40000000
    print('PASS botanical mesh and material contract:',size,'bytes')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('output',type=Path)
    ap.add_argument('--assets',type=Path,help='directory containing assets.py')
    ap.add_argument('--generate',action='store_true')
    opts=ap.parse_args()
    if opts.assets:sys.path.insert(1,str(opts.assets.resolve()))
    if opts.generate:
        from assets import Assets
        assert not opts.output.exists(), 'Choose a new output directory'
        lib=Assets(opts.output)
        if Path(__file__).with_name('botany.py').exists():
            import botany
            botany.build(lib)
        assert not (opts.output/'manifest.json').exists(), 'build must not commit'
        lib.commit()
    inspect(opts.output)
