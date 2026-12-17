"""A low western sun, checked on the actual movable directional light.
Compare the recorded component illuminance against the chosen normalized
optical-path law, independently of the visible change in the rendered cliff.
"""
from pathlib import Path
import sys,json,numpy as np,csv
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());assert m['route']=='sundial' and m['working_hdr']
rows=list(csv.DictReader((p/'route.csv').open()));assert len(rows)==m['frames'] and 'sun_lux' in rows[0], 'no light component trace'
alt,lux,temp,fill=np.array([[float(r[k])for r in rows]for k in ('sun','sun_lux','sun_kelvin','sky_scale')]);e=np.r_[alt,11.4]
rel=1/(np.sin(np.radians(e))+.50572*np.power(6.07995+e,-1.6364));w=48000*np.exp(.149*(rel[-1]-rel[:-1]));d=np.abs(lux/w-1.0);print('Solar altitude, measured lux, kelvin and sky-light intensity',np.array([alt,lux,temp,fill]).T[::max(1,len(rows)//5)].round(3),'max relative error',d.max())
assert d.max()<.0003 and 11200<lux[-1]<16300 and 55100<lux[0]<66000
assert np.max(np.diff(lux))<.1 and np.max(np.diff(temp))<.1 and 2450<temp[-1]<3000 and 4450<temp[0]<5800
assert .21<fill[-1]/fill[0]<.35 and .37<fill[-1]<.55
