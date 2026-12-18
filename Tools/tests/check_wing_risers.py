"""Keep the bars and grip saddles rigid but let one side load without
translating the stationary top of either riser into its suspension lines."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).parents[1]/'expedition'))
from assets import load
p,base=map(Path,sys.argv[1:]);m=json.loads((p/'manifest.json').read_text());mats={q['name']:q for q in m['materials']}
assert 'M_Riser' in mats,'the two toggles are still welded into one steering input'
surface,bend=mats['M_Riser']['blocks'];assert bend['outputs']==['Bend']
for pin in ('WebAnchor','WebUp','WebAcross','WebPort','WebStarboard'):
    assert bend['inputs'][pin].startswith('V:') and pin in bend['code']
assert 'Original' in bend['inputs'].values() and 'smoothstep(10.6,24.5,' in bend['code']
v,t=load(base/'SM_SailGear.bin');p=np.array(v[:,:3])*100
assert np.min(abs(p[:,1]))>25 and not np.any(np.ptp(np.sign(p[t,1]),axis=1))
s=np.clip((p[:,2]-10.6)/(24.5-10.6),0.,1.);mov=1.-s*s*(3.-2.*s)
for side in [-1,1]:
    n=np.where(p[:,1]*side>0.,mov,0.);pull=np.array([-2.1,-.8*side,-11.6]);a=p+n[:,None]*pull
    bar=np.linalg.norm(p-[27.,30.5*side,-4.],axis=1)<4.
    assert bar.sum()>150 and np.max(np.abs(a[bar]-p[bar]-pull))<.001
    assert np.array_equal(a[(p[:,1]*side<0)|(p[:,2]>24.5)],p[(p[:,1]*side<0)|(p[:,2]>24.5)])
    def face(x):
        u,v,w=np.moveaxis(x[t],1,0);return np.cross(v-u,w-u)
    old,new=map(face,[p,a]);trust=np.linalg.norm(old,axis=1)>.0001;cos=np.sum(old*new,axis=1)/(np.linalg.norm(old,axis=1)*np.linalg.norm(new,axis=1)+1.e-14)
    print(side,'bar contacts',bar.sum(),'least face agreement',round(np.min(cos[trust]),4));assert np.min(cos[trust])>.72
