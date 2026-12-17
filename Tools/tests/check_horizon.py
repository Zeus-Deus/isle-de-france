from pathlib import Path
from PIL import Image
import sys, numpy as np
for path in sys.argv[1:]:
    p=Path(path);im=np.array(Image.open(p).convert('RGB')).astype('f')
    h,w,_=im.shape
    band=im[round(h*.37):round(h*.48)]
    white=(band.min(axis=2)>244).mean(axis=1)
    print(p.parent.name,'max blown-out horizon row fraction',round(float(white.max()),4))
    assert white.max()<.18,'washed-out near-white horizon band'
