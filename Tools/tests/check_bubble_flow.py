"""Packed film transport on the *moving* hydraulic chart. Compare integrated
advection to an independent short shift at a known frame and its reverse.
The velocity values are derived from the production half-open level/vel field.
"""
from pathlib import Path
import sys,json,numpy as np,cv2
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());q=next(m for m in plan['materials'] if m['name']=='M_IndianOcean')['blocks'][0]
assert q['inputs'].get('FilmFlow')=='T_FilmFlow' and q['inputs'].get('Membranes')=='T_WetLace','no transported bubble/wake mapping'
assert q['inputs'].get('NearRock')=='T_WetRim' and 'tideChart.' in q['code']
def decode(name):
 c=cv2.imread(str(p/(name+'.png')),-1);assert c.shape==(4096,8192,4)
 return c[:,:,[2,1,0,3]].reshape(32,128,16,512,4).transpose(0,2,1,3,4).reshape(512,128,512,4)
flow=decode('T_FilmFlow');vel=decode('T_Channels');test=[]
# Two staggered material coordinates. One begins its journey every 16
# physical samples. X,Y range is [-.88,+.88] m; only one step in this test.
for frame in (0,16,32,64,80,112,192,224,288,352,400,448,496):
 for off,channels in [(frame,slice(0,2)),(frame+8,slice(2,4))]:
  a=flow[off,:,:,channels].astype('f');assert np.max(abs(a-127.5))<1
  v=(vel[off+1,:,:,1:3].astype('f')/255.-.5)*4.;u=(vel[off,:,:,1:3].astype('f')/255.-.5)*4.;speed=np.linalg.norm(u,axis=2)
  b=(flow[off+1,:,:,channels].astype('f')/255.-.5)*1.76
  mask=(speed>.21)&(abs(v-u).max(2)<.15)&(np.arange(128)[:,None]<102)
  test.append([np.mean(np.sum((b+.5*(u+v)*24/512)**2,axis=2)[mask])**.5,np.corrcoef(b[mask].ravel(),-v[mask].ravel())[0,1]])
print('First-step departure RMS (m), velocity correlation',np.percentile(test,[5,50,95],axis=0));assert np.median(test,axis=0)[0]<.0065 and np.median(test,axis=0)[1]>.95
middle=flow[7::16,:,:,0:2];assert np.mean(abs(middle.astype('f')-127.5)>8)>.033
assert any(t['name']=='T_FilmFlow' and t['mode']=='field' for t in plan['textures'])
if '--reopen' in sys.argv:
 scan=json.loads((p/'package-scan.json').read_text());assert scan['textures']['T_FilmFlow']['exact']
 print('Native unfiltered motion field survives reopening')
