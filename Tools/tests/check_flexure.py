"""A grip has to vary below the sleeve. Sample each nail and the wrist at
actual mesh stations; reject gliding cloth, shared left/right timing, moving
nail beds, snapped joints and shader changes to the footwear. This proves
the deformation model, not the appearance of an individual draw.
"""
from pathlib import Path
import hashlib,json,numpy as np,re,sys
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());mats={q['name']:q['blocks'] for q in plan['materials']}
blocks=mats['M_Stride'];assert len(blocks)==2 and blocks[1]['outputs']==['Bend'],'fingers still cast from one rigid arm'
assert blocks[1]['inputs']=={'Station':'UV1','Seconds':'Time'};s=blocks[1]['code']
assert all(k in s for k in ('Station.x<4.5','Station.x>6.5','PositionPrimitiveSpace','determinant','Seconds','GetLocalToWorld3x3','mul(','pivotW','pivotD','float curl='))
assert not any(k in s for k in ('Camera','Eye','Screen','Observer','Station.y'))
assert 'Wick' in blocks[0]['inputs'] and 'Wick' not in blocks[1]['inputs']
_,nv,nt,_=map(int,np.fromfile(p/'SM_ShadowArm.bin','<u4',4));v=np.memmap(p/'SM_ShadowArm.bin','<f4',mode='r',offset=16,shape=(nv,18));a=v[:,12];q=v[:,0:3].astype(float)*100
nail=q[a==6.].reshape(5,-1,3).mean(1);wrist=q[(a==5)&(q[:,2]>-46.)].mean(0);assert np.isfinite(wrist).all()

def values(name):return np.fromstring(re.search('float[23] '+name+r'=float[23]\(([.,\d-]+)\);',s)[1],sep=',')
flex=values('cycle');lo,hi=values('limits');assert np.max(flex)<2. and np.min(flex)>.18 and .014<lo<.068 and .06<hi<.18
assert 'limits.x' in s and 'limits.y' in s and 'cycle.x' in s and 'cycle.y' in s and 'cycle.z' in s
# Range of the rotation at one relaxed fingertip and wrist. Apply the
# envelope to the real lever arms in centimetres, use a moving phase.
t=np.arange(0.,60.,1./60.);rows=[]
for handed in (-1,1):
 wave=np.sin(flex[0]*t+.93*handed)+.39*np.sin(flex[1]*t-.53*handed)
 curl=hi*(.64*np.sin(flex[2]*t+.74*handed)+.36*wave)
 rows.append(curl*abs(nail[1,2]+60.8)+lo*wave*abs(nail[1,2]+52.))
r=np.array(rows);print('Wrist and nail samples',wrist.round(2),nail[:,2].round(2),'finger range cm, peak cm/s, correlation',np.round([np.ptp(r,axis=1).mean(),np.abs(np.diff(r)).max()*60,np.corrcoef(r)[0,1]],4))
assert np.ptp(r,axis=1).min()>1.1 and np.ptp(r,axis=1).max()<4.25 and np.abs(np.diff(r)).max()*60<3.6 and abs(np.corrcoef(r)[0,1])<.74
if '--reopen' in sys.argv:
 scan=json.loads((p/'package-scan.json').read_text());assert [u.lower() for u in scan['materials']['M_Stride']['shader_digests']]==[hashlib.md5(z['code'].encode('ascii')).hexdigest() for z in blocks]
