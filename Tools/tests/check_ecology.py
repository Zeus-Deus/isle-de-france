"""Check real coast-relative tree and flotsam placements, the window and walking lane."""
from pathlib import Path
import sys,json,numpy as np
import collections
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import coast,sand
from tideline import Ground
p=Path(sys.argv[1]);plan=json.loads((p/'placement.json').read_text());m=collections.defaultdict(list)
bed=Ground(p)
for stand in plan['stands']:m[stand['mesh']]+=stand['poses']
for model in ['A','B','C','D','Far']:
    trunk=m['SM_Filao'+model+'Bark']; frond=m['SM_Filao'+model+'Leaf'];assert trunk and trunk==frond,model
    for a in trunk:
        x,y,z=np.array(a[:3])*.01;assert 3.8<y-coast(x)<150
        assert np.linalg.norm([x,y-3])>5.0
        assert np.linalg.norm([x+5,y-10.4])>1.3
        assert np.linalg.norm([x+4.9,y-6.6])>1.55
        assert -.35<z-sand(x,y)<.02
for i in range(3):assert m['SM_Palmwood'+str(i)] and m['SM_Palmwood'+str(i)]==m['SM_Fronds'+str(i)]
assert set(plan['solids'])>={'SM_BrabantNorth','SM_BrabantSouth','SM_BlackRiverRanges','SM_BrabantCanopy'}
for kind in ['Sargassum','Grass','Finger','Colony','Shell','Needles','Wood','Cone','Twig']:
    q=np.array([i for k,v in m.items() if k.startswith('SM_Wrack'+kind) for i in v]);assert len(q)>=10,kind
    x,y,z=q[:,:3].T*.01; a=y-coast(x)
    # Wind deposition changes the real surface near exposed root fans by
    # several centimetres. Test against the exported bed to millimetres.
    assert np.min(np.abs(x))<6 and np.max(np.abs(x))>32 and np.abs(z-bed.height(x,y)).max()<.007,kind
    assert np.abs(z-sand(x,y))[a<5.86].max(initial=0)<.03,kind
    if kind=='Needles': assert len(q)>450 and np.median(a)>6
    if kind in ('Grass','Sargassum'): assert np.median(a)<3.2
    print(kind,len(q),'median m from wash',round(np.median(a),2))
print('Matched crowns, walk corridor, crest, forest litter and broken strand line OK')
