"""Prove moving evidence, observer bearing and rejection before a clean high exposure.
Read the actual player camera and ordered input, never a successful-looking last frame.
"""
from pathlib import Path
import sys,json,csv,numpy as np
from PIL import Image
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());q=list(csv.DictReader((p/'route.csv').open()))
assert m['route']=='clearing' and m['hw_lumen']==1 and m['body'] and m['rate']>=20 and not m['pending']
assert len(q)==m['frames'] and all(i['driver']=='input' and int(i['pending'])==0 for i in q)
assert {r['key'] for r in q}=={'Idle','E'}
assert sum(r['key']=='E' and a['key']=='Idle' for a,r in zip(q,q[1:]))==3
rows=list(csv.DictReader((p/'sighting.csv').open()));assert len(rows)==len(q)
series=lambda k:np.array([float(i[k]) for i in rows]);gap,count,latched,rig,page=map(series,['opening','count','aligned','lens','spread'])
assert count[0]==1 and count[-1]==2 and np.sum(np.diff(count)!=0)==1
shots=[i+1 for i,(w,r) in enumerate(zip(q,q[1:]))if r['key']=='E'and w['key']=='Idle']
a,b=shots[1:];assert latched[a-1] and latched[b-1] and gap[a]<.22 and gap[b]>.88
# PC.InputKey is injected from the pawn tick. Unreal latches the rising
# edge for the next controller tick, not in the draw that queues the input.
assert rig[shots[0]]==-1 and rig[shots[0]+1]==1
assert count[a+1]==1 and rig[a+1]==1 and count[b]==1 and count[b+1]==2 and page[-1]==3 and rig[-1]<0
assert max(abs(float(j['yaw'])+100.565) for j in q[a:b])<.36
assert max(abs(float(j['pitch'])+8.887) for j in q[a:b])<.38
assert np.ptp(gap[a:b])>.78
# Lock fractions in the finder: for the slit, long axis almost horizontal,
# camera depth foreshortens its narrow edge. It should read against both banks.
def window(j):
 rgb=np.asarray(Image.open(p/('view_%05d.png'%j)).convert('RGB')).astype(float)
 h,w=rgb.shape[:2];y,x=h//2,w//2;return rgb[y-18:y+18,x-65:x+65]
low=np.median([window(i)for i in range(a-4,a)],axis=0);high=np.median([window(i)for i in range(b-4,b)],axis=0)
print('Upper exposures',a,b,'phase',gap[a],gap[b],'dark change p98',np.percentile((low-high).mean(-1),98))
assert np.percentile((low-high).mean(-1),98)>10,'No dark parting around the sight'
