"""Probe actual exported topography at old prints; a procedural function alone won't suffice."""
from pathlib import Path
import sys,numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import old_tracks,sand
f=Path(sys.argv[1])/'SM_Beach.bin';_,nv,nt,_=np.fromfile(f,'<u4',4)
a=np.memmap(f,'<f4',mode='r',offset=16,shape=(int(nv),18));t=np.memmap(f,'<u4',mode='r',offset=int(16+72*int(nv)),shape=(int(nt),3))
pts=a[np.abs(a[:,0])<35,:3];tree=cKDTree(pts[:,:2]);track=list(old_tracks());counts=[]
for x,y,angle,side,depth in track:
    q=pts[tree.query_ball_point([x,y],.112)]; counts.append(len(q))
print('minimum, median vertices per 22 cm patch',min(counts),np.median(counts));assert min(counts)>420,'insufficient sampling for individual toes'
for x,y,angle,side,depth in track[8:45:7]:
    q=pts[tree.query_ball_point([x,y],.145)]
    r=q[:,2]-sand(q[:,0],q[:,1]); assert np.percentile(r,96)-np.percentile(r,2)>.009*depth
# Every edge intersecting a representative local patch has exactly two owners.
for cx,cy,*_ in track[7::19]:
    sel=(abs(a[:,0]-cx)<.213)&(abs(a[:,1]-cy)<.245);faces=t[sel[t].any(1)]
    edges=np.sort(np.vstack((faces[:,0:2],faces[:,1:3],faces[:,[2,0]])),axis=1);edges=edges[sel[edges].any(1)];assert len(edges)>100
    _,incidence=np.unique(edges,axis=0,return_counts=True);assert np.all(incidence==2)
print('Densely modelled toe relief with stitched boundaries.')
