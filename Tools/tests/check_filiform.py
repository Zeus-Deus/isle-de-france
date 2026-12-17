"""Casuarina: retain the intersections of fine parallel stems when the spray
is 16–64 pixels across. This is a linear box-filter stress test of the source,
not a substitute for checking the native BC7 build against clear-sky controls.
"""
from pathlib import Path
import sys
import cv2
import numpy as np

root=Path(sys.argv[1])
img=cv2.imread(str(root/'T_FilaoSprays.png'),cv2.IMREAD_UNCHANGED)
assert img.shape==(4096,4096,4)
a=img[:,:,3].astype('f')/255.
# Limit the central unbroken core, not the pixels of a real twig near the lens.
# Retain a continuous spine, avoid simply making the whole tree disappear.
full=[]
for row in np.vsplit(a,2):
    for cell in np.hsplit(row,4):
        full.append((cell>.34).mean())
        assert (cell[:70,490:534]>.78).any() and not np.any(cell[:6])
        assert (cell[113:902].max(axis=1)>.91).all()
        assert not np.any(cell[-6:]) and not np.any(cell[:,[0,-1]])
assert min(full)>.125 and max(full)<.32
cores=[];widths=[];stuff=[]
for s in (16,32,64):
    # With a one-third masked clip approximately the dense one-third of a
    # projected texel survives. Do not select a filter scale by camera pose.
    q=cv2.resize(a,(4096//s,4096//s),interpolation=cv2.INTER_AREA)
    m=(q>=.34).astype('uint8')
    core=cv2.erode(m,np.ones((3,3),'uint8'))
    p=cv2.distanceTransform(m,cv2.DIST_L2,5)
    cores.append(core.sum()/m.sum());widths.append(np.percentile(p[m>0],95));stuff.append(m.mean())
print('Surface cover by cell',np.array(full).round(3))
print('Mips 4/5/6: stand-in coverage, solid core fraction, p95 distance to sky',np.array([stuff,cores,widths]).round(3))
assert max(cores)<.32 and np.median(widths)<3.7,'filaments merging into broad opaque tassels'
assert min(stuff)>.105 and max(stuff)<.245,'sprays missing or still a solid mass'
# Loose strands use their own strips; thin, otherwise empty swatches would
# sever these. Test actual exported UV footprints including the bilinear guard.
for tag in 'ABCD':
    path=root/('SM_Filao'+tag+'Leaf.bin');_,n,_,_=np.fromfile(path,'<u4',4)
    v=np.memmap(path,dtype='<f4',mode='r',offset=16,shape=(n,18))
    uv=v[:,10:12]*4096
    fine=np.linalg.norm(np.diff(uv,axis=0),axis=1)<4.5
    idx=np.flatnonzero(fine);assert len(idx)>50000
    x,y=np.unique(uv[np.union1d(idx,idx+1)],axis=0).T
    assert len(x)==8*6*2,(tag,len(x))
    visible=cv2.remap(a,x[:,None]-.5,y[:,None]-.5,cv2.INTER_LINEAR)
    assert np.min(visible)>.42,'loose needles sample the transparent margin'
