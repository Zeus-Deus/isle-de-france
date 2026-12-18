"""A 5 m hull needs more than one sample under it. A single wet skin and
original outer rim; continuous material inputs across the new chart boundary."""
from pathlib import Path
import sys,numpy as np

sys.path.insert(0,str(Path(__file__).parents[1]/'expedition'))
from assets import load
base,candidate=map(Path,sys.argv[1:]);old,t=load(base/'SM_Sea.bin')
parts=[load(candidate/name)for name in ['SM_SeaBay.bin','SM_SeaCrossing.bin']] if candidate!=base else [(old,t)]
# Measure maximum separation in a disc, not a row artificially aligned to the centreline.
spots=[(34,-9,6,.47),(41,-12,6,.47),(27,-28,6,.61),(12,-63,9,.9),(-96,-232,15,1.05),(-225,-405,12,1.05),(-395,-562,9,1.05),(-448,-614,19,1.05),(-445,-761,30,.97)]
for x,y,r,limit in spots:
    widths=[]
    for v,f in parts:
        keep=(v[:,0]-x)**2+(v[:,1]-y)**2<r*r
        if not keep.any():continue
        idx=f[keep[f].any(1)];p=v[idx,:2];widths.append(abs(p-np.roll(p,1,axis=1)).max())
    assert widths and max(widths)<limit,('crew would sit between water samples',x,y,widths)
assert len(parts)==2
rim=lambda p:(p[:,1]==-12000)|(abs(p[:,0])==5000)|(p[:,12]==np.float32(2.3))
a,f=parts[0];b,g=parts[1];assert np.array_equal(old[rim(old)],a[rim(a)])
assert np.array_equal(old[old[:,12]>-6.],a[a[:,12]>-6.]) and b[:,12].max()< -6.
assert len(a)+len(b)<2950000
# Exact single-edge inventory through the join. A T junction leaves a loose edge.
def fringe(v,tri):
    key=tri.astype('u8');other=np.roll(key,1,axis=1)
    code=np.minimum(key,other)<<32|np.maximum(key,other)
    bins,count=np.unique(code,return_counts=True);assert count.max()<=2
    tail=bins[count==1];ij=np.c_[tail>>32,tail&0xffffffff];p=v[ij][:,:,[0,1,2,12,13]]
    return {tuple(sorted((l.tobytes(),r.tobytes())))for l,r in p}
ab=fringe(a,f);bb=fringe(b,g);assert bb<=ab and len(bb)>1400 and ab-bb==fringe(old,t)
tri=b[g,:2];u=tri[:,1]-tri[:,0];v=tri[:,2]-tri[:,0];assert np.min(u[:,0]*v[:,1]-u[:,1]*v[:,0])>0.
print('Single surface; vertices, faces, matched edges',len(a)+len(b),len(f)+len(g),len(bb))
