"""One split, wind-struck stem and its old survey sling, seated outside the path."""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from grove import Field
from assets import load
p,bed=map(Path,sys.argv[1:]);m=json.loads((p/'placement.json').read_text());g=[r for r in m['stands']if r['folder']=='Windbreak']
assert [r['mesh'] for r in g]==['SM_SplitFig','SM_SplitFigRemnant'],'missing landmark at the split bend'
assert g[0]['poses']==g[1]['poses'] and len(g[0]['poses'])==1
q=np.asarray(g[0]['poses'][0]);assert np.array_equal(q[3:],[0,0,0,1,1,1])
for r in g:assert r['shadow'] and r['trace'] and r['cull']>=7900 and not r['collision']
field=Field(bed);line=np.array(json.loads((bed/'trail.json').read_text())['line']);chain=np.r_[0,np.cumsum(np.linalg.norm(np.diff(line[:,:2],axis=0),axis=1))]
pose=q[:3]/100;arc=chain[np.argmin(np.linalg.norm(line[:,:2]-pose[:2],axis=1))];assert abs(arc-326)<1.
for row in g:
    mesh,t=load(p/'assets'/(row['mesh']+'.bin'));v=pose+mesh[:,:3]
    h=field.surface(v[:,:2])[0];height=v[:,2]-h
    assert np.isfinite(height).all() and height.max()<4. and len(t)>7500
    if row==g[0]:assert height.min()<-.06 and height.max()>2.9
    else:assert height.min()>.15
    # Lower bound to whole triangles, not just vertices. The closest
    # point on each nearby segment defines a separating half-space.
    a,b=line[:-1,:2],line[1:,:2];f=b-a;u=np.clip(((pose[:2]-a)*f).sum(1)/np.maximum((f*f).sum(1),1.e-10),0.,1.);axis=a+u[:,None]*f-pose[:2];distance=np.linalg.norm(axis,axis=1)
    reach=np.linalg.norm(v[:,:2]-pose[:2],axis=1).max();ix=distance<reach+2.
    ix[distance.argmin()]=True # Test the nearest segment even for the small sling.
    test=axis[ix]/distance[ix,None]
    assert ix.any();span=distance[ix]-(v[:,:2]-pose[:2]).dot(test.T).max(0)
    print(row['mesh'],'at',round(float(arc),2),'m, height and reach',np.round([height.min(),height.max(),span.min()],3))
    assert span.min()>1.5
    # The upper broken leader bends back over the inspector. Preserve the
    # two-dimensional walk barrier even though twig collision is off.
    roots=np.asarray(m['clearing']);assert 1<=len(roots)<=8,'can walk through split fig'
    obstacle=v[(height>.38)&(height<1.86),:2]
    gap=(np.linalg.norm(obstacle[:,None,:]-roots[None,:,:2],axis=2)-roots[None,:,2]).min(1)
    assert gap.max()<.135 and roots[:,2].max()<.55
    assert (np.linalg.norm(line[:,None,:2]-roots[None,:,:2],axis=2)-roots[None,:,2]).min()>1.28
