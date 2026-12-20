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


def jet(lib,name,nodes,guide):
    # Arc-length stations, not a string of separate cylinders. Keep the
    # wider/shallower cross-section in a chute and tighten it in free fall.
    a=np.asarray(nodes)
    stations=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(a[:,:3],axis=0),axis=1))]
    path=PchipInterpolator(stations,a,axis=0)
    arc=np.unique(np.r_[stations,np.linspace(0,stations[-1],84)])
    xyz=path(arc);p=xyz[:,:3];w,h=xyz[:,3:].T
    tangent=np.gradient(p,axis=0);tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
    minor=np.cross(tangent,guide);minor/=np.maximum(1.e-7,np.linalg.norm(minor,axis=1,keepdims=True))
    major=np.cross(minor,tangent)
    theta=np.arange(16)*np.pi/8
    rings=p[:,None,:]+major[:,None,:]*(np.cos(theta)*w[:,None])[:,:,None]+minor[:,None,:]*(np.sin(theta)*h[:,None])[:,:,None]
    g=Yard(913);g.skin(rings,(.077,.142,.133,.97),.91+.079*np.cos(arc[:,None]*64.+theta*2.7),soft=.92)
    g.emit(lib,'SM_'+name,'M_MeterWater')


def water(lib,mouths,jar):
    shader=(Path(__file__).parent/'shaders'/'meter_water.hlsl').read_text(encoding='ascii')
    lib.material('M_MeterWater',block('Delivery and wake / the low branch',shader,
        'Albedo Nrm Rough Spec Cover',Point='Original',Seat='UV',Tag='Alpha',Clock='Time',
        Station='V:-544,-785,-12.5',Pores='T_Patch',Strike='S:0',Sink='S:0'),mask=True)
    jet(lib,'Chute',[(105.938,0.,1.848,.018,.018),(105.938,0.,1.77,.017,.017),
        (105.935,0.,1.52,.012,.012),(105.932,0.,1.451,.013,.012),(105.914,0.,1.431,.032,.011),
        (105.832,0.,1.424,.049,.011),(105.79,0.,1.415,.046,.01),(105.745,0.,1.384,.049,.014),
        (105.662,0.,1.384,.05,.009),(105.617,0.,1.381,.044,.009),(105.596,0.,1.349,.038,.007),
        (105.594,0.,1.292,.036,.006),(105.596,0.,1.242,.032,.005)],(0.,1.,0.))
    jet(lib,'Runout',[(105.596,0.,1.246,.032,.005),(105.596,0.,1.162,.029,.005),
        (105.603,0.,1.02,.024,.004),(105.608,0.,.926,.023,.004),(105.619,0.,.716,.019,.004)],(0.,1.,0.))
    # The first short drop feeds the inclined spoon. Lay a second sweep
    # around the corner where the direction of the run changes by 90 deg.
    y=mouths[3];b=mouths[1]
    jet(lib,'Filch',[(105.596,y,1.255,.012,.014),(105.595,y,1.232,.013,.019),
        (105.574,y-.004,1.211,.019,.021),(105.527,y-.012,1.188,.02,.017),
        (105.502,y-.029,1.181,.026,.008),(105.501,y-.108,1.172,.028,.008),
        (105.506,b+.428,1.155,.028,.008),(105.525,b+.29,1.141,.021,.009),
        (105.544,b+.155,1.128,.014,.011),(105.544,b+.073,1.12,.014,.011),
        (105.546,b+.031,1.116,.014,.012),(105.564,b+.009,1.112,.014,.012),
        (105.576,b-.003,1.093,.014,.013),
        (105.578,b-.005,1.057,.012,.015),(105.585,b-.007,.996,.011,.014),
        (105.594,b-.013,.878,.009,.013),(105.598,b-.022,.709,.008,.011)],(1.,0.,0.))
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
