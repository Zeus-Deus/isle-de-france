"""Locked SDR wedges for the unlit, low-sun swim. Not an HDR or likeness score."""
from pathlib import Path
import sys,json,csv,numpy as np
from PIL import Image
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text())
assert m['route']=='reeftrip' and m['rate']==24 and m['w']==1280 and m['h']==720
r=list(csv.DictReader((p/'route.csv').open()));d=list(csv.DictReader((p/'dive.csv').open()))
assert int(d[601]['wet']) and int(d[1142]['wet']) and not int(d[1155]['wet'])
assert -3.<float(r[851]['eyez'])*.01<-2.4 and abs(float(r[851]['sun'])-11.4)<.02
fail=[]
def rgb(i):
    with Image.open(p/('view_%05d.png'%i)) as im:return np.asarray(im.convert('RGB'),dtype='f')[:,200:-200]
def light(a):return a@np.asarray([.213,.715,.072],dtype='f')
def quant(a):return np.round(np.percentile(a,[4,50,96]),1)
# The upper slope is shaded, not an abyss. Preserve chroma in the shadows,
# texture on the lit flats and a real decrease with distance.
for frame,low,hi in [(674,108,173),(851,78,144),(875,78,144),(981,124,187)]:
    a=rgb(frame);floor=a[-212:];dim,mean,sun=quant(light(floor));channel=np.median(floor,axis=(0,1));black=np.mean(floor[:,:,0]<1.)
    print(frame,'floor',dim,mean,sun,'rgb',channel,'crushed R %.3f'%black)
    if not (low<mean<hi and sun-dim>25. and sun<235. and channel[0]>11. and black<.18):fail.append(('bed',frame))
    if frame in (851,875) and np.median(light(a[:140]))<86.:fail.append(('mirror',frame))
# Local response over the port, not a simultaneous blackout. This checks
# the bottom, away from the sky/land silhouette, while the port fills.
entry=np.array([np.median(light(rgb(i)[-212:]))for i in range(597,607)])
print('entry',entry.round(1));assert np.isfinite(entry).all()
if min(entry)<76. or max(abs(np.diff(entry)))>54.:fail.append('entry')
for i in (602,603,604,605,606):
    lum=light(rgb(i));slope=abs(np.diff(lum.mean(1)))[153:343].max();print('seam',i,round(float(slope),2))
    if slope>9.:fail.append(('seam',i))
assert not fail,fail
print('Unlit bed readable; moving water port retains local contrast. Inspect actual moving frames.')
