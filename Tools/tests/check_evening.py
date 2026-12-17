"""One fixed-coordinate cliff sample: decompose colour changes by sun height.
Daylight should rouse the ledges and leave blue-grey shade below; assess
physical response from source linear data and the display appearance independently."""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());rows=list(csv.DictReader((p/'route.csv').open()));assert m['working_hdr'] and m['route']=='sundial'
print('Cliff, grey shadows and glowing ledges:')
frames=[]
for j in [0,len(rows)//2,len(rows)-1]:
 a,meta=scene(p,j);h,w=a.shape[:2];zone=np.s_[round(.219*h):round(.391*h),round(.464*w):round(.594*w)];q=cv2.imread(str(p/f'view_{j:05d}.png'))[zone][:,:,::-1].astype('f');r,g,b=q.transpose(2,0,1);y=.21*r+.715*g+.075*b;lo,hi=np.percentile(y,[20,80]);mask=y<lo;lit=y>hi
 span=np.percentile(a[zone]@np.array([.213,.715,.072]),[12,85]);contrast=cv2.GaussianBlur(y,(0,0),3).std();row=[np.mean((r-b)[mask]),np.mean((r-b)[lit]),contrast,*span];print(rows[j]['sun'],np.round(row,2));frames.append(row)
s=np.array(frames);assert np.ptp(s[:,1])>9 and s[-1,1]>s[0,1]+8 and s[-1,1]>56
assert s[0,3]>1.44*s[-1,3] and s[0,4]>1.8*s[-1,4],'illumination absent despite sky change'
assert np.mean(s[:,0])<27.8 and s[-1,1]-s[-1,0]>52 and s[1,2]>14.8,'uniform ochre across the wall'
