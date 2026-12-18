"""Check continuity of the far ocean around the outer rim and behind the island.
All coordinates are metres; don't give the shoulder a visible edge of a stage.
"""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p,base=map(Path,sys.argv[1:]);name='SM_Swell'
assert (p/(name+'.bin')).is_file(),'the game ends at the sides of the old sea'
v,t=load(p/(name+'.bin'));q,_=load(base/'SM_Sea.bin')
# Compare the bearing of every point along the original wet mesh, including
# the *reduced* grid columns adjacent to the inserted fine near swash patch.
idx=(q[:,1]==-12000)|(abs(q[:,0])==5000)|(q[:,12]==np.float32(2.3))
def keys(a):return {r.tobytes()for r in a[:,[0,1,2,12,13]]}
assert not (keys(q[idx])-keys(v)), 'unmatched edge or wrong wave coordinates'
xy=v[:,:2];h=v[:,2];r=np.linalg.norm(xy,axis=1);assert r.max()>71000 and np.mean(v[:,5]>.98)>.97
assert not ((abs(xy[:,0])<4900)&(xy[:,1]<-11.)&(xy[:,1]>-11980.)).any()
assert min(h)>-1300. and max(h)<.16 and min(h)<-365.
tri=v[t,:3];n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);assert np.min(n[:,2])>0
# Horizon curve is allowed to be real. A rectangular boundary must not be.
far=xy[r>62000];az=np.sort(np.arctan2(far[:,0],far[:,1]));assert np.max(np.diff(np.r_[az,az[0]+2*np.pi]))<.028
print('Matched sea rim and following sky: all bearings, max km',round(r.max()/1000,1))
