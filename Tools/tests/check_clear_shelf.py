"""Tests water and glints on the shallow far-side window using pristine
pre-exposure. Check saturation control for air and sea separately. Stills
without hardware GI or no working scene-linear data cannot pass.
"""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route']=='shade' and m['working_hdr'] and n['working_hdr'] and m['rt_lumen_active'] and n['rt_lumen_active']
r,s=[next(csv.DictReader((d/'route.csv').open())) for d in(p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split(): assert r[k]==s[k],k
a,b=[scene(x)[0]for x in(p,q)]
def response(rgb):
 c=rgb[468:563,905:1312];y=c@np.float32([.213,.715,.072]);blu=np.maximum(.02,c[:,:,1]/np.maximum(.05,c[:,:,0]));pulse=np.std(np.log2(np.maximum(5,y)) - cv2.GaussianBlur(np.log2(np.maximum(5,y)),(0,0),4.3));return [np.median(y),np.median(blu),pulse]
old,new=map(response,(a,b));print('Median working luminance, turquoise G/R, dispersion in stops',np.round([old,new],3))
assert new[1]>1.05*old[1] and new[2]>old[2]*1.09 and new[0]>.64*old[0],'flat, pearlescent lagoon or dark water'
assert np.median(abs(np.log2(b[41:184,420:1143]/a[41:184,420:1143])))<.021,'unrelated sky shift'
