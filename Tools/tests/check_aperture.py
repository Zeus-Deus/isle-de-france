"""The canopy opening is measured in fixed body camera views. Preserve the
woven branch texture and do not clear-cut the actual trees to over-brighten a path.
"""
from pathlib import Path
import sys,numpy as np,cv2,json,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in (p,q)];assert m['route']==n['route']=='crown' and m['w']==n['w']==1920 and m['h']==n['h']==1080
u,v=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
assert all(u[k]==v[k]for k in ('eyex','eyey','eyez','yaw','pitch','roll','world','sun'))
def crown(d):
 rgb=cv2.imread(str(d/'view_00000.png'))[:670,15:920,::-1].astype('f');r,g,b=rgb.transpose(2,0,1);y=.21*r+.715*g+.075*b
 detail=abs(cv2.GaussianBlur(y,(0,0),1.)-cv2.GaussianBlur(y,(0,0),5.));sky=((b>1.12*r)&(b>152))|(y>202);green=(g>b*1.14)&(g>r*.995)&(y>43)
 return np.array([sky.mean(),green.mean(),np.mean(detail>14),np.mean(y<15),y.mean()])
a,b=map(crown,(p,q));print('Sky/leaf/fine-edges/blacks/Y',np.round(a,4),'->',np.round(b,4));assert a[0]+.012<b[0]<a[0]+.115,'light wells absent or too large'
assert a[1]*.77<b[1] and a[2]*.94<b[2] and b[3]<.07,'sparse or blurred crown'
