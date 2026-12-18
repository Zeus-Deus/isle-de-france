"""Check actual climbing skin, cuff and moving clip against their local contact frame."""
from pathlib import Path
import sys,json,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);lib=json.loads((p/'manifest.json').read_text());q={v['name']:v for v in lib['meshes']}
for key in ('SM_EdgeGrip','SM_LoadArm','SM_ReachSleeve','SM_Runner','SM_Jackline'):
    assert key in q,(key,'missing')
    v,f=load(p/q[key]['file']);assert np.isfinite(v).all() and f.max()<len(v)
    if key=='SM_EdgeGrip':
        skin=v[v[:,12]==5,:3];nails=v[v[:,12]==6]
        assert len(nails)>850 and len(skin)>16000 and .15<np.ptp(skin[:,2])<.254
        a=f[v[f[:,0],12]==6];ix=np.unique(a);b=np.searchsorted(ix,a)
        n,labels=connected_components(coo_matrix((np.ones(b.size),(b.ravel(),np.roll(b,1,1).ravel())),shape=(len(ix),len(ix))),directed=False)
        assert n==5,(n,labels.shape)
        # Fingers curl onto the shelf. Palm faces the cliff (+X), thumb to -Y.
        for i in range(5):
            c=v[ix[labels==i]];print('Nail centre, normal',np.round(np.mean(c[:,:6],0),3))
            assert np.mean(c[:,3])<-.3 or np.mean(c[:,5])>.46 or np.mean(c[:,4])<-.44
        assert np.min(skin[:,1])<-.052 and np.ptp(skin[:,1])<.15
        assert -.032<np.min(skin[:,0])<-.011
        # Four individual finger pads above the surface X >= .018, Z = .097.
        for y in [-.033,-.011,.010,.030]:
            v0=skin[(skin[:,0]>.018)&(abs(skin[:,1]-y)<.009)]
            assert len(v0)>60 and .094<v0[:,2].min()<.105,(y,v0.min(0))
    if key=='SM_LoadArm':assert -.286<v[:,2].min()<-.245 and v[:,2].max()>.011
    if key=='SM_ReachSleeve':assert v[:,2].min()<-.32 and v[:,2].max()>.025
    if key=='SM_Runner':assert np.ptp(v[:,0])>.088 and np.ptp(v[:,1])>.045
    if key=='SM_Jackline':assert abs(np.ptp(v[:,2])-1.)<.012
print('Grip support, connected nails, local wrist and shoulder frames, runner and lanyard')
