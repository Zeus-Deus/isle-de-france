"""Perimeter checks on the live book: texture, shutter sequence and actual source poses."""
from pathlib import Path
import sys,numpy as np,json,csv
from PIL import Image,ImageOps
from scipy.ndimage import gaussian_filter
src,a,b=map(Path,sys.argv[1:]);m=json.loads((src/'manifest.json').read_text());q=next(t for t in m['textures'] if t['name']=='T_FieldLetters');im=Image.open(src/q['file']).convert('RGB');assert im.size==(4096,4096)
assert next(csv.DictReader((a/'route.csv').open()))['driver']=='director'
sight=list(csv.DictReader((b/'sighting.csv').open()));assert float(sight[282]['opening'])>.88 and int(sight[282]['lens'])==1
assert json.loads((b/'take.json').read_text()).get('film_gate')==1,'photograph the water, not the eyepiece'
# The upper spread and the rejected photograph must be the player's actual
# views, not two swash details reused from an earlier coastal walk.
def grey(v):return np.array(v.convert('L').resize((190,123),Image.Resampling.LANCZOS)).astype(float)
for i,take,n,left,top,w,h,ang,crop in [(2,a,0,71,220,820,519,1.8,(143,132,1297,692)),(3,b,282,64,189,800,540,-2.8,(527,283,1073,647))]:
 original=Image.open(take/('view_%05d.png'%n)).convert('RGB').crop(crop);ref=grey(ImageOps.fit(original,(w,h)))
 page=im.crop(((i%2)*2048,2048,(i%2+1)*2048,4096)).resize((2048,1280));W,H=Image.new('L',(w+48,h+108)).rotate(ang,expand=True).size
 mx,my=left+W*.5,top+H*.5;x,y=round(mx-w*.5),round(my-h*.5-30)
 ink=grey(page.rotate(-ang,center=(mx,my)).crop((x,y,x+w,y+h)))
 use=np.s_[5:116,7:185];compare=np.corrcoef(gaussian_filter(ref,.9)[use].ravel(),gaussian_filter(ink,.9)[use].ravel())[0,1]
 print('Evidence on spread',i+1,round(compare,4));assert compare>.932,'different view on the paper'
