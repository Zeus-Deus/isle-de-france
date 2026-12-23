"""The receiving clock. The branch and header are fixed. The paddle is
built about its axle, the narrow fall and the four pools about their lane.
One lit water graph, independent pool impulses. Coordinates in metres.
"""
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from assets import block
from cistern import Yard,stone,spindle,tube,wrap,fan,rim,tint,BRASS,OXIDE,SLIP,CUT


COPPER=tint(BRASS,2.4)
PALE=(.438,.349,.221,.7)


def head(lib,mouths,jar):
    g=Yard(8803)
    # The roof feed sits on two collars let into the existing piers. Each
    # of the four seats has its own dark bore. Keep the space behind open.
    x=105.989
    tube(g,[(x,-6.482,3.126),(x,-6.482,2.53),(x,-6.482,2.281)],.081,OXIDE,across=(1,0,0))
    tube(g,[(x,-6.55,2.278),(x,-4.455,2.278)],.101,OXIDE,across=(1,0,0))
    for i,y in enumerate((-6.501,-6.367,-5.985,-5.314,-4.536)):
        spindle(g,(x,y,2.278),[(.112,-.023,.62),(.124,-.012,1.),(.124,.013,1.08),(.11,.022,.73)],
                SLIP if i==1 else COPPER,axis=(0,1,0),n=21)
        if i in (0,4):
            stone(g,x-.036,106.413,y-.052,y+.046,2.096,2.204,CUT,.021)
    for j,y in enumerate(mouths):
        tube(g,[(x,y,2.247),(x,y,2.078),(x-.039,y,1.951),(x-.051,y,1.838)],
             [.045,.057,.039,.037],OXIDE,hollow=.025)
        spindle(g,(x-.051,y,1.833),[(.024,0,.37),(.038,0,1.1),(.044,.018,1.),(.038,.03,.87),
                 (.036,.068,.72),(.025,.069,.51)],PALE if j==1 else COPPER,n=27,loop=True)
        for k in range(2 if j==1 else 1):
            spindle(g,(x,y,2.037+.034*k),[(.051,0,.91),(.057,.013,1.1),(.053,.028,.97)],COPPER,n=21)
    # An open, sloping slip under the score. Worn light inside, two
    # staggered saddle pins at the cheek. The upper throat stops just
    # short of the spindle; the lower end turns into the second basin.
    y0,y1=mouths[1],mouths[3]
    # Pinch and tuck the spout over the second pool. From directly above
    # the white lip a straight rectangular channel hides its own lower jet.
    # Leave the back cheek short for the water curling into the receiver.
    for side,tone in ((0,SLIP),(-1,OXIDE),(1,SLIP)):
        sections=[]
        for y in np.linspace(y1+.029,y0+(.057 if side>0 else -.008),49):
            pinch=np.clip((.423-(y-y0))/.266,0.,1.)
            pinch=pinch*pinch*(3.-2.*pinch)
            mid=105.506+.038*pinch;span=.045-.019*pinch
            width=.0052 if side else span
            centre=mid+side*(span-.0045)
            height=.021 if side else .009
            base=-.003 if side else -.013
            uv=rim(width,height,.0027,sides=3)
            sections.append(np.column_stack((centre+uv[:,0],np.full(len(uv),y),
                             1.113+.097*(y-y0)+base+uv[:,1])))
        g.skin(sections,tone,.89+.064*np.sin(np.arange(49)[:,None]*1.3),soft=.63)
    for y in (y0+.279,y1-.104):
        z=1.113+.097*(y-y0)
        tube(g,[(105.501,y,z-.019),(105.592,y,z-.037),(105.766,y,z+.031),(105.802,y,1.307)],
             [.011,.014,.013,.012],COPPER)
        tube(g,[(105.511,y,z-.014),(105.511,y,z-.043)],.014,OXIDE)
    tube(g,[(105.536,y1-.103,1.176),(105.536,y1+.112,1.176)],.009,OXIDE,across=(1,0,0))
    for sign in (-1,1):
        y=y1+sign*.085
        tube(g,[(105.536,y,1.176),(105.641,y,1.167),(105.727,y,1.201),(105.748,y,1.313)],
             [.013,.012,.014,.012],OXIDE)
        spindle(g,(105.536,y,1.176),[(.021,-.012,.81),(.022,.008,.94),(.012,.017,1.04)],
                COPPER,n=16,axis=(0,1,0))
    # A thin read-off staff. Its twin goes to the carrier window, not a
    # celestial clock or a machine centered on the visitor.
    cx,cy=jar
    tube(g,[(cx+.208,cy+.179,.596),(cx+.208,cy+.179,2.277)],.014,OXIDE)
    for j in range(21):
        z=.976+j*.024
        stone(g,cx+.186,cx+.226,cy+.16-(.016 if j%5==0 else .0),cy+.202,z,z+.006,
              PALE if j%5==0 else COPPER,.001,detail=0)
    # Keep the link visible across the low doorway. The lower hinge is
    # set over the wide sill, outside the staff and visitor walks.
    tube(g,[(105.99,-4.546,2.273),(105.99,-4.451,2.255),(105.977,-4.238,2.226),
            (105.966,-3.493,2.209)],.022,COPPER,across=(1,0,0))
    for y in (-3.607,-3.427):
        tube(g,[(105.97,y,1.042),(105.97,y,2.241)],.029,OXIDE)
        for z in (1.052,1.409,2.174):
            spindle(g,(105.97,y,z),[(.037,0,.56),(.048,.019,1.21),(.046,.044,.74),(.029,.053,.68)],SLIP,n=23)
    g.emit(lib,'SM_Clockwork')
    # Turn away from the stream on a real Y axle. Local +X rises as the
    # paddle folds. The axle, not the centre of its bounding box, is zero.
    g=Yard(108)
    for y,Y,h in ((-.061,.061,.003),(-.066,-.057,.011),(.057,.066,.011)):
        stone(g,-.012,.105,y,Y,-.009,h,COPPER,.003,level=True,detail=2)
    for points,*_ in g.parts:points[:,2]+=.51*points[:,0]
    spindle(g,(0.,0.,0.),[(.013,-.073,.74),(.016,-.069,1.),(.016,.065,.97),(.013,.073,.82),
            (.009,.073,.64),(.009,-.073,.46)],OXIDE,axis=(0,1,0),n=22,loop=True)
    g.emit(lib,'SM_Flap')
    g=Yard(209)
    spindle(g,(105.966,-3.521,0.),[(.025,1.41,.4),(.037,1.432,.81),(.045,1.521,.97),(.032,1.587,1.),
            (.029,1.592,.79),(.012,1.616,.91),(.009,2.233,.67)],COPPER,n=26)
    for j in range(4):
        spindle(g,(105.966,-3.521,1.45+.028*j),[(.044,0,.8),(.047,.004,1.04),(.044,.009,.91)],PALE,n=24)
    g.emit(lib,'SM_Reed')


class Run:
    """One mesh of open water. UV: metres run and across. UV1: bead, margin."""
    def __init__(self,seed):
        self.parts=[];self.count=0;self.rng=np.random.default_rng(seed)

    def add(self,p,t,uv,film,churn,bed=0.):
        n=len(p)
        self.parts.append((p,t+self.count,uv,film,np.broadcast_to(churn,(n,)),np.broadcast_to(bed,(n,))));self.count+=n

    def rope(self,nodes,guide,margin=(1.,1.),churn=(0.,0.),sides=14,steps=84,start=0.,ease=0.):
        """Free water: x, y, z, half width, half depth. Continuous, no UV seam."""
        p,major,minor,w,h,arc=sweep(nodes,guide,steps,ease)
        th=np.arange(sides)*2*np.pi/sides
        f=np.linspace(0,1,len(arc))
        ph=self.rng.uniform(0,6,4)
        w=w*(1+.10*f*np.sin(41*arc+ph[0])+.05*np.sin(97*arc+ph[1]));h=h*(1+.13*f*np.sin(53*arc+ph[2]))
        q=p[:,None]+major[:,None]*(np.cos(th)*w[:,None])[...,None]+minor[:,None]*(np.sin(th)*h[:,None])[...,None]
        across=np.cos(th)*w[:,None]
        self.add(q.reshape(-1,3),wrap(len(arc),sides),np.stack([np.repeat(arc[:,None]+start,sides,1),across],2).reshape(-1,2),
                 np.stack([0*across,np.repeat((margin[0]+(margin[1]-margin[0])*f**1.5)[:,None],sides,1)],2).reshape(-1,2),
                 np.repeat(churn[0]+(churn[1]-churn[0])*f**2,sides))

    def beads(self,at,n,spread=.006):
        for i in range(n):
            r=self.rng.uniform(.0009,.0021);a=np.arange(6)*np.pi/3
            ring=np.array([[np.cos(b)*np.sin(c),np.sin(b)*np.sin(c),np.cos(c)] for c in (np.pi/3,2*np.pi/3) for b in a])
            q=np.vstack((ring,[0,0,1.],[0,0,-1.]))*r
            k=np.arange(6);j=(k+1)%6
            t=np.vstack((np.c_[k*0+12,k,j],np.c_[k,k+6,j],np.c_[j,k+6,j+6],np.c_[k*0+13,j+6,k+6]))
            q=q+at+np.r_[self.rng.normal(0,spread,2),0]
            self.add(q,t,q[:,:2]*3,np.tile([(i+.5)/n,1.],(len(q),1)),.1)

    def emit(self,lib,name):
        p,t,uv,film,churn,bed=map(np.concatenate,zip(*self.parts))
        c=np.column_stack((bed,np.tile([.142,.133],(len(p),1)),churn))
        lib.add('SM_'+name,'M_MeterWater',p,t,uv=uv,uv1=film,c=c)


def sweep(nodes,guide,steps,ease=0.):
    a=np.asarray(nodes,float)
    stations=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(a[:,:3],axis=0),axis=1))]
    path=PchipInterpolator(stations,a,axis=0)
    arc=np.unique(np.r_[stations,np.linspace(0,stations[-1],steps)])
    xyz=path(arc);p=xyz[:,:3];w,h=xyz[:,3:].T
    if ease:
        # Open the inside of a tight corner, leaving both mouths in place.
        k=np.exp(-.5*((arc[:,None]-arc)/ease)**2);k/=k.sum(1)[:,None]
        hold=np.clip(np.minimum(arc,arc[-1]-arc)/(2.5*ease),0,1)[:,None]
        p=p+(k@p-p)*hold
    tangent=np.gradient(p,arc,axis=0);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
    minor=np.cross(tangent,guide);minor/=np.maximum(1.e-7,np.linalg.norm(minor,axis=1,keepdims=True))
    return p,np.cross(minor,tangent),minor,w,h,arc


def tray(run):
    """The sheet: off the landing, over one step, across the lip and away.

    Bed heights are the cut slabs of SM_Headworks (1.412 and 1.362). The tally
    pegs stand 15 mm proud and divide it, so never raise the sheet over them.
    """
    # x, bed z, half width, depth, damp margin beyond the water, churn
    rows=np.array([(105.988,1.4121,.010,.0016,.010,.1),(105.982,1.4121,.024,.0030,.014,.25),(105.970,1.4121,.036,.0040,.018,.45),
        (105.952,1.4121,.045,.0042,.020,.8),(105.936,1.4121,.049,.0042,.021,1.),(105.915,1.4121,.050,.0046,.022,.75),
        (105.885,1.4121,.046,.0052,.024,.22),(105.850,1.4121,.045,.0050,.023,.06),(105.832,1.4121,.046,.0044,.020,.04),
        (105.820,1.4075,.047,.0036,.016,.08),(105.811,1.3930,.047,.0032,.014,.22),(105.801,1.3730,.049,.0040,.012,.55),
        (105.787,1.3622,.054,.0060,.022,.6),(105.760,1.3622,.056,.0062,.024,.4),(105.715,1.3622,.052,.0058,.026,.12),
        (105.675,1.3622,.047,.0054,.024,.05),(105.656,1.3622,.045,.0046,.016,.05),(105.646,1.3595,.044,.0040,.006,.06),
        (105.634,1.3490,.043,.0036,.001,.08),(105.620,1.3270,.041,.0034,.001,.10),(105.607,1.2880,.036,.0036,.001,.13),
        (105.598,1.2420,.031,.0042,.001,.18)])
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(rows[:,:2],axis=0).T))]
    arc=np.unique(np.r_[s,np.linspace(0,s[-1],150)])
    x,z,w,h,m,churn=PchipInterpolator(s,rows,axis=0)(arc).T
    slope=np.gradient(np.stack([x,z],1),arc,axis=0);slope/=np.linalg.norm(slope,axis=1,keepdims=True)
    up=np.stack([slope[:,1],-slope[:,0]],1)                    # out of the bed
    f=np.r_[np.linspace(-2,-1,5)[:-1],np.linspace(-1,1,33),np.linspace(1,2,5)[1:]]
    ph=np.random.default_rng(5).uniform(0,6,8)
    pts=[];uv=[];film=[];ch=[]
    for i,v in enumerate(f):
        side=0 if v<0 else 4
        wob=1+.07*np.sin(37*arc+ph[side])+.045*np.sin(83*arc+ph[side+1])+.02*np.sin(190*arc+ph[side+2])
        inner=np.minimum(abs(v),1.);outer=np.maximum(abs(v)-1.,0.)
        y=np.sign(v)*(w*wob*inner+m*(1+.35*np.sin(61*arc+ph[side+3]))*outer)
        r=np.hypot(x-105.936,y)
        # Thin inside the jump, a raised ring where it slows, then level.
        jump=1-.72*np.exp(-(r/.021)**4)+.55*np.exp(-((r-.030)/.0065)**2)
        depth=h*jump*np.sqrt(np.maximum(0,1-inner**4))*(1+.03*np.sin(.9*y/.05+9*arc))+.0004*(1-outer)
        pts.append(np.stack([x+up[:,0]*depth,y,z+up[:,1]*depth],1))
        uv.append(np.stack([arc,y],1));ch.append(churn*(1-outer))
        film.append(np.stack([0*arc,np.full(len(arc),(1-abs(v)) if abs(v)<=1 else -outer)],1))
    P=np.stack(pts,1);n,k=P.shape[:2]
    i,j=np.meshgrid(np.arange(n-1),np.arange(k-1),indexing='ij');a=(i*k+j).ravel()
    t=np.vstack((np.c_[a,a+1,a+k],np.c_[a+1,a+k+1,a+k]))
    e=P.reshape(-1,3)[t[len(t)//4]]
    if np.cross(e[1]-e[0],e[2]-e[0])@[0,0,1]<0:t=t[:,::-1]
    run.add(P.reshape(-1,3),t,np.stack(uv,1).reshape(-1,2),np.stack(film,1).reshape(-1,2),np.stack(ch,1).ravel(),
            np.repeat(np.clip((x-105.638)/.012,0,1)[:,None],k,1).ravel())
    return arc[-1]


def stream(lib):
    # The pools are deep and dark; the fall between them is neither.
    shader=(Path(__file__).parent/'shaders'/'run_water.hlsl').read_text(encoding='ascii')
    beads=(Path(__file__).parent/'shaders'/'run_beads.hlsl').read_text(encoding='ascii')
    lib.material('M_RunWater',block('Clear fall / torn at the foot',shader,
        'Albedo Nrm Rough Spec Alpha Transmit Coverage Parallax',Point='Original',Clock='Time',
        Station='V:-544,-785,-12.5',Pores='T_Patch',Side='S:0',Seat='UV',Film='UV1',Churn='Alpha',Bed='Vertex'),
        block('Beads off the landing',beads,'Bend',Clock='Time',Film='UV1'),kind='silver')
    shader=(Path(__file__).parent/'shaders'/'meter_water.hlsl').read_text(encoding='ascii')
    lib.material('M_MeterWater',block('Delivery and wake / the low branch',shader,
        'Albedo Nrm Rough Spec Cover',Point='Original',Seat='UV',Tag='Alpha',Clock='Time',
        Station='V:-544,-785,-12.5',Pores='T_Patch',Strike='S:0',Sink='S:0'),mask=True)


def water(lib,mouths,jar):
    stream(lib)
    run=Run(913)
    run.rope([(105.938,0.,1.848,.0165,.0165),(105.938,0.,1.79,.0148,.0148),(105.9375,0.,1.66,.0117,.0117),
        (105.937,0.,1.52,.0099,.0099),(105.936,0.,1.44,.0092,.0092),(105.936,0.,1.4135,.0125,.0125)],(0.,1.,0.),(1.,1.),(0.,.35))
    end=tray(run);run.beads((105.936,0.,1.415),34);run.beads((105.790,0.,1.366),14,.018)
    run.emit(lib,'Chute')
    # The sheet draws in as it falls, sheds a thread at each corner of the
    # lip and is mostly rags by the time it meets the pool.
    run=Run(914)
    run.rope([(105.598,0.,1.2445,.030,.0042),(105.594,0.,1.15,.021,.0050),(105.590,0.,1.02,.0145,.0060),
        (105.587,0.,.90,.0115,.0066),(105.584,0.,.712,.0095,.0068)],(0.,1.,0.),(.95,.34),(.16,.85),start=end)
    for side in (-1,1):
        run.rope([(105.600,side*.0265,1.2445,.0042,.0034),(105.597,side*.0245,1.13,.0026,.0025),(105.594,side*.0170,.96,.0020,.0020),
            (105.588,side*.0100,.712,.0016,.0016)],(0.,1.,0.),(.9,.42),(.1,.5),8,60,start=end)
    run.beads((105.585,0.,.722),26,.010)
    run.emit(lib,'Runout')
    # The first short drop feeds the inclined spoon. Lay a second sweep
    # around the corner where the direction of the run changes by 90 deg.
    y=mouths[3];b=mouths[1]
    run=Run(915);run.rope([(105.596,y,1.255,.012,.014),(105.595,y,1.232,.013,.019),
        (105.574,y-.004,1.211,.019,.021),(105.527,y-.012,1.188,.016,.013),
        (105.502,y-.029,1.181,.019,.008),(105.501,y-.108,1.172,.028,.008),
        (105.506,b+.428,1.155,.028,.008),(105.525,b+.29,1.141,.021,.009),
        (105.544,b+.155,1.128,.014,.011),(105.544,b+.073,1.12,.014,.011),
        (105.546,b+.031,1.116,.014,.012),(105.564,b+.009,1.112,.014,.012),
        (105.576,b-.003,1.093,.014,.013),
        (105.578,b-.005,1.057,.012,.015),(105.585,b-.007,.996,.011,.014),
        (105.594,b-.013,.878,.009,.013),(105.598,b-.022,.709,.008,.011)],(1.,0.,0.),(1.,.5),(.08,.7),steps=150,ease=.016)
    run.beads((105.597,b-.02,.722),18,.008);run.emit(lib,'Filch')
    # One instance per receiver. UV origin under the point of impact, not
    # at the middle of the race. Only the vessel taking the fall should stir.
    outline=rim(.203,.149,.019,sides=5,nx=7,ny=6);n=len(outline)
    p=np.vstack((outline*.93,outline,[0.,0.]))
    t=np.vstack((wrap(2,n)[:,::-1],fan(n,2*n)))
    q=np.column_stack((p+[105.752,0.],np.r_[np.zeros(n),np.full(n,.002),0.]))
    lib.add('SM_Sump','M_MeterWater',q,t,uv=p+[.14,0.],c=np.tile([.047,.096,.088,.78],(len(p),1)))
    a=np.arange(84)*np.pi/42
    p=np.vstack((np.stack((np.cos(a),np.sin(a)),1)*.219,[0.,0.]))
    pos=np.column_stack((p+jar,np.full(len(p),1.032)))
    lib.add('SM_GaugePond','M_MeterWater',pos,fan(84,84),uv=p,c=np.tile([.039,.091,.077,.59],(len(p),1)))


def build(lib,mouths,jar):
    head(lib,mouths,jar)
    water(lib,mouths,jar)
