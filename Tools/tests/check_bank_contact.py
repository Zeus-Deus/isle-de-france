"""Isolate the 3D bank itself from the shader's local occlusion. No
moving island under a raised heel; the shirt and stance must stay fixed.
"""
from pathlib import Path
import sys,json,numpy as np,cv2,csv
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route']=='feet' and m['plant'] and n['plant']
assert m.get('banks')==1 and n.get('banks')==0,'no bank geometry control'
legs=list(csv.DictReader((p/'footing.csv').open()));assert legs==list(csv.DictReader((q/'footing.csv').open()))
for l in legs: assert l['soft']=='1' and float(l['seated'])>.9
A,B=[cv2.imread(str(path/'view_00000.png')).astype('f')for path in(p,q)]
derivative=np.abs(A-B).mean(2);rest=derivative.copy();areas=[]
for rangeX in (slice(689,950),slice(950,1210)):
    patch=derivative[482:990,rangeX];rest[482:990,rangeX]=0
    areas.append([np.sum(patch>9.),np.sum(patch>26.),np.percentile(patch,99.93)])
areas=np.asarray(areas);print('Visible edge pixels per shoe and p99.93, other region',areas.round(1),float(np.mean(rest>10.)))
assert np.min(areas[:,0])>70 and np.max(areas[:,0])<5300 and np.min(areas[:,1])>25,'a ridge is absent or not local'
assert np.mean(rest>10.)<.0004,'pressure test changed the view'
