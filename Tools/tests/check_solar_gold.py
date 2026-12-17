"""Temperature, warmth and held western sun. A diagnostic sky probe is
always compared at a controlled pose to avoid interpreting a retuned camera
as improved daylight. Store the shadow and lit medians separately.
"""
from pathlib import Path
import sys,json,numpy as np,csv,cv2
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in(p,q)]
assert m['w']==n['w']==1920 and m['route']==n['route']=='back' and m['working_hdr'] and n['working_hdr'] and m['gi_active'] and n['gi_active']
r,s=[next(csv.DictReader((d/'route.csv').open()))for d in(p,q)]
for k in 'eyex eyey eyez yaw pitch roll world'.split():assert r[k]==s[k]
assert 10.<float(r['sun'])<12. and 6.<float(s['sun'])<9. and float(s['sun_kelvin'])<float(r['sun_kelvin'])-350
assert float(s['sun_lux'])<float(r['sun_lux'])*.88
for d in p,q:
    a=cv2.imread(str(d/'view_00000.png'))[:,:,::-1].astype('f');roi=a[177:466,768:1176];y=roi@np.float32([.213,.715,.072]);lit=(y>np.percentile(y,76))&(y<np.percentile(y,91));shade=y<np.percentile(y,26);C=roi[lit].mean(0);B=roi[shade].mean(0)
    print(d.name,'lit and shade RGB',np.round([C,B],2));
    if d==p:before=C[0]-C[2]
assert C[0]-C[2]>before+8 and C[0]-C[2]>28 and abs(B[0]-B[2])<19 and C[0]>B[0]+40,'no selective low-angle gold'
