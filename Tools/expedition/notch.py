"""Local basalt ribs, belay lines, contacts for three walkable, reversible scrambles.
The authored surfaces and runtime share surveyed, asymmetric pairs of grips.
Origin is the lower pitch node. X uphill, Y right, Z elevation, all in metres.
"""
from pathlib import Path
import sys,struct
import numpy as np
from assets import Assets,mesh
from hardware import Kit
from traverse import Thread
from belay import line,clip,ALLOY,AMBER,SLATE
from lithic import shell
from terrain import smooth

SLOPE=.296


def chart(H,r):
    n=int(np.ceil(H/.232))+1
    z=np.linspace(.048,H,n)
    z[1:-1]+=r.uniform(-.027,.026,n-2)
    k=np.arange(n+6);side=2*(k%2)-1
    a=np.r_[z,H+np.arange(1,7)*np.mean(np.diff(z))]
    relief=.017*np.cos(1.7*k)+.009*np.sin(.4*k)+r.uniform(-.012,.013,len(k))
    x=SLOPE*a-.149+relief
    y=side*(r.uniform(.162,.24,len(k))+.039*np.sin(1.04*k)+.149*smooth(H-.15,H+.37,a))
    # The outer 10 cm of a fissure carry one boot; six holds up the same
    # worn edge can also take a fingertip. Climb and downclimb use one table.
    boot=np.c_[x,y,a]
    wrist=boot[6:]+np.array([.039,0.,-.097]);return boot,np.c_[boot[:n],wrist]


def facade(k,p,t,c):
    # Coordinates also drive small changes in the iron/ash mix. Normals and
    # the large rock scan stay in world space even on vertical split faces.
    p=p.reshape(-1,3);x,y,z=p.T
    dust=np.clip(.54+.18*np.sin(2.4*z+2.*x)+.125*np.cos(y*7.-2.1*x)+c,.055,.95)
    age=np.clip(.45+.28*np.cos(x*3.+y*4.-z*2.7)+.16*np.sin(11.*x+7.13*y),.04,.98)
    colour=np.c_[dust,.37+.31*age,.54+.39*dust,.46*age]
    k.add(p,t,(colour,np.c_[dust,age]),np.c_[z+.14*x+.063*y,y-.25*x]*.83)


def wedge(k,r,o,front,back,width,height,wear,tilt,landing=False):
    # Avoid a polar fan collapsing to a needle under the light. The top is
    # one real tread, with the return eroded into a skirt below ground.
    angle=r.uniform(-3.,3.)
    x,y=np.meshgrid(np.linspace(front,back,67),np.linspace(-width,width,61),indexing='ij')
    away=smooth(.34*width,.92*width,abs(y));lip=smooth(front+.49,front,x)
    vein=.046*np.sin(5.2*y+.82*x+angle)+.013*np.sin(18.*y+.81*x)+.028*np.cos(4.*x-4.1*y)
    xx=x+lip*(.079*away+vein+.5*tilt*y)
    yy=y+.045*np.sin(x*4.18+.85*y+angle)*away
    edge=np.clip((x-front)/.385,0.,1.);roll=edge*.5*np.pi
    zz=-(height*.78)*(1.-np.sin(roll)**.68)-height*.9*smooth(.71,.999,abs(y)/width)
    zz+=vein*(away+.36*lip)+.017*np.sin(11.*x+7.*y)*away
    p=np.stack([xx,yy,zz],-1)+o
    facade(k,p,mesh.grid(*x.shape),wear)


def shear(k,r,at,size,angle,wear=0.):
    v,t=shell(2);loose=r.uniform(.952,1.047,(len(v),1))
    p=np.sign(v)*abs(v)**r.uniform(.56,.91)*size*loose
    p[:,0]+=.253*p[:,2]+.057*np.sin(3.14*p[:,2]+.53*p[:,1]);p[:,2]+=.061*p[:,1]
    p[:,:2]=p[:,:2]@np.array([[np.cos(angle),np.sin(angle)],[-np.sin(angle),np.cos(angle)]])
    facade(k,p+at,t,wear)


def cheek(k,o,height,wear,tilt,phase):
    # At the very top there is no wall to swallow the inner end of the
    # fracture. Give each exposed cheek its own solid return and soften
    # the corner left of the hand. The upper palm stays on a level patch.
    x,y,z=o;side=np.sign(y)
    v,f=shell(4);a,b,c=(v/(np.sum(v**10,axis=1)**.1)[:,None]).T
    across=.246+.036*np.sin(z*1.35)
    high=.182+height*.21
    yy=across*b+side*(across-.106)
    xx=.264*a+.298;zz=high*(c-1.)
    mask=smooth(.064,.151,abs(yy))
    angle=np.cos(9.*yy+phase)+.42*np.sin(23.*yy+11.*xx+phase)
    fold=.016*np.sin(16.*xx+9.*zz+phase)+.008*np.sin(18.*yy+27.*zz)
    zz+=mask*(.028*angle+.38*tilt*yy+fold)
    xx+=zz*.162+.065*abs(yy)+fold*smooth(.06,.27,-zz)+.019*angle*mask
    yy+=side*.027*smooth(.06,.23,-zz)+.008*np.sin(21.*xx+22.*zz+phase)
    p=np.stack([xx,yy,zz],-1)+o
    facade(k,p,f,wear-.074)


def joint(k,o,depth,height,wear,tilt,phase,top):
    # A succession of broken strata. Each reaches out into one flank of
    # the cut, or across the flue in a shallow diagonal. Keep only the
    # weathered bearing right under the hand level. The same geometry
    # carries the boot on the next stroke, regardless of climb direction.
    if top:
        cheek(k,o,height,wear,tilt,phase);return
    x,y,z=o;side=np.sign(y);r=np.random.default_rng(round(10000*z))
    span=r.uniform(.41,1.31);cross=r.uniform(.145,.259)
    if r.random()>.79:cross=r.uniform(.35,.76)
    a,b=(cross,span) if side>0 else (span,cross)
    left=np.linspace(-a,0.,round(a/.020)+1);right=np.linspace(0.,b,round(b/.020)+1)
    w=np.r_[left,right[1:]];u=w[:,None];dist=abs(u)
    # Split profile in X/Z, from the buried root through the jutting lip
    # and over the flat. The front bevel itself is only a few millimetres.
    nodes=np.array([[depth,-.92],[.32,-1.],[.192,-.821],[.142,-.616],
                    [.086,-.474],[.066,-.337],[.068,-.183],[.057,-.083],
                    [.057,-.041],[.064,-.009],[.074,0],[.119,0],[.163,-.001],
                    [.199,.042],[.243,.211],[depth,.39]])
    nodes[:,1]*=height
    segments=[np.linspace(q,h,max(1,round(np.linalg.norm(h-q)/.029)),endpoint=False) for q,h in zip(nodes,nodes[1:])]
    profile=np.vstack([*segments,nodes[-1:]])
    fold=np.sin(u*11+phase)*.34+.42*np.cos(17*u-phase)+.2*np.sin(34*u+phase*.6)
    vein=.038*np.sin(u*6.86+phase)+.014*np.cos(21.*u-phase)
    away=smooth(.049,.188,dist);tail=smooth(.23,1.,np.clip((dist-.06)/np.where(u>0,b,a),0.,1.))
    shearline=tilt*.57+.12*np.cos(z*4.76)
    xx=np.broadcast_to(profile[:,0],(w.size,len(profile))).copy()
    zz=np.broadcast_to(profile[:,1],xx.shape).copy()
    # Offset whole layers together. Independent high-frequency Y offsets
    # folded back over the neighbouring ring along the thin front bevel.
    yy=np.broadcast_to(u+y,xx.shape)
    zoff=away*(vein+u*shearline+.024*fold)
    xoff=.24*tail+away*(.017*np.sin(19.*u+phase)+.041*dist+.032*fold)
    wave=.007*np.sin(22.*u+13.*zz+phase)+.004*np.cos(46.*u-19.*zz)
    xx+=x+xoff+.22*zz+wave*(away+.59*smooth(.01,.12,-zz))
    zz+=z+zoff+.018*fold*smooth(.16,.33,xx-x-xoff)
    # Retreat the entire profile beneath the rope. Let the serrated lip
    # keep its depth instead of clamping adjacent samples to the same X.
    relief=np.max(SLOPE*zz-xx-.078,axis=1,keepdims=True)
    xx+=np.maximum(0.,relief)*(1.-smooth(.035,.117,abs(yy-.495)))
    # End faces return into the rock. Keep the centre of the passage open.
    pos=np.stack([xx,yy,zz],-1)
    facade(k,pos,mesh.grid(*xx.shape)[:,[0,2,1]],wear-.085)


def throat(k,r,boot,L,H):
    # A continuous core sits in front of the shallower underlying collision
    # mesh. Extend the return well under the bank at the narrowest pitch.
    y,z=np.meshgrid(np.linspace(-2.87,2.87,72),np.linspace(-.51,H,round((H+.51)/.058)),indexing='ij')
    relief=.066*np.sin(y*4.63+.85*z)+.039*np.sin(11.5*y-1.6*z)+.023*np.cos(2.3*y+9.3*z)+.018*r.normal(size=z.shape)
    split=.051*np.sin(3.1*z-1.6*y)+.027*np.sin(12.1*z+.92*y)+.015*np.cos(21.*y-5.77*z)
    core=SLOPE*z+.079+(.81+.45*smooth(.43,.88,abs(y)))*relief+split
    core=np.maximum(core,SLOPE*z-.019)
    core+=smooth(.54,2.87,abs(y))*(.63+.31*np.sin(y+z*.87))
    facade(k,np.stack([core,y,z],-1),mesh.grid(*y.shape)[:,[0,2,1]],-.205)
    # Foliation in the wall and a deeper V-shaped cut at the foot. The
    # centre is always clear but blocks protrude next to either shoulder.
    for side in (-1,1):
        for band in range(3):
            dz=r.uniform(.33,.86);n=int((H+1.2)/dz)
            for i,z0 in enumerate(np.linspace(-.28,H+.21,n)):
                x=SLOPE*z0+.16;d=r.uniform(.74,1.31)+band*.747;w=min(d-.51,r.uniform(.36,1.1))
                ax=r.uniform(.28,1.17);turn=r.uniform(-.23,.23)
                if side>0 and band==0:d+=.17
                shear(k,r,[x+ax*.32-.16*band,d*side,z0],[ax,w,r.uniform(.45,.87)],turn,r.uniform(-.28,.15))
        for j in range(14):
            x=r.uniform(-.5,L+.59);d=r.uniform(.93,2.37)
            shear(k,r,[x,d*side,H+r.uniform(-.41,.2)] if x>L*.73 else [x,d*side,r.uniform(-.38,.26)],
                  r.uniform([.36,.26,.23],[.62,.45,.54]),r.uniform(-.27,.31),r.uniform(-.23,.039))
    for i,(x,y,z0) in enumerate(boot):
        depth=r.uniform(.473,.719);height=r.uniform(.194,.403)
        if z0>H+.015:
            # The last six grips are on the two cheeks beside the exit.
            depth=1.07
            shear(k,r,[x+.548,y*1.9,z0-.227],[.53,.32,.443],0.,-.14)
        joint(k,[x,y,z0],depth,height*r.uniform(.91,1.03),r.uniform(-.08,.24),r.uniform(-.28,.28),r.uniform(-3.,3.),z0>H+.015)
    # Broad top: a level tread for walking out after both boots have arrived.
    wedge(k,r,[0.,0.,H-.012],H*SLOPE-.039,L+.27,1.1,.55,-.024,-.1,True)
    wedge(k,r,[0.,0.,H-.125],H*SLOPE+.103,L+.42,1.72,.92,-.05,-.13,True)
    if H<6. and L>3.:
        wedge(k,r,[-.69,-.897,.147],-.666,.838,.604,.488,.07,.07,True)


def wire(lib,i,H,L):
    k=Kit();z=np.linspace(.153,H+1.14,round((H+1.)*129));points=np.c_[SLOPE*z-.137,.495+.011*np.sin(z*1.61),z]
    line(k,points,diameter=.014,up_axis=np.array([0.,1.,0.]))
    for a in [.167,H+1.121]:
        x=SLOPE*a-.137;y=.495+.011*np.sin(1.61*a)
        k.shaft([x,y,a-.061],[x,y,a+.061],.012,('d16c32',.741,0.,.87),n=17)
        for h in (.027,.034,.044):k.shaft([x,y,a+h],[x,y,a+h+.004],.0124,SLATE,n=15)
        k.shaft([x+.01,y,a],[x+.452,y,a-.118],.0124,ALLOY,n=19)
        k.shaft([x+.068,y,a-.019],[x+.09,y,a-.026],.051,SLATE,n=23)
        clip(k,(x+.011,y,a),angles=(0,-16,0),body=ALLOY,sleeve=AMBER)
    k.write(lib,f'SM_Line{i}')


def build(lib):
    t=Thread();r=np.random.default_rng(746014);out=bytearray(struct.pack('<II',0x31434d4c,len(t.pitches)))
    for i,(a,b) in enumerate(t.pitches):
        H=t.points[b,2]-t.points[a,2];L=t.s[b]-t.s[a];boot,rows=chart(H,r)
        k=Kit();throat(k,r,boot,L,H);k.write(lib,f'SM_Pitch{i}','M_Rindstone',nanite=True)
        wire(lib,i,H,L)
        np.savetxt(lib.d/f'pitch{i}.csv',rows,delimiter=',',header='toe_X,side,height,wrist_X,side,height',comments='')
        out+=struct.pack('<Ifff',len(rows),L*100,H*100,SLOPE)+(rows*100.).astype('<f4').tobytes()
    (lib.d/'Notches.rock').write_bytes(out)

if __name__=='__main__':
    lib=Assets(sys.argv[1]);build(lib);lib.commit()
