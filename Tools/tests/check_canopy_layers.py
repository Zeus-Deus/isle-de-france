"""The ridges need a much wider living skin than the walkable strip.
Far crowns are clustered volumes, not a row of texture cards facing uphill.
"""
from pathlib import Path
import sys,numpy as np,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);q=json.loads((p/'manifest.json').read_text());m={s['name']:s for s in q['meshes']};a={s['name']:s for s in q['materials']}
for prefix,n in [('SM_CurlDuff',3),('SM_Skirt',4),('SM_Islet',4)]:
    family=[k for k in m if k.startswith(prefix)]
    assert len(family)>=n,('absent stratum',prefix)
    for k in family:
        v,t=load(p/m[k]['file']);dims=np.ptp(v[:,:3],axis=0);assert np.isfinite(v).all()
        if 'Islet' in k:
            assert min(dims[:2])>6. and dims[2]>4 and len(t)<12500
            assert not a[m[k]['mat']]['mask'] and m[k]['nanite'] and a[m[k]['mat']]['nanite']
        elif 'Skirt' in k:
            assert dims[2]>.69 and min(dims[:2])>.78 and 800<len(t)<=5000
        else:
            assert max(abs(v[:,2]))<.075 and .128<dims[0]<.95
        assert np.ptp(v[:,15])>.015
        assert a[m[k]['mat']]['instance']
print('Separate litter, near scrub and distant crown layers')
