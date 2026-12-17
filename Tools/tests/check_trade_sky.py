"""The sky at walking height should be luminous, clearly blue between
white cloud banks, and the sunlit sand should keep its pale cream character."""
from pathlib import Path
import sys,cv2,numpy as np,csv,json
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['route']==n['route']=='walk' and m['w']==n['w']==1920 and m['working_hdr'] and n['working_hdr']
u,v=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
assert all(u[k]==v[k]for k in ('eyex','eyey','eyez','yaw','pitch','roll','world','sun'))
def probe(d):
 c=cv2.imread(str(d/'view_00000.png'))[:,:,::-1].astype('f');r,g,b=c.transpose(2,0,1);y=.213*r+.715*g+.072*b
 sky=np.s_[12:287,100:970];sand=np.s_[742:992,792:1564];cloud=(b-r)[sky];patch=y[sky];sea=c[525:656,48:590];a=sea[:,:,1]-sea[:,:,0];bright=(c[sky].min(2)>248).mean()
 return np.array([np.median(cloud),np.percentile(cloud,85),np.percentile(patch,86)-np.percentile(patch,16),np.median(y[sand]),np.median((r-b)[sand]),np.percentile(a,81),bright])
a,b=map(probe,(p,q));print('Sky B-R med/high, cloud range, sand Y/R-B, lagoon G-R, clip',np.round([a,b],3))
assert b[0]>a[0]+9 and b[1]>a[1]+13 and b[1]<114 and b[2]>max(25.,a[2]*.94),'sky remains grey or homogeneous'
assert b[3]>149 and 5.<b[4]<44. and b[5]>22 and b[6]<.035,'lost warm sand, colored water, or highlights'
