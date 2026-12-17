"""Show a dry marker at near-surface height is at first wetter after wash
and later dries as the water draws back. Evaluate over matching in-engine
pairs, and separate genuine view changes from the sky-only area.
"""
from pathlib import Path
import sys,numpy as np,cv2,json
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text()) for x in (p,q)]
assert m['route']==n['route']=='basalt' and m.get('wash_rocks')==1 and n.get('wash_rocks')==0,'no dynamic intertidal wetting comparison'
assert m['frames']==n['frames'] and m['frames']>90
variations=[];sky=[];means=[]
for j in range(0,m['frames'],2):
 a,b=[cv2.imread(str(path/f'view_{j:05d}.png')) for path in (p,q)];h,w=a.shape[:2];delta=cv2.absdiff(a,b).astype('f').mean(2);means.append(delta.mean())
 variations.append(cv2.resize(delta,(168,90),interpolation=cv2.INTER_AREA));sky.append(np.mean(delta[:int(.12*h)]>8.))
A=np.array(variations);print('Average RGB delta / spatial P99.9 of temporal change / upper coverage',np.median(means),np.percentile(A.std(0),99.9),np.median(sky))
assert np.percentile(A.std(0),99.9)>1.65 and np.median(means)>.05 and np.median(sky)<.02
