"""A low, anchored generation of salt-worn leaves must coexist with upright
new growth. Measure all emitted plants relative to the actual triangulated
bed. A texture darkened to suggest contact won't change these results.
"""
from pathlib import Path
import sys,json,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from tideline import Ground

p=Path(sys.argv[1]);g=Ground(p)
plan=json.loads((p/'placement.json').read_text())
low=[];high=[];hanging=[];touch=[];fold=[];joints=[]
for m in plan['stands']:
    if not m['mesh'].startswith('SM_Batatran'):continue
    f=p/(m['mesh']+'.bin');_,n,_,_=np.fromfile(f,'<u4',4)
    v=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18))
    start=np.flatnonzero((v[:,12]>.9)&(np.roll(v[:,12],1)<.1))
    assert len(start)>24 and np.all(start>=42)
    leaf=v[start[:,None]+np.arange(182)].reshape(-1,14,13,18)
    assert (leaf[:,:,:,12]>.99).all()
    lamina=leaf[:,:,:,:3]+np.array(m['poses'][0][:3])*.01
    tip=v[start[:,None]-np.arange(1,6),:3].mean(axis=1)
    joints.extend(np.linalg.norm(tip-leaf[:,0,6,:3],axis=1))
    h=lamina[:,:,:,2]-g.height(*lamina[:,:,:,:2].reshape(-1,2).T).reshape(leaf.shape[:3])
    # Require the distal blade to lie low too, not just the tip of a stem.
    h0=np.percentile(h[:,6:,:],17,axis=(1,2));hanging.extend(h0)
    low.append(np.mean(h0<.017));high.append(np.mean(h0>.075))
    touch.extend(h.ravel())
    cup=(lamina[:,6,1,2]+lamina[:,6,11,2])*.5-lamina[:,6,6,2]
    fold.extend(cup[h0<.017])
    assert np.percentile(h,.01)>-.006
print('Low leaves, med / range; raised, median; contact/total',np.round([*np.percentile(low,[50,0,100]),np.median(high)],3),len(fold),len(hanging))
assert len(low)==16 and .17<np.median(low)<.50 and np.min(low)>.04,'uniformly suspended on tall petioles'
assert np.median(high)>.15 and np.max(high)>.46 and np.percentile(hanging,93)>.105,'lost upright crown'
print('Raised rib width, anchor error p99, minimum clearance, buried share',np.round([np.median(fold),np.percentile(joints,99),min(touch),np.mean(np.array(touch)<-.002)],5))
assert np.percentile(joints,99)<.0014 and np.median(fold)>.0015,'unwelded or flattened cup'
assert np.mean(np.array(touch)<-.002)<.001,'buried lamina'
