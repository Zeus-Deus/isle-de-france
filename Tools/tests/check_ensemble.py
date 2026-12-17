"""Check every portable art part made it to the native build recipe, not just onto disk."""
from pathlib import Path
import sys,json,numpy as np
p=Path(sys.argv[1]);lib=json.loads((p/'compiled/manifest.json').read_text());m={k['name']:k for k in lib['meshes']};tx={k['name']:k for k in lib['textures']};mat={k['name']:k for k in lib['materials']}
for tag in ('filao','stride','massif','wrack'):
    q=p/tag/'out'; assert q.is_dir();assets=list(q.glob('SM_*.npz'));assert assets
    for s in assets:
        k=s.stem; assert k in m,k
        a=mat[m[k]['mat']]
        if tag in ('filao','wrack'):assert a['instance']
        if tag=='filao' and k.endswith('Leaf'):assert a['mask'] and a['double'] and a['kind']=='leaves'
        if tag=='massif':assert not m[k]['collision']
        with np.load(s,allow_pickle=False) as data:
            h=np.fromfile(p/'compiled'/m[k]['file'],'<u4',count=4); n=int(h[1]);t=int(h[2]); assert n==len(data['p']) and t==len(data['t']),(k,n,t)
            v=np.memmap(p/'compiled'/m[k]['file'],'<f4',mode='r',offset=16,shape=(n,18))
            assert np.allclose(v[:,:3],data['p']) and np.isfinite(v).all()
            if 'c' in data:assert np.allclose(v[:,14:18],data['c'])
            if tag=='stride':
                f=p/'compiled'/m[k+'Left']['file'];assert k+'Left' in m
                lv=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18)); assert np.allclose(lv[:,:3],v[:,:3]*np.array([1,-1,1]))
                assert np.allclose(lv[:,3:6],v[:,3:6]*np.array([1,-1,1]))
    for t in q.glob('T_*.png'):
        assert t.stem in tx,t.stem
        assert (p/'compiled'/tx[t.stem]['file']).stat().st_size==t.stat().st_size
    print(tag,len(assets),'mesh sets')
for i in range(3):assert f'SM_Palmwood{i}' in m and f'SM_Fronds{i}' in m
print('All assembled art sets, vertex pigments and mirrored body geometry accounted for')
