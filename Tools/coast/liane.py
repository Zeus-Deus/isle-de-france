"""Liane batatran on the berm: adventitious nodes, runners and bifid leaves.

The plant is modelled in metres directly against the triangulated foreshore. Each
colony gets its own pivot; wind weights are zero at the root and on buried stems.
No site photographs, flower sprites or cutout quads are used in this layer.
"""
from pathlib import Path
import sys
import cv2
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
import mesh
from terrain import coast,smooth
from tideline import Ground
from library import block,shader

# X, inland distance from the local wash, width, outward bearing, runner count.
# Leave an irregular walking lane through the two openings; dense colonies at
# their edges send one or two feelers downhill beyond the main pad.
POCKETS=(
    (-37.5,10.8,1.42,-.33,10), (-26.5,9.3,.87,.24,7),(-19.1,10.5,1.1,-.28,8),
    (-14.4,8.18,.88,-.11,9),(-10.6,8.75,1.31,.61,12),(-7.3,11.86,.94,.33,13),
    (-6.6,9.45,1.11,-.21,12),(-2.27,12.17,.92,.16,9),
    (2.43,10.18,1.4,.31,18),(6.13,13.07,.89,-.29,11),(9.63,10.29,1.31,-.27,16),
    (13.11,8.93,1.04,-.35,10),(17.32,12.73,1.56,.84,11),
    (23.19,7.88,.8,.44,6),(28.9,10.6,1.28,-.48,10),(38.9,9.7,1.34,.66,8))

# Patches have different access to shelter and organic material. Short,
# salty probes, old mats and newly rooted runners coexist on the strand.
# Anchor coordinates and trunk exclusions stay put for the approved walk.
SHELTER=(.48,.13,.8,.22,.71,.94,.13,.64,.06,.94,.33,.15,.73,.11,.44,.8)


def venation(d):
    """Four differently weathered charts. RG = microrelief, B = chlorophyll,
    A = senescence. The outline, crease and larger secondary folds are geometry."""
    rng=np.random.default_rng(737)
    cv2.setNumThreads(3)
    out=np.zeros((1024,1024,4),'f')
    for i in range(4):
        n=512
        y,x=np.mgrid[0:n,0:n].astype('f')
        s=x/(n-1);q=2.*y/(n-1)-1.
        edge=abs(q)
        def grain(k):
            v=rng.standard_normal((k,k)).astype('f')
            return cv2.resize(v,(n,n),interpolation=cv2.INTER_CUBIC)
        pool=grain(9)+.48*grain(21)+.41*grain(67)
        supple=grain(46)*.51+grain(181)*.21
        veins=np.exp(-(q*47.)**2)*(1.-.6*s)
        for side in (-1,1):
            t=side*q
            for u in np.linspace(.035,.854,7):
                birth=u+rng.uniform(-.041,.039)
                trace=s-birth-(rng.uniform(.155,.255)*t+.15*t**2)*(1.-u*.676)-.002*supple
                ridge=np.exp(-(trace/(.0051-.0016*edge))**2)
                veins+=ridge*(t>0.)*(1.-edge**2)*.79
        # Fine reticulum follows the lamina, smaller cells near the midrib.
        a=(s+.003*supple+.004*pool)*285.+q*21.
        b=(q+.005*supple)*92.+s*26.
        veins+=.14*np.exp(-3.1*(np.sin(a+.6*np.cos(1.33*b))**2+np.sin(.57*b)**2))
        veins+=.102*np.exp(-((edge-.976)*89.)**2)
        patch=smooth(.56,2.4,pool+.16*supple+1.48*edge**5)
        spot=grain(95)+.5*grain(32)+.33*grain(201)
        spot=smooth(2.07,2.5,spot)*smooth(.12,1.9,pool+edge)
        relief=veins*1.63+.36*supple+.36*pool+.06*grain(412)-spot*.51
        dy,dx=np.gradient(relief)
        ink=.505+.265*veins+.049*pool+.047*supple-.16*spot
        tile=np.stack((.5-.435*dx,.5-.33*dy,ink,np.clip(.09*patch+.56*spot+(i*.15)*patch**2,0.,1.)),2)
        ox=(i%2)*n;oy=(i//2)*n
        out[oy:oy+n,ox:ox+n]=tile
    Image.fromarray(np.uint8(np.clip(out*255+.5,0,255))).save(d/'T_Venation.png',compress_level=2)


class Patch:
    def __init__(self,origin,rng,shelter):
        self.origin=origin;self.rng=rng;self.shelter=shelter
        self.points=[];self.faces=[];self.tone=[];self.uv=[];self.aux=[];self.n=0

    def append(self,p,tri,uv,c,aux):
        p=p.reshape(-1,3)
        self.points.append(p-self.origin);self.faces.append(tri+self.n);self.n+=len(p)
        self.uv.append(uv.reshape(-1,2));self.tone.append(c.reshape(-1,4));self.aux.append(np.broadcast_to(aux,(len(p),2)))

    def cord(self,line,radius,tint,flex):
        # Shared rings. Keep even buried bits connected to both visible ends.
        q=np.linspace(0,1,len(line))[:,None]
        bend=mesh.unit(np.gradient(line,axis=0))
        axis=np.eye(3)[np.argmin(np.max(np.abs(bend),axis=0))]
        a=mesh.unit(np.cross(bend,axis));b=np.cross(bend,a)
        theta=np.linspace(0,2*np.pi,6)
        direction=a[:,None,:]*np.cos(theta)[None,:,None]+b[:,None,:]*np.sin(theta)[None,:,None]
        p=line[:,None,:]+radius*(1.-.34*q[:,:,None])*direction
        uv=np.stack(np.broadcast_arrays(q,theta[None,:]/(2*np.pi)),axis=2)
        c=np.zeros((*p.shape[:2],4));c[:,:,:3]=tint*(.81+.28*uv[:,:,0:1]);c[:,:,3]=flex*q*q
        self.append(p,mesh.grid(len(q),6)[:,::-1],uv,c,[0.,0.])

    def blade(self,petiole,phi,length,angle,age,flip,root,radius,stem_colour):
        r=self.rng;u=r.uniform
        tip=petiole[-1]
        side=np.array([-np.sin(phi),np.cos(phi),0.]);d=np.array([np.cos(phi),np.sin(phi),0.])
        s,q=np.meshgrid(.5-.5*np.cos(np.linspace(0.,np.pi,14)),np.sin(np.linspace(-.5*np.pi,.5*np.pi,13)),indexing='ij')
        width=length*u(.37,.546)
        notch=u(.063,.194);splay=u(-.091,.056)
        # A rounded pair of lobes, separated by the leaf's characteristic notch.
        forward=length*(s+splay*q*s-.133*q*q*(s-.47)+s**4*(.086*np.sin(np.abs(q)*3.09)-notch*np.exp(-17.*q*q)))
        span=width*(.119+.863*np.sin(np.pi*(.015+s*.918))**.526)*(.789+.406*s)
        worn=1.-age*u(.0,.27)*np.exp(-115*(s-u(.4,.91))**2)*np.abs(q)**6
        lateral=q*span*worn*(1.+.037*np.cos(9.*s+q*7.)+.035*np.sin(17.*s))
        lateral+=s*s*length*u(-.115,.115)
        twist=u(-.39,.38)*s+.062*np.sin(7.*s+phi)
        fold=u(.086,.286)*np.abs(lateral)-.006*length*np.exp(-80*q*q)
        lift=fold+lateral*twist+length*(.083*np.sin(3.21*s)-s**3*u(.13,.41))
        lift+=length*.015*np.sin(36*s-4.1*np.abs(q))*q*q
        p=tip+(forward*np.cos(angle)-lift*np.sin(angle))[:,:,None]*d+lateral[:,:,None]*side
        p[:,:,2]+=forward*np.sin(angle)+lift*np.cos(angle)
        # A low generation lies on the warm sand and a second tier rises
        # above it. At a node shorten the petiole and lamina as a unit:
        # a displaced leaf on the original stalk would detach in the wind.
        # Adjacent nodes share exposure but not the same age or orientation.
        phase=petiole[0,0]*8.53+petiole[0,1]*6.25
        vigour=.47*np.sin(phase)+.39*np.cos(phi*3.1+phase*.47)+.14*np.sin(phase*3.208)
        weight=smooth(.018,.304,vigour+.23*age-.17*self.shelter+.029)
        if weight>0.:
            clearance=.0038+.0043*(.5+.5*np.cos(phi*3.7+phase))
            floor=root.height(p[:,:,0],p[:,:,1])
            base=root.height(tip[0],tip[1])+clearance+.0038
            # Keep the natural curled edges. The contact slopes are on the
            # triangulated beach, not the lower-resolution collision shell.
            crown=np.maximum(.0019,clearance+.0038*(1.-s)+.0023*np.sin(np.pi*s)
                             +.76*fold+.67*lateral*twist+.0019*np.sin(9.*s+phi)*s)
            p[:,:,2]+=weight*(floor+crown-p[:,:,2])
            t=np.linspace(0.,1.,len(petiole))
            bed=root.height(*petiole[:,:2].T)
            height=bed+np.interp(t,[0.,1.],[petiole[0,2]-bed[0],base-bed[-1]])
            petiole[:,2]+=weight*(height+.0048*np.sin(t*np.pi)-petiole[:,2])
        flex=1.-.83*weight
        self.cord(petiole,radius,stem_colour,.29*flex)
        # Newly unfurled, smaller leaves are brighter than the tough older
        # inner canopy; exposed stems and the undersides stay less saturated.
        live=np.array([.033,.125,.027])*u(.54,1.32)
        live*=1.+.44*np.clip((.074-length)*15.,0.,.63)
        bronze=np.array([.18,.098,.021])*u(.71,1.27)
        wax=live+(bronze-live)*age**2
        gradient=(.67+.372*s+.063*np.cos(19*s-3*np.abs(q))+.17*abs(q)**5)[:,:,None]
        # A lee of fresher green growth, ochre margins on the older outliers.
        color=gradient*wax*np.array([.88+.09*self.shelter,.50+.75*self.shelter,.68+.41*self.shelter])
        c=np.concatenate((color,(flex*(.29+.59*s*s))[:,:,None]),2)
        uv=np.stack((s,(q*flip+1.)*.5),2)
        idx=int(r.integers(4));uv=(uv*.956+.022+[idx%2,idx//2])*.5
        self.append(p,mesh.grid(*s.shape),uv,c,[1.,age])

    def save(self,d,tag):
        p,tri,uv,c,aux=[np.vstack(a)for a in (self.points,self.faces,self.uv,self.tone,self.aux)]
        return mesh.encode(d/(tag+'.bin'),p,tri,uv=uv,uv1=aux,c=c)


def spread(f,d):
    """A scatter is a connected group, not a row of unrelated models."""
    root=Ground(d);venation(d);rng=np.random.default_rng(17342);u=rng.uniform
    stands=[a for a in f.stands.values()if a['collision'] and (a['mesh'].endswith('Bark') or a['mesh'].startswith('SM_Palmwood'))]
    trunks=cKDTree(np.array([item[:2]for st in stands for item in st['poses']])*.01)
    sheets=[];total=0
    for k,(x,b,width,bearing,count) in enumerate(POCKETS):
        y=float(coast(x)+b);anchor=np.array([x,y,root.height(x,y)])
        shelter=SHELTER[k]
        colony=Patch(anchor,rng,shelter)
        for j in range(count):
            theta=bearing-np.pi*.5+u(-1.23,1.23)
            head=np.array([x,y])+rng.normal(0,[width*.33,.193])
            extent=int(rng.integers(8,19))+(6 if j%5==1 else 0)
            # Keep the tip of a single runner thin, with long gaps and younger leaves.
            pitch=u(.086,.151);turn=u(-.081,.115)
            ang=theta+np.cumsum(rng.normal(turn,.132,extent))
            # Internodes shorten in clustered growth and lengthen at the free
            # end. Adjacent leaves on the same living runner are correlated.
            spur=np.sin(.71*np.arange(extent)+2.21*theta+.31*j)
            steps=np.clip(pitch*rng.uniform(.676,1.246,extent)*(1.+.242*spur),.058,.201)
            xy=head+np.cumsum(np.column_stack((np.cos(ang),np.sin(ang)))*steps[:,None],axis=0)
            dist=xy[:,1]-coast(xy[:,0])
            ok=(dist>4.75)&(trunks.query(xy)[0]>.32)&((abs(xy[:,0])>.71)|(dist>9.02))
            if not ok.all():xy=xy[:np.flatnonzero(~ok)[0]]
            if len(xy)<4:continue
            # Drape each stem onto the bed, dipping through sand at the nodes.
            n=len(xy);at=np.arange((n-1)*4+1)/4.;s=np.arange(n)
            curve=CubicSpline(s,xy,bc_type='natural')(at)
            # Lower nodes pin each stem below grade. The curve has no kinks
            # at the petioles and the free portions arch just above the sand.
            bury=np.sin(at*.634+theta)+.41*np.cos(at*1.35+head[0])
            h=root.height(*curve.T)-.0021+.0046*np.sin(np.pi*at)**2-.0031*bury
            h[[0,-1]]-=.005
            vine=np.column_stack((curve,h));tint=np.array([.123,.102,.039])*u(.66,1.14)
            colony.cord(vine,u(.0021,.0032),tint,0.)
            polarity=1 if rng.random()<.5 else -1
            for i,origin in enumerate(vine[::4]):
                if rng.random()<.19+.26*(i/n)**4:continue
                sign=polarity*(-1)**i
                phi=ang[i]+sign*u(.77,1.99);direction=np.array([np.cos(phi),np.sin(phi),0.]);up=np.array([0.,0.,1.])
                access=np.clip((n-i)/4.,.42,1.0)
                vigour=(.642+.48*shelter)*(.967-.138*spur[i]+.107*np.sin(theta*4.6))
                size=np.clip(access*u(.738,1.152)*vigour,.302,1.36)
                height=.017+u(.048,.137)*size*(.702+.47*shelter)
                age=np.clip(u(.041,.78)-i*.021,0.,1.) if rng.random()>.06 else u(.82,1.)
                if age>.81:height*=.75
                axis=np.linspace(0.,1.,7)[:,None]
                petiole=origin+up*axis*height+direction*axis**1.5*u(.018,.071)
                petiole+=np.array([-direction[1],direction[0],0.])*np.sin(axis*np.pi)*(.013*np.sin(theta+i*1.916))
                colony.blade(petiole,phi+u(-.43,.43),size*u(.058,.109),u(.061,.799),age,sign,
                             root,.00215,np.array([.077,.128,.022]))
                total+=1
                # Short new lateral shoot from occasional older nodes. No
                # flowers in this stand: it is late in the day on open sand.
                if i+2<n and np.cos(i*2.63+theta*2.7)>.866:
                    bud=origin+up*axis*height*.61+direction*axis**2*.031
                    bud+=np.array([-direction[1],direction[0],0.])*axis*.035*sign
                    colony.blade(bud,phi+sign*1.3,size*u(.041,.078),u(.31,.77),age*.26,sign,
                                 root,.00167,tint)
                    total+=1
        if not colony.n:continue
        tag=f'SM_Batatran{k:02}';sheets.append(colony.save(d,tag))
        f.add(tag,*anchor,folder='Plants',trace=True,cull=35.)
    print('Liane batatran',len(sheets),'mats,',total,'individual leaves, vertices/faces',np.sum(sheets,axis=0))


def materials(lib):
    lib.texture('T_Venation','data')
    leaves=block('Coastal runners / pinnate veins',shader('liane'),'Albedo LightThrough Nrm Spec Rough Cavity',
                 TUV='UV',Botany='UV1',Tint='Vertex',Veins='T_Venation')
    wind=block('Soft leaf flex',shader('gust'),'Bend',P='Original',Windage='Alpha',TimeSec='Time',Flex='S:0.66')
    lib.material('M_Batatran',leaves,wind,kind='leaves',instance=True,double=True)
    for k in sorted(lib.d.glob('SM_Batatran*.bin')):lib.mesh(k.stem,'M_Batatran')
