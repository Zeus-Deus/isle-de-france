"""A distant open column shouldn't be noisier than the near coral.

Compare actual SDR frames from the locked reeftrip entry and rest, before
any secondary luma or compression pass. Preserve a little texture in the
return instead of blurring the whole frame to get a smooth horizon.
"""
from pathlib import Path
import sys,json,csv,numpy as np
from PIL import Image
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());assert m['w']==1280 and m['h']==720 and m['rate']==24
r=list(csv.DictReader((p/'route.csv').open()));assert m['route']=='reeftrip'
failed=[]
for j in (603,604,851,875):
    with Image.open(p/('view_%05d.png'%j))as im:q=np.asarray(im.convert('RGB'),dtype='f')@np.array([.213,.715,.072],dtype='f')
    horizon=int(360.+640.*np.tan(np.deg2rad(float(r[j]['pitch'])))/np.tan(np.deg2rad(44.)))
    upper=q[horizon-75:horizon-20,401:880];lower=q[horizon+20:horizon+81,401:880]
    flick=lambda k:float(np.std(np.diff(k,axis=1)))
    print(j,'sky/column horizontal first differences',round(flick(upper),2),round(flick(lower),2))
    if flick(lower)>(3. if j<700 else 2.45):failed.append(j)
with Image.open(p/'view_00981.png')as im:floor=np.asarray(im.convert('L'),dtype='f')[142:552,482:876]
print('floor',round(float(floor.std()),2),'detail',round(flick(floor),2))
assert floor.std()>5.7 and flick(floor)>.60,'lost shoulder texture'
assert not failed,('distant shafts look like a vertical screen',failed)
print('Noisy distant band suppressed; inspect for texture loss and geometric discontinuities.')
