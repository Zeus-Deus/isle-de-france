"""Controlled optically thin shoreline. Test a brightening of short-lived
facets, not diffuse gain. Background and dry bank selected before updating
materials. Use linear scene Y, not highlight rolloff or the SDR transfer.
"""
from pathlib import Path
import sys,cv2,csv,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
cv2.setNumThreads(1)

def sample(t):
 m=json.loads((t/'take.json').read_text());assert (m['w'],m['h'],m['frames'],m['route'])==(1344,756,171,'wash') and m['working_hdr'] and m['beach_foam']==0
 rows=list(csv.DictReader((t/'route.csv').open()));assert len(rows)==171
 pose=[[r[k] for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux sky_scale'.split()]for r in rows]
 results=[]
 for i in range(0,m['frames'],6):
  rgb,info=scene(t,i);assert np.isfinite(rgb).all();y=rgb@np.float32([.212639,.715169,.072192]);c=y[294:556,420:864];diffuse=cv2.GaussianBlur(c,(0,0),2.1)
  sdr=cv2.imread(str(t/f'view_{i:05d}.png'))[294:556,420:864];u=(c>diffuse*1.72)&(c>8100.);upper=np.percentile(y[:165,390:913],99.9)
  results.append([*np.percentile(c,[50,97,99.9]),u.mean(),np.mean(sdr.min(2)>245.),np.median(y[625:746,28:356]),upper])
 out=np.percentile(results,[10,50,90],axis=0); print(t.name,'scene Y, q97, q99.9, microfacet flashes, clip, bank and water glints',out.round(5))
 return out,pose

(a,u),(b,v)=map(sample,map(Path,sys.argv[1:]));assert u==v
assert b[1,2]>1.24*a[1,2] and b[1,3]>max(.00051,1.43*a[1,3]),'no distinct highlights on broken film'
assert .82<b[1,0]/a[1,0]<1.19 and b[2,4]<.018 and b[1,3]<.043,'washed out or uniformly brightened'
assert .968<b[1,5]/a[1,5]<1.032 and b[1,6]>.74*a[1,6],'changed the shore or lost lagoon glints'
assert b[2,3]>1.55*b[0,3] and b[2,2]>1.25*b[0,2],'same brightness even after drainage'
