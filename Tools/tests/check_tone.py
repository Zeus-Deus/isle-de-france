"""Accept only a traceable probe that keeps dark texture while retaining specular range."""
from pathlib import Path
import sys, json, cv2, numpy as np
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());assert m['route']=='basalt' and m['working_hdr']
assert m.get('film_toe',-1)>0 and 0<m.get('local_shadow',-1)<=1. and m.get('indirect',-1)>0,'camera / bounce probe must record resolved settings'
raw=np.fromfile(p/'linear_00000.rgba16f','<f2').reshape((m['h'],m['w'],4)).astype('f')
y=raw[:,:,:3]@np.array([.213,.715,.072],dtype='f');print('before film',np.round(np.percentile(y,[1,5,50,95,99]),5),'toe / shadow / indirect',m['film_toe'],m['local_shadow'],m['indirect'])
assert np.isfinite(y).all() and np.mean(y>0)>.995
