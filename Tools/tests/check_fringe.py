"""Survey the actual native source leaves rather than estimated tree bounds.
The low canopy needs slender, drooping silhouettes not just larger green cards.
"""
from pathlib import Path
import sys,numpy as np
p=Path(sys.argv[1]);
for tag in 'ABCD':
 f=p/f'SM_Filao{tag}Leaf.bin';_,nv,nt,_=map(int,np.fromfile(f,'<u4',4));v=np.memmap(f,'<f4',mode='r',offset=16,shape=(nv,18));t=np.memmap(f,'<u4',mode='r',offset=16+nv*72,shape=(nt,3));sp=np.ptp(v[t,10:12],axis=1).max(1);sprays=v[t[sp>.01],:3];thin=v[t[sp<.003],:3];
 q=thin.mean(1);low=v[:,2].min();m=(q[:,2]<low+3.26);facing=np.cross(sprays[:,1]-sprays[:,0],sprays[:,2]-sprays[:,0]);profile=np.abs(facing).sum(0)*.5
 print(tag,'bottom m, physical filaments, low fringe triangles, x/z profile',low,len(thin)//10,m.sum(),profile[[0,2]].round(1));assert len(thin)>13800 and m.sum()>9600,'thin shoots concentrated on too few pegs'
 assert np.ptp(q,axis=0)[2]>3.6,'all the separated strands at a single height'
 assert 200<profile[0]<414 and profile[2]<.502*profile[0], 'broad irises or flat horizontal leaf plates'
 widths=np.linalg.norm(thin[:,:1]-thin[:,1:],axis=-1).min(1)
 assert np.percentile(widths,36)<.0026
