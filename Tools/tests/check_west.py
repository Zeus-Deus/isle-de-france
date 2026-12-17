"""Real game-frame coverage for the minimum-height solar reference. Ensure
the entire solar disk stays within the observed domain as the light is lowered.
The sun's reflected image must remain a fragmented path, not a featureless slab.
"""
from pathlib import Path
import sys,cv2,json,numpy as np,csv
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());r=list(csv.DictReader((p/'route.csv').open()));assert m['route']=='sun' and m['working_hdr']
assert 3<float(r[0]['sun'])<6.7 and m['frames']>=2*m['rate'],'no late light sequence'
v=[]
for j in range(0,m['frames'],2):
 rgb=cv2.imread(str(p/f'view_{j:05d}.png'));h,w,_=rgb.shape;sky=rgb[:round(.40*h)].min(2);irrad=rgb[round(.48*h):round(.78*h),:round(.43*w)].min(2)
 v.append([np.mean(sky>244),np.mean(irrad>234),np.std(irrad),np.mean(irrad<135)])
v=np.array(v);print('Solar glints, open sea and sky p10,50,90',np.percentile(v,[10,50,90],axis=0).round(3));assert .00005<np.median(v[:,0])<.12 and .004<np.median(v[:,1])<.31 and np.std(v[:,1])>.001 and np.mean(v[:,2])>19
