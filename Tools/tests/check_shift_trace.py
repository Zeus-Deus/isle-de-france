"""Read an editor-only -MorneTraceShift visit (Saved/Intake.fit).

Walk the street, speak to both workers and follow Neri to the unloading bay.
Record an uninterrupted cycle on each side of the change to a washed brake.
Pass ART TRACE and either 1 or 2 for the required load. This is native pose
readback plus skinning of the independently reopened weights, not a render.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_neri_contact import worker,mesh
from check_senn_contact import grip


def read(path):
    with path.open('rb') as f:
        assert f.read(8)==b'FIT1'+bytes([2,61,3,14])
        data=np.fromfile(f,'<f8').reshape(-1,14+2*64*7)
        assert path.stat().st_size==8+data.nbytes and np.isfinite(data).all()
    assert 400<len(data)<16384 and (np.diff(data[:,0])>0).all()
    return data[:,:14],data[:,14:].reshape(-1,2,64,7)


def matrix(q):
    assert (abs(np.linalg.norm(q,axis=-1)-1.)<1.e-6).all()
    return Rotation.from_quat(q.reshape(-1,4)).as_matrix().reshape(q.shape[:-1]+(3,3))


def skin(piv,p,joint,weight,pos,r,ids):
    # Component-space pivots in survey metres. Skin each bone only once.
    x=np.zeros_like(p[ids])
    for k in range(4):
        j=joint[ids,k]
        v=np.einsum('ijk,ik->ij',r[j],p[ids]-piv[j])+pos[j]
        x+=v*weight[ids,k,None]
    return x


def angles(target,pos,r):
    v=target[:,None,:]-pos[:,59:61]
    axis=r[:,59:61,:,0]
    return np.degrees(np.arctan2(np.linalg.norm(np.cross(axis,v),axis=2),(axis*v).sum(2)))


def describe(label,scores):
    assert len(scores)>=8,label
    q=np.percentile(scores,[50,95,100]);print(label,len(scores),'samples: median, p95, max degrees',q.round(3),flush=True)
    assert q[0]<3. and q[1]<5. and q[2]<7.,label


def check(art,path,load):
    a,actors=read(path)
    clock,t,job,age,u,count,bell,senn,neri,glare=a[:,:10].T
    assert set(bell)=={-1.,0.,1.} and not np.any(neri*(job!=0))
    assert not np.any(senn*((t>=7.55)&(t<10.78))) and not np.any(glare*senn)
    assert set(job)==set(range(7)) and set(count)<={0.,1.,2.}
    assert (np.diff(a[:,13])>=0).all()
    # Require the manifest transfer, not just a glimpse of a double stack.
    released=np.flatnonzero((job[1:]==5)&(job[:-1]==4)&(count[:-1]==load)&(np.diff(clock)<.1))
    assert len(released) and np.all(np.diff(a[:,13])[released]==load)
    print('Native frames',len(a),'deliveries seen',len(released),'bells',[(i,int((bell==i).sum())) for i in [0,1]],flush=True)
    for who,name in enumerate(('Senn','Neri')):
        piv,parent,p,j,w,_=worker(art/('SK_'+name+'.bin'))
        k=actors[:,who];pos=k[:,:61,:3];r=matrix(k[:,:61,3:])
        for i in range(1,61):
            b=parent[i];step=r[:,b]@(piv[i]-piv[b]);gap=np.linalg.norm(pos[:,i]-pos[:,b]-step,axis=1)
            assert gap.max()<2.e-6,('parent or unit drift',name,i,gap.max())
        # Sustained turns only. Exclude initial saccades and moving visitors.
        attending=(neri if who else senn).astype(bool)
        changed=np.r_[True,~attending[:-1]|(np.diff(clock)>.12)|(np.linalg.norm(np.diff(a[:,10:13],axis=0),axis=1)>.006)]
        settled=attending & (clock-np.maximum.accumulate(clock*changed)>.70)
        q=angles(a[:,10:13],pos,r)
        # A visitor can be outside comfortable eye range; qualify held looks
        # at the working desk separately from peripheral acknowledgements.
        y=-1.43 if who else -4.
        at_desk=(abs(a[:,11]-y)<.24)&(abs(a[:,10]-105.1)<.25)
        describe(name+' / desk',q[settled&at_desk])
        hidden=(k[:,61:]==0).all(2)
        main=j[np.arange(len(p)),w.argmax(1)]
        if who==0:
            assert not hidden[:,0].any() and hidden[:,1:].all()
            v=mesh(art/'SM_SampleCup.bin')[0][:,:3]
            land=v[(v[:,2]>-.056)&(v[:,2]<.069)]
            hull=ConvexHull(np.unique(land[:,:2],axis=0)).equations
            tool=matrix(k[:,61,3:]);centre=k[:,61,:3]+tool@[-.3502,0.,-.345]
            assert centre[:,2].min()<1.04 and centre[:,2].max()>1.24
            stable=(clock-clock[0]>1.)&((t>8.62)&(t<9.43)|(t>10.23)&(t<10.65))
            last_glare=np.maximum.accumulate(clock*(glare>0.))
            describe('Senn / cup',angles(centre,pos,r)[stable & (clock-last_glare>1.)])
            ids=np.flatnonzero((main>=21)&(main<53)&(main%2==1));gauges=[]
            for i in np.flatnonzero(stable)[::4]:
                x=(skin(piv,p,j,w,pos[i],r[i],ids)-k[i,61,:3])@tool[i]
                gaps,arc,span,_=grip(x,main[ids],x[:,:2]@hull[:,:2].T+hull[:,2]);gauges.append(gaps)
                assert arc>185 and span>65
            g=np.array(gauges);print(name,'pad gap mm',g.min(),g.max(),flush=True)
            assert g.min()>=0 and g.max()<.65
        else:
            present=(job>=1)&(job<=4)
            assert np.array_equal(~hidden[:,0],present) and np.array_equal(~hidden[:,1],present)
            assert np.array_equal(~hidden[:,2],count==2) and (count[present]>0).all()
            moving=(job==3)&(count==load)
            assert moving.sum()>100 and np.ptp(pos[moving,0,1])>8.9
            for mark in (1,4):
                good=(job==mark)&(count==load)&((u>.53)&(u<.91) if mark==1 else (u>.38)&(u<.61))
                up=matrix(k[good,61+load,3:])[:,:,2]
                tip=k[good,61+load,:3]+.046*up
                describe('Neri / '+('clasp' if mark==1 else 'release'),angles(tip,pos[good],r[good]))
            # A visit under a dry brake can legitimately include only
            # single loads. The required load must have landed above.
            for i in range(1,int(count.max())+1):
                has=count>=i
                up=matrix(k[has,61,3:])[:,:,2]
                assert np.max(np.linalg.norm(k[has,61+i,:3]-k[has,61,:3]-up*(.022+.046*(i-1)),axis=1))<2.e-6
            held=(count==load)&((job==2)|(job==3)|((job==1)&(u>=.935))|((job==4)&(u<.42)))
            frame=matrix(k[held,61,3:]);origin=k[held,61,:3]
            gaps=[];pin=Rotation.from_euler('y',14,degrees=True).as_matrix()
            for side in range(2):
                sign=2*side-1
                wrist=np.einsum('ni,nij->nj',pos[held,21+side]-origin,frame)
                slip=np.linalg.norm(wrist-[-.07762366,sign*.222,.11335375],axis=1)
                assert slip.max()<.00025,('loose wrist',side,slip.max())
                ids=np.flatnonzero((main>=21)&(main<=52)&(main%2==1-side))
                groups=[np.isin(main[ids],np.arange(v+side,b+side,2)) for v,b in ((21,23),(47,53),(23,29),(29,35),(41,47),(35,41))]
                for n,i in enumerate(np.flatnonzero(held)):
                    if n%4:continue
                    x=(skin(piv,p,j,w,pos[i],r[i],ids)-origin[n])@frame[n]
                    local=(x-[0.,sign*.186,.094])@pin+[0.,0.,.094]
                    radius=np.linalg.norm(local[:,:2],axis=1)-.01728
                    band=(local[:,2]>=.035)&(local[:,2]<=.128)
                    gaps.extend(radius[mask&band].min()*1000 for mask in groups)
            print(name,'pad gap mm',min(gaps),max(gaps),flush=True)
            assert min(gaps)>=0 and max(gaps)<1.6
    print('Measured mounted hands, eyes, tools and actual freight transfer. No raster assertion.')


if __name__=='__main__':
    assert len(sys.argv)==4 and sys.argv[3] in ('1','2')
    check(Path(sys.argv[1]),Path(sys.argv[2]),int(sys.argv[3]))
