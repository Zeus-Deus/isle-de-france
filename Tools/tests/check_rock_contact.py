"""Ray-test actual artist's tread, finger pads and lifeline against all visible ledges.
The mesh transfer has no hidden contact proxy. Use both faces, at each station.
"""
from pathlib import Path
import sys,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load
p=Path(sys.argv[1])

def hits(tri,xy,ref):
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);k=n[:,2]>.000000001
    a,b,c=np.moveaxis(tri[k],1,0);sup=[]
    clo=np.min(tri[k,:,:2],1);chi=np.max(tri[k,:,:2],1)
    def det(x,y):return x[:,0]*y[:,1]-x[:,1]*y[:,0]
    for pt,r in zip(xy,ref):
        i=np.flatnonzero(np.all((pt>=clo)&(pt<=chi),1));o=a[i];u=b[i]-o;v=c[i]-o;s=pt-o[:,:2];h=det(u,v);m=det(s,v)/h;w=det(u,s)/h
        z=(o[:,2]+m*u[:,2]+w*v[:,2])[(m>=-.00001)&(w>=-.00001)&(m+w<=1.00001)]
        sup.append(z[np.argmin(abs(z-r))]-r if len(z)else 100.)
    return np.array(sup)

for i in range(3):
    v,f=load(p/f'SM_Pitch{i}.bin');tri=v[f,:3].astype(float);b=np.loadtxt(p/f'pitch{i}.csv',delimiter=',',skiprows=1)
    boot=b[:,:3].copy();boot[:,0]+=.146
    wrist=b[:,3:6].copy();wrist[:,0]+=.048;wrist[:,2]+=.097
    a=hits(tri,boot[:,:2],boot[:,2]);u=hits(tri,wrist[:,:2],wrist[:,2]);bad=np.flatnonzero(abs(u)>.008)
    print(i,'max sole / grip mismatch mm',abs(a).max()*1000,abs(u).max()*1000,'bad',bad,flush=True)
    assert np.max(abs(a))<.007 and not len(bad)
    # A running line must never disappear inside the flanks, not just clear the old bed.
    v,f=load(p/f'SM_Line{i}.bin')
    rings=v[:13*round((b[-1,2]+1.)*129),:3].reshape(-1,13,3)
    centres=rings[:,:12].mean(axis=1).astype(float)
    assert np.all(np.diff(centres[:,2])>0) and np.max(np.linalg.norm(rings-centres[:,None],axis=-1))<.0074
    centres=centres[(centres[:,2]>.364)&(centres[:,2]<b[-1,2]+.901)]
    def contacts():
        path=centres[::4];axis=path[1:]-path[:-1];start=path[:-1]
        lo=np.min(tri,1);hi=np.max(tri,1);count=0
        for x,y,z in zip(start,path[1:],axis):
            sel=np.flatnonzero(np.all((hi>=np.minimum(x,y))&(lo<=np.maximum(x,y)),1))
            if not len(sel):continue
            o,a,d=np.moveaxis(tri[sel],1,0);a-=o;d-=o;v=x-o;w=np.cross(z,d);e=np.einsum('ij,ij->i',a,w);e[np.abs(e)<1.e-13]=np.inf
            co=np.cross(v,a);t0=np.einsum('ij,ij->i',co,d)/e;s=np.einsum('ij,ij->i',v,w)/e;t=co@z/e
            count+=np.count_nonzero((np.isfinite(e))&(t0>=0)&(t0<=1)&(s>=0)&(t>=0)&(s+t<=1))
        return count
    count=contacts();print('Rope through solid',count);assert count==0
