"""A disclosed, scene-referred comparison of the same view at different GI settings."""
from pathlib import Path
import sys,json,numpy as np
from PIL import Image,ImageDraw,ImageFont
from linear import scene
p,q,out=map(Path,sys.argv[1:]);m=json.loads((p/'gi.json').read_text());a,b=[scene(k)[0] for k in (p,q)];assert a.shape==b.shape
# Use one fixed response for both, not the two independently eye-adapted PNGs.
W=min(a.shape[1],1440);H=round(W*9/16);grid=Image.new('RGB',(W*2,H+124),(20,23,23));f=ImageFont.truetype('DejaVuSans.ttf',26);k=ImageFont.truetype('DejaVuSans.ttf',19)
draw=ImageDraw.Draw(grid);light=(242,238,226);shade=(193,202,198)
for i,(titles,rgb) in enumerate([('Lumen • dynamic GI',a),('Dynamic GI off',b)]):
    v=np.maximum(rgb/5070.,0.);c=v/(1+v);display=np.where(c<.0031308,12.92*c,1.055*c**(1/2.4)-.055)
    im=Image.fromarray(np.uint8(display*255.+.5)).resize((W,H),Image.Resampling.LANCZOS);grid.paste(im,(i*W,60));draw.text((i*W+25,14),titles,font=f,fill=light)
draw.text((24,H+82),'Same pose, sun and game time. Identical linear-to-display curve. Sky and reflection system remain enabled.',font=k,fill=shade)
assert not out.exists();grid.save(out,quality=97,subsampling=0)
print(out,grid.size)
