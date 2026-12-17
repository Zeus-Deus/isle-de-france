"""An untiled micro-relief tile: grains, heel-sized scuffs and smaller
slumped walls must not resemble corrugations. Directions in tangent space
must respond to the skimming light, not a simultaneous colour-only effect.
"""
from pathlib import Path
import sys,json,numpy as np,cv2
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());q=next(m for m in plan['materials'] if m['name']=='M_Calcite')['blocks'][0]
assert q['inputs'].get('Crumble')=='T_Crumble' and q['code'].count('Texture2DSample(Crumble,')>=2,'absent wind and traffic layer'
b=next(t for t in plan['textures'] if t['name']=='T_Crumble');assert b['mode']=='cascade';im=cv2.imread(str(p/b['file']),-1);assert im.shape==(2048,2048,4)
wy,wx=[(im[:,:,k].astype('f')-127.5)/255.*.97 for k in (1,2)];a=im[:,:,3].astype('f');h=im[:,:,0].astype('f');amp=np.hypot(wy,wx)
print('Sand perturbation slope p10,50,95,99; chip area; height sigma',np.round(np.percentile(amp,[10,50,95,99]),4),np.mean(a>155),h.std());assert .032<np.median(amp)<.165 and .14<np.percentile(amp,99)<.49 and .001<np.mean(a>155)<.094 and h.std()>12
for z in (wx,wy,h):
 for axis in (0,1):
  edge=np.mean(abs(np.take(z,-1,axis)-np.take(z,0,axis)));step=abs(np.diff(z,axis=axis)).mean();assert edge<1.6*step,'hard edge in packed tile'
 freq=abs(np.fft.rfft2(z-z.mean()))**2
 assert np.sort(freq.ravel())[-10:].sum()/freq.sum()<.113,'single train dominates the surface'
assert np.median(abs(np.gradient(h,axis=1)*wx))>.015 and np.corrcoef(wx.ravel(),(-np.gradient(h,axis=1)).ravel())[0,1]>.8
