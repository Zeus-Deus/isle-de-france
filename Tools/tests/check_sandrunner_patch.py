"""Check the registered millimetre relief against a real generated coast.

Usage: check_sandrunner_patch.py COAST_ART RUNUP.hgt SANDRUNNER_ART
The two inventories can be the same directory after combining recipes.
"""
from pathlib import Path
import struct
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
from sandrunner_refuge import surface


class Section:
    """Use actual indexed triangles, including the shear in the Y rows."""
    def __init__(self,path):
        vertices,faces=load(path)
        p=vertices[:,:3]
        idx=np.flatnonzero((p[:,0]>-5.22)&(p[:,0]<-3.09)&(p[:,1]>.6)&(p[:,1]<3.2))
        columns,counts=np.unique(p[idx,0],return_counts=True)
        self.x=columns[counts>20]
        start=[]
        for x in self.x:
            row=idx[(p[idx,0]==x)&(p[idx,1]>1.105)]
            start.append(row[0])
        stride=int(np.median(np.diff(start)))
        length=np.flatnonzero(p[start[0]:start[0]+stride,1]>=2.8)[0]+1
        index=start[0]+np.arange(len(start))[:,None]*stride+np.arange(length)
        self.grid=p[index].astype(float)
        assert (self.x[:,None]==self.grid[:,:,0]).all()
        keys=index[:-1,:-1].ravel()
        expected=(keys[:,None]+[0,stride,stride+1,0,stride+1,1]).reshape(-1,3)
        assert np.array_equal(faces[np.isin(faces[:,0],keys)],expected),'shore triangulation changed'

    def height(self,x,y):
        g=self.grid;i=np.searchsorted(self.x,x)-1
        assert np.min(i)>=0 and np.max(i)<len(g)-1
        a=(x-self.x[i])/(self.x[i+1]-self.x[i])
        base=g[i,0,1]*(1-a)+g[i+1,0,1]*a
        pitch=(g[i,-1,1]*(1-a)+g[i+1,-1,1]*a-base)/(g.shape[1]-1)
        j=np.floor((y-base)/pitch).astype(int)
        assert np.min(j)>=0 and np.max(j)+1<g.shape[1]
        # Barycentric coordinates in the actual lower or upper triangle,
        # not bilinear height interpolation across the diagonal.
        l,r,d,u=g[i,j],g[i+1,j],g[i+1,j+1],g[i,j+1]
        diagonal=l[...,1]+a*(d[...,1]-l[...,1])
        side=np.where((y<diagonal)[...,None],r-l,d-u)
        span=np.where((y<diagonal)[...,None],d-r,u-l)
        b=(y-l[...,1]-a*side[...,1])/span[...,1]
        return l[...,2]+a*side[...,2]+b*span[...,2]


def main(coast,runup,art):
    beach=Section(coast/'SM_Beach.bin');contact=Section(coast/'SM_Contact.bin')
    hx,hy=-4.81,1.96
    x,y=np.meshgrid(np.linspace(-4.96,-3.4,401),np.linspace(1.48,2.18,201))
    ground=beach.height(x,y);walking=contact.height(x,y)
    hz=beach.height(np.asarray(hx),np.asarray(hy))
    fitted=surface()((x-hx)*1000,(y-hy)*1000)*.001+hz
    error=abs(ground-fitted).max()*1000;difference=abs(ground-walking).max()*1000
    print('max fit / collider delta (mm)',error,difference)
    assert error<.002 and difference<2.
    with runup.open('rb') as f:
        assert struct.unpack('<4sIIIff',f.read(24))==(b'SEA1',256,64,512,24.,.125)
        heights=np.fromfile(f,'u1').reshape(512,64,256)
    # Include all neighbours used by the spatial and temporal taps. Convex
    # interpolation can't exceed the maximum of the contributing grid values.
    levels=(heights[:,52:61,86:104].max((1,2))/255.-.5)*.5
    margin=ground.min()-levels.max()
    print('minimum clearance above all 512 run-up phases (m)',margin)
    assert margin>.05
    v,_=load(art/'SM_SandRefuge.bin');p=v[:,:3].astype(float)
    gap=1000.*(p[:,2]+hz-beach.height(p[:,0]+hx,p[:,1]+hy))
    outer=(v[:,12]==1)&(abs(p[:,0])<.08)
    for side in (-1,1):assert gap[outer&(p[:,1]*side>.085)].min()<.1
    under=outer&(abs(p[:,1])<.05)
    print('minimum shelter crown clearance (mm)',gap[under].min())
    assert gap[under].min()>55. and gap.min()>-12.


if __name__=='__main__':main(*map(Path,sys.argv[1:]))
