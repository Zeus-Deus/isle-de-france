"""Live hemisphere vs fixed hemisphere: same changing sun, same clock and
project. Require a different time response where indirect light arrives, not
a constant gain, painted sky or a frame-wide grade. Use unexposed HDR.
"""
from pathlib import Path
import sys,json,numpy as np,csv
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'editor'))
from linear import scene
p,q=map(Path,sys.argv[1:]);m,n=[json.loads((x/'take.json').read_text())for x in (p,q)]
assert m['w']==n['w']==1344 and m['route']==n['route']=='sundial' and m['working_hdr'] and n['working_hdr']
assert not m.get('live_sky') and n.get('live_sky') and m['sky_measured'] and not n['sky_measured'],'no bound live experiment'
a,b=[list(csv.DictReader((x/'route.csv').open()))for x in(p,q)]
assert len(a)==len(b)==189 and all(i[k]==j[k] for i,j in zip(a,b)for k in 'eyex eyey eyez yaw pitch roll world sun sun_lux sun_kelvin sky_scale'.split())
zones=[np.s_[21:105,589:805],np.s_[315:444,22:185],np.s_[641:713,302:505],np.s_[165:280,651:774]]
vals=[]
for j in range(0,len(a),4):
 c,d=[scene(x,j)[0]for x in (p,q)];gains=np.array([np.median(d[z],axis=(0,1))/np.maximum(np.median(c[z],axis=(0,1)),4.) for z in zones]);vals.append(np.log2(gains))
values=np.array(vals);print('live-minus-still EV: sky/trunk/ground/cliff change first & last',np.round([np.median(t,axis=0)for t in (values[:6],values[-6:])],3))
assert np.max(abs(values[:,0,:]))<.065 and np.ptp(values[:,1,2])>.085 and np.max(np.ptp(values[:,2],axis=0))>.045,'no distinct response'
assert np.abs(values[:,1:]).max()<2.45 and np.percentile(abs(np.diff(values[:,1],axis=0)),96)<.31,'jumps or a black sky capture'
