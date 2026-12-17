"""Check the grove at the opening and looking up. Use the same physically
hidden-leaves frame to define open sky. No fitting the transfer to the grade.
A smaller core alone could be a missing tree; also require the filament region.
"""
from pathlib import Path
import sys,json,cv2,csv,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene


def scan(folder):
    m=json.loads((folder/'take.json').read_text());r=next(csv.DictReader((folder/'route.csv').open()))
    fixed=[m[i] for i in 'route w h rate warm global_illumination ray_tracing hw_lumen live_sky study hit_mode screen'.split()]
    fixed+=[r[i]for i in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux sky_scale'.split()]
    assert (m['w'],m['h'])==(1920,1080) and m['working_hdr'] and m['rt_lumen_active']
    rgb=scene(folder)[0];assert np.isfinite(rgb).all()
    return fixed,m['omit_crown'],rgb@np.float32([.2126,.7152,.0722])


def score(a,b):
    air=cv2.erode((b>1430).astype('uint8'),np.ones((3,3),'uint8')).astype(bool)
    assert air.sum()>140000
    core=(air&(a<b*.29)).astype('uint8')
    dist=cv2.distanceTransform(core,cv2.DIST_L2,5)
    return np.array([core.sum()/air.sum(),(dist>2.9).sum()/air.sum(),((dist>0)&(dist<1.6)).sum()/air.sum(),np.percentile(dist[core>0],95),np.abs(a[air]/b[air]-1.).clip(0,1).mean()])

z,x,y=map(scan,map(Path,sys.argv[1:]))
assert z[0]==x[0]==y[0] and z[1]==1 and x[1]==y[1]==0
region=np.s_[0:800,40:1806] if z[0][0]=='crown' else np.s_[0:282,10:1165]
a,b=[score(k[2][region],z[2][region])for k in (x,y)]
print('Masked, solid core, filaments, p95 width, mean attenuation',np.round([a,b],5))
assert b[1]<a[1]*.82 and b[3]<a[3]*.961,'large flats still close together in the sky'
assert .57*a[0]<b[0]<a[0] and b[2]>.69*a[2] and b[4]>.58*a[4],'erased sun protection or fine silhouette'
