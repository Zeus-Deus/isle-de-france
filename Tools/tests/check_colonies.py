"""A vigorous, shaded liane colony and a prostrate salt-stressed finger
should read differently. Measure each shaped lamina, not its bounding box
including sand. Do not accept achieving variety by burying leaves.
"""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from tideline import Ground
p=Path(sys.argv[1]);plan=json.loads((p/'placement.json').read_text());ground=Ground(p)
profiles=[];clearance=[];density=[]
for m in plan['stands']:
 if not m['mesh'].startswith('SM_Batatran'):continue
 f=p/(m['mesh']+'.bin');_,n,_,_=np.fromfile(f,'<u4',4)
 a=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18));leaves=a[a[:,12]>.99].reshape(-1,14,13,18);pts=leaves[:,:,:,:3]+np.array(m['poses'][0][:3])*.01
 h=pts[:,:,:,2]-ground.height(*pts[:,:,:,:2].reshape(-1,2).T).reshape(pts.shape[:3]);clearance.append(h)
 chord=np.linalg.norm(pts[:,-1,6]-pts[:,0,6],axis=1);mid=leaves[:,6,6];density.append(chord)
 profiles.append([np.median(h[:,6,6]),np.median(chord),np.median(mid[:,15]),np.std(h[:,6,6])/np.mean(h[:,6,6])])
view=np.array(profiles)[4:11]; span=np.ptp(view,axis=0);h=np.concatenate(clearance);sizes=np.concatenate(density)
print('Median height, blade length, green albedo and local height CV by colony, near-cove span',np.round(span,4))
print('Root-buried lamina fraction, small leaves and long leaves',np.round([(h<-.003).mean(),(sizes<.043).mean(),(sizes>.085).mean()],5));assert len(profiles)==16 and span[0]>.044 and span[1]>.019 and span[2]>.039,'same plants in every pocket'
assert np.min(view[:,3])>.215 and np.percentile(h,.1)>-.006 and (h<-.003).mean()<.0015
assert (sizes<.043).mean()>.095 and (sizes>.085).mean()>.036
