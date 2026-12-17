"""Ankle-height, rooted strand vegetation must advance onto the lee of the berm
in irregular fingers. Verify exported stems, shaped leaves, sand contact and silhouettes
instead of accepting a decal or color change. Coordinates are metres on the real slope.
"""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from tideline import Ground
from terrain import coast
p=Path(sys.argv[1]);m=json.loads((p/'manifest.json').read_text());plan=json.loads((p/'placement.json').read_text())
items=[k for k in plan['stands'] if k['mesh'].startswith('SM_Batatran')]
assert len(items)>=5,'missing distinct creeping stems and leaf clusters'
material=next(q for q in m['materials'] if q['name']=='M_Batatran');assert material['instance'] and material['kind']=='leaves' and material['double'] and not material['mask']
assert 'T_Venation' in material['blocks'][0]['inputs'].values() and material['blocks'][1]['inputs']['Windage']=='Alpha'
g=Ground(p);allp=[];colors=[];tris=0;counts=[];meshes={v['name']:v for v in m['meshes']}
for patch in items:
    assert patch['mesh'] in meshes and meshes[patch['mesh']]['mat']=='M_Batatran' and not patch['collision'] and patch['shadow']
    assert len(patch['poses'])==1 and patch['poses'][0][3:]==[0,0,0,1,1,1]
    path=p/(patch['mesh']+'.bin');_,n,t,_=np.fromfile(path,'<u4',4);tris+=t
    a=np.memmap(path,mode='r',dtype='<f4',offset=16,shape=(n,18));assert np.isfinite(a).all() and np.allclose(np.linalg.norm(a[:,3:6],axis=1),1.,atol=.0002)
    ind=np.memmap(path,mode='r',dtype='<u4',offset=16+n*72,shape=(t,3));assert ind.max()<n
    pts=a[:,:3]+np.array(patch['poses'][0][:3])*.01;aa,bb,cc=pts[ind].transpose(1,0,2);cross=np.cross(bb-aa,cc-aa)
    assert np.linalg.norm(cross,axis=1).min()>1e-10 and np.max(np.linalg.norm(bb-aa,axis=1))<.122
    assert np.ptp(a[:,10:12],0).min()>.74 and (a[:,17]==0.).sum()>30 and np.mean(a[:,17]>.2)>.135
    allp.append(pts);colors.append(a[:,14:]);counts.append(n)
x,y,z=np.vstack(allp).T;c=np.vstack(colors);h=z-g.height(x,y);b=y-coast(x)
print('Batatran patches/vertices/triangles',len(items),len(x),tris,'height mm',np.round(np.percentile(h,[1,5,50,95,99])*1000,1),'low, shade, margins',np.round([b.min(),b.max(),(c[:,1]>c[:,0]).mean()],2))
assert 85000<tris<1100000 and len(set(counts))>4,'simplistic groundcover or excessive duplication'
assert np.mean(h<.006)>.041 and np.percentile(h,1)>-.017 and .085<np.percentile(h,90)<.275 and h.max()<.39
assert np.mean(c[:,1]>c[:,0])>.56 and np.std(c[:,1])>.024
assert b.min()>4.2 and b.min()<7.68 and np.max(abs(x))>23 and np.any((x>-8.1)&(x<-5.1)&(y>8.3)&(y<11.2))
assert not np.any((abs(x)<.41)&(b<8.5)), 'blocked central walk'
assert (np.histogram2d(x,b,bins=[np.arange(-40,41),np.arange(5,15)])[0]>0).mean()<.64, 'blanket coverage'
