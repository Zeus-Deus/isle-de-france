"""Full-height shadow against bare sand at the same clock, including first
person stance. Distinguish the moving silhouette from the top of the foliage.
"""
from pathlib import Path
import sys,json,cv2,csv,numpy as np
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in (p,q)]
assert m['route']==n['route']=='back' and m['w']==n['w']==1920 and m['body'] and n['body'] and m['working_hdr'] and n['working_hdr']
a,b=[next(csv.DictReader((d/'route.csv').open())) for d in (p,q)]
for k in 'eyex eyey eyez yaw pitch roll world sun'.split():assert a[k]==b[k]
x,y=[cv2.imread(str(d/'view_00000.png')).astype('f')for d in(p,q)]
ch=abs(x-y).mean(2);lower=ch[585:,560:1460];rock=ch[70:380,630:1160];res=np.mean(lower>25);print('Human shadow change in lower frame, ridge control, dark tail:',np.round([res,np.mean(rock>25),np.percentile(lower,99.9)],4))
assert .0011<res<.155 and np.percentile(lower,99.9)>28.,'no readable change of stance'
assert np.mean(rock>25)<.001,'lighting or background changed'
