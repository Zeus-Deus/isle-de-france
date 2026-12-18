"""One stitched, camera-independent sea skin. Leave original coast and far
rim untouched, spend samples on the deck-height crossing and the turn back.
All coordinates are metres; shore.y is the local breaker distance.
"""
from pathlib import Path
import sys,struct
import numpy as np
from numba import njit
from assets import Assets,load
from geology import axis
from terrain import coast,surfbar,smooth

@njit
def strip(tri,number,a,b,s,reverse=False):
    # Walk two increasing polylines. Each edge occurs exactly once on its
    # own side, including at a change of density. No hidden skirts.
    i,j=0,0
    while i<len(a)-1 or j<len(b)-1:
        x,y=a[i],b[j]
        if j==len(b)-1 or (i<len(a)-1 and s[a[i+1]]+s[x]<s[b[j+1]]+s[y]):
            i+=1;z=a[i]
        else:
            j+=1;z=b[j]
        tri[number,0]=x;tri[number,1]=y if reverse else z;tri[number,2]=z if reverse else y
        number+=1
    return number


def emit(lib,key,v,t):
    assert np.isfinite(v).all() and t.min()>=0 and t.max()<len(v)
    with (lib.d/(key+'.bin')).open('xb') as f:
        f.write(struct.pack('<IIII',0x314d5349,len(v),len(t),0));v.astype('<f4',copy=False).tofile(f);t.astype('<u4',copy=False).tofile(f)
    lib.mesh(key,'M_WestPass',False,False);print(key,len(v),len(t),flush=True)


def cut(lib,reference):
    v,t=load(reference/'SM_Sea.bin')
    base=np.flatnonzero(v[:,1]==-12000.);xs=v[base,0].astype(float)
    assert len(base)==1680 and np.all(np.diff(xs)>0) and np.min(np.diff(base))>=480
    # All columns are intact here, seaward of the inset original swash.
    i,k=np.searchsorted(xs,[-836.,266.]);j,l=77,460
    rect=base[i:k+1,None]+np.arange(j,l+1)
    west,east=xs[i],xs[k];south,north=v[rect[0,[0,-1]],12].astype(float)
    assert south<=-1045. and -6.5<north< -6. and east>233.
    rim=np.concatenate([rect[:,0],rect[-1,1:],rect[-2::-1,-1],rect[0,-2:0:-1]])
    remove=np.zeros(len(v),bool);remove[rect[1:-1,1:-1]]=True
    skip=remove[t].any(1)
    # On a regular grid one diagonal runs corner to corner at two extremities.
    interior=np.zeros(len(v),bool);interior[rect]=True;skip|=interior[t].all(1)
    assert skip.sum()==2*(k-i)*(l-j)
    layout=~remove;indices=np.cumsum(layout,dtype=np.int32)-1
    emit(lib,'SM_SeaBay',v[layout],indices[t[~skip]])
    del indices,layout,interior,remove,skip
    # Geometry is stationary, not nudged with the camera. The two paths are
    # embedded in a much wider grid to retain the surface during diversions.
    left,right=west+5.,east-2.
    levels=axis([south+8.,(-883.,2.),(-815.,.91),(-703.,.53),(-532.,.56),(-93.,.65),(-42.,.43),(north-.25,.25)])
    center=np.interp(levels,[-1030,-811,-701,-620,-575,-526,-395,-245,-141,-68,-35,-6],[-445,-445,-445,-447,-390,-325,-211,-100,-15,15,34,32])
    xrows=[]
    for y,c in zip(levels,center):
        width=68. if y<-480 else 81.
        pitch=.27 if y>-48. else .47 if y>-93. else .58
        row=axis([left,(c-width-38.,2.85),(c-width,1.19),(c+width,pitch),(c+width+38.,1.19),(right,2.85)])
        xrows.append(row)
    counts=np.array([len(row) for row in xrows]);start=np.r_[0,np.cumsum(counts)[:-1]]+len(rim)
    x=np.concatenate(xrows);e=np.repeat(levels,counts)
    y=e+coast(np.clip(x,-850,850))*(1-smooth(280,860,-e))
    # At the two distant ends of the bay the old bank is a chord, not a
    # sampled spline. Matching that chord prevents small folded triangles
    # where a 25 cm strip attaches to a curved line with 6.5 m intervals.
    rim_y=np.interp(x,xs[i:k+1],v[rect[:,-1],1])+e-north
    y+=(rim_y-y)*smooth(north-3.,north-.25,e)
    z=-np.maximum(0.,np.hypot(x,y)-1200.)**2/(2*6371000.)
    body=np.zeros((len(x),18),'f');body[:,:3]=np.c_[x,y,z];body[:,5]=body[:,6]=body[:,9]=1.
    body[:,10:14]=np.c_[x,y,e,surfbar(x)];body[:,14:]=1.
    out=np.vstack((v[rim],body));del body
    edge={index:m for m,index in enumerate(rim)}
    key=lambda a:np.array([edge[n] for n in a],np.int32)
    rows=[np.arange(a,a+n,dtype=np.int32)for a,n in zip(start,counts)]
    tri=np.empty((2*len(out)-len(rim)-2,3),'i');n=0
    # The joint at each of the four corners belongs to exactly one pair
    # of strips; courses run E-W and the narrow side joins run N-S.
    line=[key(rect[:,0]),*rows,key(rect[:,-1])]
    for a,b in zip(line,line[1:]):n=strip(tri,n,a,b,out[:,0])
    n=strip(tri,n,key(rect[0]),np.array([r[0]for r in rows]),out[:,12],True)
    n=strip(tri,n,np.array([r[-1]for r in rows]),key(rect[-1]),out[:,12],True)
    assert n==len(tri)
    emit(lib,'SM_SeaCrossing',out,tri)

if __name__=='__main__':
    lib=Assets(sys.argv[1]);cut(lib,Path(sys.argv[2]));lib.commit()
