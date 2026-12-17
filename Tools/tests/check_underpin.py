"""Preserve the photogrammetry where it matters; turn the cut itself into
a crumbled, buried berm edge rather than drawing a skirt or moving the whole
cluster down. This is measured in the exported geometry, not an input flag."""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from scrub import unpack
p=Path(sys.argv[1])
for src,kind in [('coast_rocks_03','Reef'),('coast_land_rocks_02','Basalt')]:
 orig,t,n,uv=next(unpack(p/'source',src));mesh=p/'compiled'/f'SM_{kind}0.bin';_,nv,nt,_=map(int,np.fromfile(mesh,'<u4',4));v=np.memmap(mesh,'<f4',mode='r',offset=16,shape=(nv,18));faces=np.memmap(mesh,'<u4',mode='r',offset=16+nv*72,shape=(nt,3));delta=orig[:,2]-v[:,2];print(kind,'vertex share preserved, maximum settlement (m)',np.mean(abs(delta)<1.e-6),round(float(delta.max()),4))
 assert np.allclose(v[:,:2],orig[:,:2]) and np.allclose(v[:,10:12],uv),'do not register-shift a scan'
 assert np.mean(abs(delta)<1.e-6)>.64 and .54<delta.max()<1.66 and delta.min()>-.001,'no rounded underground transition'
 assert np.ptp(v[:,2])>1.3 and abs(orig[:,2].max()-v[:,2].max())<.005
 assert np.min(np.linalg.norm(v[:,3:6],axis=1))>.995
 # Preserve connected texture seams. No independent displacements at UV splits.
 pos,k=np.unique(orig,axis=0,return_inverse=True);mn=np.full(len(pos),np.inf);mx=-mn.copy();np.minimum.at(mn,k,delta);np.maximum.at(mx,k,delta);assert np.max(mx-mn)<1e-5
 a,b,c=np.moveaxis(v[faces, :3],1,0);cr=np.cross(b-a,c-a);test=(np.linalg.norm(cr,axis=1)>1.e-6)&np.any(delta[faces]>.001,axis=1)
 good=np.einsum('ij,ij->i',cr[test],np.mean(v[faces[test],3:6],axis=1))>0
 print(kind,'reshaped triangles with consistent shading',len(good),np.mean(good));assert good.mean()>.93
