"""A comparable study of the west buttress. Retain the illuminated ledges
and cool, dark incisions. Reject a grey slab, uniformly brown face, color
wash, defocused aerial data or high-contrast bright sky on every change.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in (p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route']=='back' and m['working_hdr'] and n['working_hdr']
assert m['live_sky']==n['live_sky']==1
tr=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split():assert tr[0][k]==tr[1][k],k
a,b=[cv2.imread(str(x/'view_00000.png'))[:,:,::-1].astype('f') for x in(p,q)]
def basalt(c):
 c=c[230:423,900:1133];y=c@np.float32([.213,.715,.072]);sun=y>np.percentile(y,83);rock=y<np.percentile(y,31);cool=c[:,:,2]-c[:,:,0];dusk=(y<102)&(cool>-24.);gold=(y>149)&(cool<-37.);lo=cv2.GaussianBlur(y,(0,0),1.25);mid=cv2.GaussianBlur(y,(0,0),5.41)
 return np.array([dusk.mean(),gold.mean(),np.percentile(y,50),np.std(lo-mid),np.std(y-lo),np.mean(cool[sun]),np.mean(cool[rock]),(y<25).mean()])
u,v=map(basalt,(a,b));print('Shadow and sunlit areas, median, facet contrast, fine, warm and shadow B-R, crush',np.round([u,v],3))
assert v[0]>u[0]*1.17 and v[1]>.11 and v[1]<.37 and v[2]>85 and v[5]<-37.,'warm key or dark side missing'
assert v[3]>u[3]*1.04 and v[4]>u[4]*1.01 and v[4]<u[4]*1.7 and v[6]>-19. and v[7]<.012,'readability or spiky edges'
assert np.median(abs(a[21:131,600:1500]-b[21:131,600:1500]))<3.,'changed the sky to tint the rock'
