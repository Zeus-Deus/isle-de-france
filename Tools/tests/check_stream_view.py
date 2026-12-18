"""The real stream, not just a director capture, must be free of red warning text.
Only inspect the upper-left diagnostic strip, and ignore isolated bright berries.
"""
from pathlib import Path
import sys,numpy as np
from PIL import Image
bad=[];n=0
for folder in sys.argv[1:]:
    p=Path(folder)
    for f in sorted(p.glob('*.jpg'))+sorted(p.glob('*.png')):
        if f.name.startswith('views') or f.name in ['all.jpg','menu.png']:continue
        with Image.open(f)as image:
            if image.width<940:continue
            v=np.array(image.convert('RGB').crop((0,0,min(1220,image.width),round(.178*image.height))),dtype='i2')
        n+=1;r,g,b=v.transpose(2,0,1);m=(r>130)&(r>g+72)&(r>b+60)
        thick=m.sum(1);spread=m.reshape(m.shape[0],-1,4).any(2).sum(1) if m.shape[1]%4==0 else thick
        if np.max(thick)>90 and np.count_nonzero(spread>52)>4:bad.append((f.name,int(thick.max())))
print('Inspected live stream frames:',n,'possible warnings',len(bad),bad[:6]);assert n and not bad
