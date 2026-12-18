"""The offshore colour field is backed by a continuous survey, not a backdrop.
Check the centre of the pass, independent crest morphology and optical registration.
"""
from pathlib import Path
import sys,json,numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1]);lib=json.loads((p/'manifest.json').read_text());m={v['name']:v for v in lib['materials']}
assert 'M_WestPass' in m,'No outer survey'
q=m['M_WestPass'];assert q['kind']=='water' and len(q['blocks'])==2
s=q['blocks'][0];v=q['blocks'][1];assert s['inputs']['Sounding']=='T_Sounding' and s['inputs']['Flush']=='S:0'
assert 'SoundingSampler' in s['code'] and 'Flush' in s['code'] and s['outputs'][-1]=='Glow'
assert v['inputs']['Sounding']=='T_Sounding' and v['outputs']==['Bend']
f=next(i for i in lib['textures'] if i['name']=='T_Sounding');assert f['mode']=='cascade'
a=np.array(Image.open(p/f['file']));assert a.shape==(2048,4096,4)
# X East across the spur, Y inland; one square metre per survey sample. The
# pass is a made-up feature, never a depth chart or location for navigation.
def point(x,y):return a[np.int32(np.asarray(y)+1792),np.int32(np.asarray(x)+2048)].astype(float)/255.
x=np.arange(-990,990);y=np.arange(-1460,-30);region=point(x[None,:],y[:,None]);depth=region[:,:,0];reef=region[:,:,1];color=region[:,:,2];sand=region[:,:,3]
front=y[np.argmax(reef,axis=0)];nonpass=np.max(reef,axis=0)>.74
assert .61<nonpass.mean()<.985 and np.ptp(front[nonpass])>267 and np.percentile(front[nonpass],75)<-399
assert np.std(color)>.11 and np.mean((depth<.5)&(depth>.11))>.22 and np.mean(depth>.87)>.128
assert np.sum(sand>.36)>7500 and np.abs(np.corrcoef(reef.ravel(),color.ravel())[0,1])<.9
assert np.min(point([-445,-422,-465],[-761,-753,-748])[:,3])>.17
print('Projected reef: occupied, crest p10/90 m, plume m²',nonpass.mean(),np.percentile(front[nonpass],[10,90]),np.sum(sand>.36))
for m0 in ('SM_OuterBank','SM_Spit'):
 v,t=load(p/(m0+'.bin'));assert np.isfinite(v).all() and len(t)>100000
 if m0=='SM_OuterBank':
  assert min(v[:,2])<-105. and max(v[:,2])<0. and np.mean(v[:,5]>.4)>.96
  assert np.max(v[:,1])<0 and np.ptp(v[:,0])>=3000
 else:
  assert min(v[:,0])>105. and min(v[:,1])<-293. and np.ptp(v[:,0])>620
  assert min(v[:,2])<-3. and max(v[:,2])>2.9
print('Independent submerged shelf, sediment, landward sand spit')
