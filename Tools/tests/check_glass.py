"""Underwater definition at a walking and a wading angle. Keep a warm skin on
the foam and sunlight that exceeds the display range; reject a full-frame grade,
opaque blue sheet, clipping out the glints or a change in the view to hide them.
"""
import sys,cv2,csv,json,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
l0,l1,w0,w1=map(Path,sys.argv[1:]);rgb=np.float32([.213,.715,.072])
def stats(p,q,route):
    row=[next(csv.DictReader((d/'route.csv').open())) for d in (p,q)]
    for key in ('world','sun','eyex','eyey','eyez','yaw','pitch','roll'):
        assert row[0][key]==row[1][key],(key,row[0][key],row[1][key])
    result=[]
    for d in (p,q):
        m=json.loads((d/'take.json').read_text());assert m['w']==1920 and m['h']==1080 and m['route']==route and m['working_hdr'] and m['gi_active'] and m['spectral'] and m['refract']
        a=cv2.imread(str(d/'view_00000.png'))[:,:,::-1].astype('f');hdr=scene(d,0)[0];assert np.isfinite(hdr).all()
        roi,trail=(np.s_[650:793,658:1210],np.s_[582:915,1435:1755]) if route=='line' else (np.s_[440:832,950:1760],np.s_[40:640,0:550])
        y=a[roi]@rgb;b,g,r=a[roi][:,:,::-1].transpose(2,0,1)
        mid=cv2.GaussianBlur(y,(0,0),1.2)-cv2.GaussianBlur(y,(0,0),9.2)
        detail=y-cv2.GaussianBlur(y,(0,0),2.6)
        l=hdr[trail]@rgb
        result.append([np.median(y),np.median(g-r),mid.std(),detail.std(),np.mean(a[trail].min(2)>245.),np.percentile(l,99.9),np.mean(l>38000)])
        if d==p:ref=a
        elif route=='line':assert np.percentile(abs(a[:320]-ref[:320]),90)<6,'whole sky changed'
    print(route,'underwater Y, G-R, mid/fine detail, specular face >245, p99.9 linear Y and >38k',np.round(result,5))
    return np.array(result)
a,b=stats(l0,l1,'line');c,d=stats(w0,w1,'water')
assert 122<b[0]<187 and b[1]>a[1]+6. and b[1]<56 and b[2]>1.13*a[2] and b[3]>a[3]*1.02,'milky or featureless across the shelf'
assert 120<d[0]<189 and 2<d[1]<41 and d[2]>1.26*c[2] and d[3]>1.14*c[3],'no relief to focus light on in the wading lane'
for old,new in ((a,b),(c,d)):
    assert new[4]<old[4]*.84 and new[5]>150000. and .0037<new[6]<.38,'broad white glare or lost HDR glitter'
