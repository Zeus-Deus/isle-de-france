"""Clean exposure warning gate for captured frames. Does not modify pixels."""
from PIL import Image
from pathlib import Path
import sys,numpy as np
for path in sys.argv[1:]:
    rgb=np.array(Image.open(path).convert('RGB')).astype('i2')
    r,g,b=rgb[:int(len(rgb)*.27)].transpose((2,0,1));warn=((r>140)&(r>g+85)&(r>b+65)).sum(1)
    assert warn.max()<32, (Path(path).name,'Red editor warning above image',int(warn.max()))
    assert rgb.mean()<246 and rgb.std()>9
print('No red warning in upper field; non-blank')
