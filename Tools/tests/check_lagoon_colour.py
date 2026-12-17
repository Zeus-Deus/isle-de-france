"""At human height, look through a short clear layer to lit sand and a
longer, more saturated light path over the lagoon. No global colour filter.
Use median chroma within the same areas and guard clipping and distortion.
"""
from pathlib import Path
import json,sys,numpy as np,cv2,csv
u,v=map(Path,sys.argv[1:]);m,n=(json.loads((x/'take.json').read_text()) for x in (u,v));assert m['w']==n['w']==1920 and m['h']==n['h']==1080 and m['route']==n['route']=='water'
a,b=[next(csv.DictReader((x/'route.csv').open())) for x in (u,v)]
assert all(a[k]==b[k]for k in 'eyex eyey eyez yaw pitch roll world sun sun_kelvin sun_lux'.split())
def measure(d):
 rgb=cv2.imread(str(d/'view_00000.png'))[:,:,::-1].astype('f');far=rgb[195:386,790:1710];near=rgb[837:1063,519:1204];y=near@np.float32([.213,.715,.072]);iris=far@np.float32([.213,.715,.072]);sun=y>np.percentile(y,88)
 return np.array([np.median(far[:,:,1]-far[:,:,0]),np.median(far[:,:,2]-far[:,:,1]),np.median((near[:,:,0]-near[:,:,2])[sun]),np.median(iris),np.median(y),np.mean(y>240.),np.std(cv2.GaussianBlur(y,(0,0),1.2)-cv2.GaussianBlur(y,(0,0),5))])
p,q=map(measure,(u,v));print('Middle cyan, blue minus green, near warm on folds, mid Y, near Y, clip, local contrast',np.round([p,q],3))
assert p[0]+4.<q[0]<p[0]+22. and -6.<q[1]<11.,'lagoon still grey or overblue'
assert p[2]+6.<q[2]<p[2]+23.,'lit ivory missing or orange cast'
assert .9<q[3]/p[3]<1.09 and .93<q[4]/p[4]<1.12 and q[5]<.01 and .67<q[6]/p[6]<1.14,'clipped, darker or milky'
