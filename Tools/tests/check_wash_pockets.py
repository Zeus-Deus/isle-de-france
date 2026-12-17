"""Appearance of foam on the moving, air-isolated wash. Test the original
body camera. Require some denser pockets among the small broken bubbles,
not a continuous white rim. No motion implied by a single still.
"""
from pathlib import Path
import sys,json,csv,cv2,numpy as np

def measure(a,b):
    m,n=[json.loads((x/'take.json').read_text()) for x in (a,b)]
    for key in ('route','frames','rate','warm','w','h','study','screen','bore','crossflow','live_sky','working_hdr'):
        assert m.get(key)==n.get(key),key
    assert m['beach_foam']==1 and n['beach_foam']==0 and (m['route'],m['frames'],m['w'],m['h'])==('wash',171,1344,756)
    pose=[]
    for d in (a,b):
        rows=list(csv.DictReader((d/'route.csv').open()));assert len(rows)==171
        pose.append([[r[k]for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux sky_scale'.split()]for r in rows])
    assert pose[0]==pose[1]
    result=[]
    for i in range(0,m['frames'],3):
        # Away from the direct solar path. A bright speck is only foam if
        # it disappears in the water-only image at the same instant.
        u,v=[cv2.imread(str(path/f'view_{i:05d}.png'))[152:648,746:1258].astype('f') for path in (a,b)]
        light=(u-v)@np.float32([.072,.715,.213]);air=(light>19.)&(u.min(axis=2)>154)&(np.ptp(u,axis=2)<35)
        film=air.astype('f'); mass=cv2.boxFilter(film,-1,(13,13));patch=cv2.boxFilter(film,-1,(41,17))
        inner=air & (mass>.194);foam=np.count_nonzero(air);key=air & (light>31.)
        xs=film.reshape(len(film),16,32).mean(2);tops=xs.sum(0)
        result.append([air.mean(),float(inner.sum()/max(1,foam)),np.mean(patch>.125),np.std(tops)/(np.mean(tops)+.02),key.mean(),np.quantile(mass,.997),np.mean(u.max(2)>250)])
    z=np.percentile(result,[10,50,90],axis=0); print(a.name,'coverage, pockets, 41x17 clumps, width CV, dense only, high patches, clip\n',z.round(5))
    return z,pose[0]

p,q,r,s=map(Path,sys.argv[1:]);a,u=measure(p,q);b,v=measure(r,s);assert u==v
assert b[1,1]>1.13*a[1,1] and b[1,2]>1.19*a[1,2] and b[1,4]>1.08*a[1,4],'still a broken seam, not groups of bubbles'
assert b[1,0]<min(.094,1.9*a[1,0]) and b[2,0]<.16 and b[2,6]<.01,'opaque white blanket'
assert b[1,3]>.91*a[1,3] and b[2,2]>2*b[0,2],'filled all gaps or lost the advancing and draining phases'
