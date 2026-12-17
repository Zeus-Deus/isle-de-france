"""Verify native colour readbacks survive non-interactive lossless PNG transcode."""
from pathlib import Path
import sys,json,numpy as np,cv2
p=Path(sys.argv[1]); j=json.loads((p/'take.json').read_text()); fs=sorted(p.glob('view_*.bgra'))
assert len(fs)==j['frames'] and len(fs)>0,'no complete raw sequence'
for i,f in enumerate(fs):
    assert f.stem==f'view_{i:05d}'
    raw=np.memmap(f,'u1',mode='r',shape=(j['h'],j['w'],4))
    assert np.all(raw[...,3]==255)
    rgb=cv2.imread(str(f.with_suffix('.png'))); assert rgb is not None and np.array_equal(raw[:,:,:3],rgb)
print('All BGRA8 and decoded PNG colours match:',len(fs))
