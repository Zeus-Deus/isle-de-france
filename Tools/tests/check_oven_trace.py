"""Read an opt-in -MorneTraceWindow visit: ART Saved/Window.fit.

Require one real invitation through the entire turn, without assuming the
number of previous household calls. No fabricated joints or fitted frames.
"""
from pathlib import Path
from types import SimpleNamespace
import sys
import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_shift_trace import angles, matrix, skin
from check_neri_contact import worker, mesh
from check_oren import distance, support
from check_iri_task import top_faces


def read(path):
    with path.open('rb') as f:
        assert f.read(8)==b'FIT2'+bytes([1,61,1,10])
        data=np.fromfile(f,'<f8').reshape(-1,10+62*7)
        assert path.stat().st_size==8+data.nbytes and np.isfinite(data).all()
    assert 115<len(data)<8192 and (np.diff(data[:,0])>0).all()
    return data[:,:10],data[:,10:].reshape(-1,62,7)


def turns(a):
    clock,phase,invited,served,near,look=a[:,:6].T
    assert set(invited)=={0.,1.} and set(look)=={0.,1.} and set(near)<={0.,1.}
    assert np.all((phase>=0.)&(phase<=1.)) and not (look*(1.-near)).any()
    for count in (served,a[:,9]):
        assert (count==np.floor(count)).all() and (np.diff(count)>=0.).all()
    assert np.all((a[:,9]-served>=0.)&(a[:,9]-served<=1.))
    t=phase*9.18
    assert not (look*((t>=.12)&(t<8.88))).any()
    edges=np.flatnonzero(np.diff(np.r_[0,invited,0]))
    for start,end in edges.reshape(-1,2):
        if start==0 or end==len(a):continue
        dt=np.diff(clock[start-1:end+1])
        assert dt.max()<.101 and abs(dt.sum()-10.30)<.21
        assert np.ptp(served[start:end])==0 and t[start]==0. and t[end-1]>9.
        moving=np.flatnonzero(t[start:end]>0.)+start
        assert len(moving)>90 and np.max(np.abs(np.diff(t[moving])-np.diff(clock[moving])))<1.e-5
        yield np.arange(start,end)


def contacts(art,piv,p,joint,weight,pos,r,bread,rot,hold):
    # Stick to the original support patches after first contact. Finding
    # the closest pair afresh each frame can conceal a sliding grip.
    v,tri=mesh(art/'SM_MarkedLoaf.bin');crust=v[:,:3].astype(float)[tri]
    tree=cKDTree(crust.mean(1))
    main=joint[np.arange(len(p)),weight.argmax(1)]
    def local(i,ids):
        return (skin(piv,p,joint,weight,pos[i],r[i],ids)-bread[i])@rot[i]
    pins=[];first=hold[0]
    for side in range(2):
        for k in (21,51,27,33,45,39):
            region=np.flatnonzero(main==k+side);assert len(region)
            pad=local(first,region);_,which=tree.query(pad,k=16)
            gaps=distance(pad.repeat(16,0)[:,None,:],crust[which.ravel()])
            i,j=divmod(int(gaps.argmin()),16);pins.append((region[i],which[i,j]))
    ids,faces=np.array(pins).T
    pts=np.array([local(i,ids) for i in hold]);low=pts[:,[5,11]]
    assert (low[:,0,0]<-.09).all() and (low[:,1,0]>.09).all() and low[:,:,2].max()<.02
    assert np.linalg.norm(pts-pts[0],axis=2).max()<.0001,'loaf slides through the fingers'
    gaps=np.array([distance(q[:,None,:],crust[faces]) for q in pts])
    assert gaps.shape==(len(hold),12) and gaps.max()<.00033,('grip gap',gaps.max())
    shifted=distance((pts[0]-[0.,0.,.03])[:,None,:],crust[faces]);assert shifted.max()>.003
    print('Opposed grips',len(hold),'largest gap mm',round(float(gaps.max()*1000),4))


def check(art,path):
    a,b=read(path);clock,phase,invited,served,near,look=a[:,:6].T
    pos=b[:,:61,:3];r=matrix(b[:,:61,3:]);bread=b[:,61,:3];rot=matrix(b[:,61,3:]);t=phase*9.18
    piv,parent,p,j,w,_=worker(art/'SK_Iri.bin')
    for i in range(1,61):
        h=parent[i];step=r[:,h]@(piv[i]-piv[h]);gap=np.linalg.norm(pos[:,i]-pos[:,h]-step,axis=1)
        assert gap.max()<2.e-6,('mapped joint or unit drift',i,gap.max())
    seated=(t<=2.28)|(t>=7.02)
    assert np.max(np.abs(bread[seated]-[98.76,-14.15,1.26]))<2.e-6
    assert np.max(np.abs(rot[seated]-np.eye(3)))<2.e-6
    sole=np.flatnonzero(p[:,2]==0.);assert len(sole)>=16
    v,f=mesh(art/'SM_RowFlags4.bin')
    floor=top_faces(SimpleNamespace(p=v[:,:3],t=f),[98.,-14.,.30],[99.2,-13.,.33])
    pad=skin(piv,p,j,w,pos[0],r[0],sole)
    g=pad[:,2]-support(floor,pad[:,:2]);assert g.min()>-.000003 and g.max()<.0001
    eyes=angles(a[:,6:9],pos,r).max(1);n=0
    for group in turns(a):
        n+=1
        greet=group[(t[group]==0.)&(look[group]==1.)&(eyes[group]<7.)]
        # The same uninterrupted look must survive multiple game ticks.
        runs=np.split(greet,np.flatnonzero(np.diff(greet)!=1)+1)
        duration=max((clock[z[-1]]-clock[z[0]] for z in runs if len(z)),default=0.)
        assert duration>.23,('short acknowledgement',duration)
        mark=group[(t[group]>=4.28)&(t[group]<=5.54)]
        assert len(mark)>=11 and np.ptp(clock[mark])>1.10 and np.all(rot[mark,0,2]>.75)
        assert np.all((bread[mark,2]>1.55)&(bread[mark,2]<1.62))
        nick=mark[(t[mark]>5.10)&(t[mark]<5.41)];assert len(nick)>=3
        aim=bread[nick]+rot[nick]@[.036,-.032,0.]
        miss=angles(aim,pos[nick],r[nick]);assert miss.max()<2.,('missed nick',miss.max())
        hold=group[(t[group]>=2.12)&(t[group]<=7.16)]
        assert t[hold[0]]<2.28 and t[hold[-1]]>7.02
        contacts(art,piv,p,j,w,pos,r,bread,rot,hold)
        for i in group:
            assert np.max(np.abs(skin(piv,p,j,w,pos[i],r[i],sole)-pad))<3.e-6,'foot slide'
        print('Eye contact s',round(float(duration),3),'mark s',round(float(np.ptp(clock[mark])),3),
              'largest nick error deg',round(float(miss.max()),3))
    assert n,'no completed invitation in the deployed window'
    print(len(a),'native frames;',n,'complete invitation(s); both feet supported.')


if __name__=='__main__':check(*map(Path,sys.argv[1:]))
