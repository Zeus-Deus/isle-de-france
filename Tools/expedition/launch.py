"""An open survey launch, in metres. +X forward, +Y starboard, water at Z=0.

The shell, cockpit and stationary outfit share a datum. Joint meshes have
local geometry about their own mounting points; see MOUNTS for placement.
Uses the expedition hardware finish (tripod.metals).
"""
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from assets import Assets, block, mesh
from hardware import Kit, basis, srgb


# Paint, elastomer and old hardware. Colour in sRGB; roughness in alpha,
# metallic fraction and exposure to salt in UV1.
GEL = ('d7d4be', .48, .02, .38)
BONE = ('e1ddc8', .43, .03, .31)
LINER = ('b5b5a2', .62, .01, .49)
INK = ('192424', .59, .05, .29)
TYRE = ('333936', .71, .03, .53)
BLUE = ('336975', .53, .07, .45)
SEA = ('497e82', .55, .07, .51)
RED = ('be5329', .54, .06, .44)
HONEY = ('d99838', .53, .05, .41)
STEEL = ('acb4b1', .36, .76, .35)
CAST = ('727e7d', .46, .71, .44)
BRASS = ('b59a60', .46, .65, .49)
SLATE = ('354546', .44, .45, .34)
WEB = ('485347', .75, .01, .96)
X, Y, Z = np.eye(3)
# Construction stations are measured from a mould datum. Shift finished
# parts aft-relative so the world pivot lies over the submerged centroid.
DATUM = .50*X
DECK = .165
WHEEL_AXIS = np.array([-.88294759,0.,.46947156])
WHEEL_UP = np.cross(Y,WHEEL_AXIS)
WHEEL = np.array([-.016,.292,1.132])
LEVER = np.array([.13,.628,1.02])
# Construction stations; all MOUNTS are absolute in the launch frame,
# including Screw. Parent Screw to Motor at SCREW - KINGPIN, not SCREW.
GAUGES = ((.231,-.101,.055,BONE), (.234,.017,.035,INK), (.234,.116,.035,BONE))
BINNACLE = np.array([.466,.278,1.356])
KINGPIN = np.array([-2.403,0.,.42])
SCREW = np.array([-2.904,0.,-.415])
HINGE = np.array([-1.02,-1.255,.115])


def dial_centre(height, lateral):
    return WHEEL-.216*WHEEL_AXIS+.021*WHEEL_AXIS+height*WHEEL_UP+lateral*Y


MOUNTS = {'SM_LaunchWheel': tuple(WHEEL+DATUM),
          'SM_LaunchThrottle': tuple(LEVER+DATUM),
          'SM_LaunchCase': (1.745,-.394,DECK),
          'SM_LaunchLift': tuple(HINGE+DATUM),
          'SM_LaunchMotor': tuple(KINGPIN+DATUM),
          'SM_LaunchScrew': tuple(SCREW+DATUM),
          'SM_LaunchCompass': tuple(BINNACLE+.061*Z+DATUM)}
MOUNTS.update({f'SM_LaunchNeedle{i}': tuple(dial_centre(h,y)+.0175*WHEEL_AXIS+DATUM)
               for i,(h,y,_,_) in enumerate(GAUGES)})


def mix(a, b, t):
    return a + (b-a)*t


def sat(t):
    return np.clip(t, 0., 1.)


def mottle(x, y):
    """Two-dimensional value noise; adjust scales independently for runs."""
    def rnd(a, b):
        return np.mod(np.sin(a*43.93+b*78.23+34.8)*12114.32, 1.)
    a, b = np.floor(x), np.floor(y)
    u, v = x-a, y-b
    return mix(mix(rnd(a,b),rnd(a+1,b),u),mix(rnd(a,b+1),rnd(a+1,b+1),u),v)


class Yard(Kit):
    """Small filleted stock and coloured lofts with independent hard edges."""
    def panel(self, x, y, z, col, sign=1, stain=None, uv=None):
        p = np.stack(np.broadcast_arrays(x,y,z),-1)
        t = mesh.grid(*p.shape[:2])
        if sign < 0:
            t = t[:,[0,2,1]]
        if uv is None:
            uv = np.stack([p[...,0]+p[...,1]*.37,p[...,2]+p[...,1]*.72],-1)*1.6
        self.add(p,t,col,uv)
        if stain is not None:
            c = self.parts[-1][-1]
            stain(*np.moveaxis(p,2,0),c.reshape(*p.shape[:2],4))

    def box(self, o, d, r, col, turn=None, N=3):
        super().box(o,d,r,col,turn,N)

    def shaft(self, a, b, r, col, end=None, n=16, grip=0):
        # Machined ends: discs rather than very small annuli. Keep the cap
        # normals independent from those of the rolled perimeter.
        a, b = np.asarray(a), np.asarray(b)
        d = np.linalg.norm(b-a)
        s = r if end is None else end
        f = min(.21*d,.15*r,.15*s)
        self.lathe(a,b-a,[(0,r-f),(.38*f,r-.17*f),(f,r),
                          (d-f,s),(d-.38*f,s-.17*f),(d,s-f)],col,n,grip)
        p = self.parts[-1][0].reshape(-1,n+1,3)
        k = np.arange(n)
        fan = np.c_[k*0,k+1,(k+1)%n+1]
        for o,ring,tri in [(a,p[0],fan[:,[0,2,1]]),(b,p[-1],fan)]:
            v = np.vstack([o,ring[:-1]])
            self.add(v,tri,col,(v-o)@basis(b-a)[:2].T*8)

    def mould(self, rows, col, n=5, stain=None, lids=(False,True)):
        """Horizontal sections: z, aft, forward, centre y, half beam, radius."""
        loops = []
        for z,lo,hi,y,b,r in rows:
            ring = []
            for i,(cx,cy) in enumerate([(hi-r,y+b-r),(lo+r,y+b-r),
                                         (lo+r,y-b+r),(hi-r,y-b+r)]):
                ang = np.linspace(i,i+1,n)*np.pi*.5
                ring.extend(zip(cx+r*np.cos(ang),cy+r*np.sin(ang),ang*0+z))
            loops.append(ring+[ring[0]])
        p = np.array(loops)
        u = np.cumsum(np.linalg.norm(np.diff(p[len(rows)//2],axis=0),axis=-1))
        uv = np.stack(np.broadcast_arrays(np.r_[0,u],p[...,2]),-1)*3
        self.panel(*np.moveaxis(p,2,0),col,-1,stain,uv)
        j = np.arange(n*4)
        fan = np.c_[j*0,j+1,(j+1)%(n*4)+1]
        for cover,edge,t in [(lids[0],p[0,:-1],fan[:,[0,2,1]]),(lids[1],p[-1,:-1],fan)]:
            if cover:
                pts = np.vstack([np.mean(edge,axis=0),edge])
                self.add(pts,t,col,pts[:,:2]*3)

    def bolt(self, o, axis=Z, r=.007, col=STEEL):
        self.shaft(o-.12*r*axis,o+.37*r*axis,r,CAST,n=12)
        self.shaft(o+.28*r*axis,o+.78*r*axis,r*.71,col,n=6)

    def ring(self, o, axis, radius, wire, col, seg=40, sides=10):
        u,v = np.meshgrid(np.linspace(0,2*np.pi,seg+1),
                          np.linspace(0,2*np.pi,sides+1),indexing='ij')
        r = radius+wire*np.cos(v)
        p = np.stack([r*np.cos(u),r*np.sin(u),wire*np.sin(v)],-1)@basis(axis)+o
        self.panel(*np.moveaxis(p,2,0),col,uv=np.stack([u*radius,v*wire],-1)*5)


# Station, half breadth at sheer, sheer, chine elevation, keel, chine ratio.
# Amidships carry the beam, then the chine runs out into a raking stem.
LINES = PchipInterpolator(
    [-2.25, -1.6, -.55, .35, 1.1, 1.7, 2.25, 2.72, 3.04, 3.21],
    [[.905,.620,-.039,-.218,.900], [.958,.619,-.040,-.227,.897],
     [1.01,.625,-.035,-.229,.881], [1.025,.645,-.018,-.217,.846],
     [.974,.694,.019,-.183,.791], [.857,.751,.079,-.121,.725],
     [.662,.826,.165,.002,.633], [.411,.894,.314,.193,.551],
     [.180,.939,.487,.426,.495], [.036,.960,.664,.637,.455]])


def lines(x):
    return np.moveaxis(LINES(x),-1,0)


def lining(x, z):
    w,h,ch,_,q = lines(x)
    t = sat((z-ch)/(h-ch))
    return w*np.minimum(.811,mix(q,1.,t*(1.28-.28*t))-.052)


def cockpit(x):
    return lining(x,DECK)


def age(x, y, z, c):
    a = mottle(x*6+y*4,z*13)
    b = mottle(x*57+y*21,z*5)
    grains = mottle(x*96+y*92,z*112)
    c[...,:3] *= (.88+.13*a+.09*grains-.094*sat((b-.65)*4))[:,:,None]
    # Abraded paint above the copper green tidemark and tea stains below it.
    wet = sat((.073-z+.046*(a-.5)+.028*(grains-.5))*15)
    c[...,:3] = mix(c[...,:3],srgb('525b41'),(.62*wet*(.4+b*.5))[:,:,None])
    runs = sat((mottle(x*39+y*7,z*2)-.76)*6)*sat((z-.14)*3)
    c[...,:3] = mix(c[...,:3],srgb('986235'),(.16*runs)[:,:,None])
    if np.max(abs(y))>.8:
        # Bleached above static trim, thin patchy bands at the old waterline.
        tidemark = sat(1.-abs(z-.058+.013*(a-.5)+.011*(grains-.5))*31)
        fade = sat((z-.37)*3)*(.5+.5*a)*sat(.55-.48*y)
        wear = np.exp(-((x+.99)/.48)**2)+np.exp(-((x-.086)/.19)**2)
        c[...,:3] = mix(c[...,:3],srgb('6c6745'),(.44*tidemark)[:,:,None])
        c[...,:3] = mix(c[...,:3],srgb('c9bf9f'),(fade*(.085+.13*wear))[:,:,None])
    c[...,3] += .10*(b-.5)-.12*wet


def scuff(x, y, z, c):
    a = mottle(x*6+y*3,y*8+z*13)
    b = mottle(x*81+z*75,y*77+z*9)
    edges = sat((.26-z)*10)+sat((abs(y)-.61)*6)
    c[...,:3] *= (.89+.14*a+.09*b-.096*edges)[:,:,None]
    c[...,:3] = mix(c[...,:3],srgb('8b6a48'),(.2*sat((a+b-1.28)*3))[:,:,None])


def shell(k):
    x = np.linspace(-2.25,3.21,281)[:,None]
    w,h,ch,ke,q = lines(x)
    for side in (-1,1):
        # Fair bottom with hard chine and a slab keel, not a hollow underside.
        t = np.linspace(0,1,16)[None,:]
        k.panel(x,side*w*q*t,mix(ke,ch,t*(1.17-.17*t)),
                ('303f41',.52,.1,.51),-side,age)
        # True paint boundaries on the same ruled surface. Upper strakes
        # follow sheer rather than the horizontal waterline.
        def breadth(u):
            return w*mix(q,1.,u*(1.28-.28*u))
        for lo,hi,col,n in [(0,.13,SLATE,6),(.13,.21,BLUE,5),(.21,.656,GEL,19),
                             (.656,.672,RED,2),(.672,.70,BONE,2),(.70,.877,SEA,12),
                             (.877,.907,BLUE,2),(.907,1,GEL,5)]:
            u = np.linspace(lo,hi,n)[None,:]
            k.panel(x,side*breadth(u),mix(ch,h,u),col,-side,age)
        # Solid rounded washboard with recessed wear strip and inner return.
        profile = [(1.,0),(.996,.014),(.981,.023),(.961,.025),(.897,.025),
                   (.878,.022),(.866,.013),(.864,-.004)]
        a,b = np.array(profile).T
        k.panel(x,side*w*a,h+b,BONE,-side,scuff)
        for inset,drop,rad,pig in [(.002,-.026,.028,TYRE),(.027,-.024,.005,CAST),
                                    (-.135,-.004,.011,GEL)]:
            path = np.c_[x,side*(w+(inset*w if inset<0 else inset*np.minimum(1,w/.3))),h+drop]
            k.cord(path,rad,pig,n=14,s=1)
        for l,r,z in [(-2.25,1.7,DECK),(1.7,3.21,.547)]:
            a = np.linspace(l,r,1+int((r-l)*48))[:,None]
            b,d,*_ = lines(a)
            t = np.linspace(0,1,20)[None,:]
            z = z+.29*sat((a-2.85)/.36)
            bottom = lining(a,z)
            k.panel(a,side*mix(b*.864,bottom,t),mix(d-.004,z,t),GEL,-side,scuff)
            if side==1:
                y = bottom*np.linspace(-1,1,65)[None,:]
                k.panel(a,y,z,LINER,1,sole,uv=np.stack(np.broadcast_arrays(a,y),-1)*2)
    # End faces of the laminate. Close chine to chine with a single grid.
    for pos,sign in [(-2.25,-1),(3.21,1)]:
        w,h,ch,ke,q = lines(pos)
        u = np.linspace(-1,1,49)[:,None]
        t = np.linspace(0,1,9)[None,:]
        z = mix(ke,ch,abs(u)*(1.17-.17*abs(u)))
        # First row spans the bottom to a common line above the chine;
        # subsequent rows follow the same flare as the sides.
        f = .13
        k.panel(pos,w*u*mix(q,mix(q,1.,f*(1.28-.28*f)),t),mix(z,mix(ch,h,f),t),SLATE,sign,age)
        t = np.linspace(f,1,25)[None,:]
        k.panel(pos,w*u*mix(q,1.,t*(1.28-.28*t)),mix(ch,h,t),GEL,sign,age)
    k.box((-2.208,0,.40),(.092,1.62,.49),.021,GEL)
    k.box((-2.204,0,.637),(.104,1.63,.028),.012,BONE)
    # Match the forward bulkhead to the tapered liner on both sides.
    a = np.linspace(-1,1,44)[:,None]
    t = np.linspace(0,1,21)[None,:]
    w,h,*_ = lines(1.7)
    edge = mix(cockpit(1.7),w*.864,(.547-DECK)/(h-.004-DECK))
    k.panel(1.7,a*mix(cockpit(1.7),edge,t),mix(DECK,.547,t),GEL,-1,scuff)
    k.box((1.705,0,.543),(.036,1.391,.022),.010,BONE)
    # Close the stem, with a folded narrow forepeak rising above the tray.
    w,h,*_ = lines(3.21)
    k.panel(3.207,a*mix(lining(3.21,.837),w*.864,t),mix(.837,h+.02,t),GEL,-1)
    k.box((3.196,0,.965),(.045,.078,.042),.012,GEL)
    # A triangular breast hook over the narrow point. Turn down the aft
    # edge so that oblique views from the tray see a moulded lip.
    a = np.linspace(2.927,3.21,21)[:,None]
    w,h,*_ = lines(a)
    t = np.linspace(-1,1,19)[None,:]
    k.panel(a,.902*w*t,h+.029+.006*(1.-t*t),BONE,1,scuff)
    k.panel(a,.902*w*t,h+.006,GEL,-1,scuff)
    edge = np.linspace(.006,.029,5)[None,:]
    for side in (-1,1):
        k.panel(a,.902*side*w,h+edge,GEL,-side)
    t = t.T
    k.panel(a[0],.902*w[0]*t,h[0]+edge+.006*(1.-t*t)*(edge-.006)/.023,GEL,-1)
    for x0,y0 in [(2.97,-.142),(2.97,.142),(3.113,0.)]:
        k.bolt(np.array([x0,y0,lines(x0)[1]+(.034 if not y0 else .03)]),r=.007)
    a = np.linspace(-2.25,3.18,89)[:,None]
    k.cord(np.c_[a,a*0,lines(a)[3]],.021,SLATE,n=14,s=2)



def controls(lib):
    # Dished, five-spoke helm. Rotation axis passes through local origin.
    a,u = WHEEL_AXIS,WHEEL_UP
    k = Yard()
    k.ring((0,0,0),a,.166,.0145,TYRE,96,16)
    k.ring(-.012*a,a,.166,.0037,CAST,88)
    k.shaft(-.063*a,.004*a,.046,STEEL,.039,n=44)
    k.shaft(.003*a,.009*a,.035,INK,n=40)
    k.ring(.008*a,a,.032,.0015,BRASS)
    k.shaft(.008*a,.012*a,.024,SLATE,n=32)
    for angle in np.linspace(0,np.pi*2,5,endpoint=False)+np.pi/5:
        v = np.cos(angle)*u+np.sin(angle)*Y
        k.shaft(.037*v-.042*a,.166*v,.011,STEEL,.008,n=15)
        k.shaft(.134*v-.0105*a,.163*v,.0124,INK,.015)
        k.bolt(.028*v+.009*a,a,.0036)
    # Worn whipping on the rim marks midships, not a floating indicator.
    for i in range(-4,5):
        t = i*.0208
        v = u*np.cos(t)+Y*np.sin(t)
        k.ring(.166*v,np.cross(a,v),.015,.00195,HONEY if abs(i)<4 else INK,20,7)
    k.write(lib,'SM_LaunchWheel')

    k = Yard()
    k.shaft(-.014*Y,.015*Y,.036,STEEL,n=28)
    k.shaft(.014*Y,.021*Y,.027,SLATE,n=22)
    k.bolt(.021*Y,Y,.013)
    handle = np.array([.02,.010,.161])
    k.shaft(.020*Z,handle,.017,CAST,.012,n=20)
    k.shaft(handle-.038*Y,handle+.060*Y,.028,TYRE,n=28)
    for i in range(7):
        k.ring(handle+Y*(.013*i-.029),Y,.0275,.0022,INK,24,7)
    k.shaft(handle+.06*Y,handle+.065*Y,.016,RED,n=24)
    k.write(lib,'SM_LaunchThrottle')


def gauge(k, centre, radius, face):
    a,u = WHEEL_AXIS,WHEEL_UP
    k.shaft(centre-.013*a,centre+.008*a,radius*1.14,INK,n=36)
    k.shaft(centre+.007*a,centre+.012*a,radius,face,n=40)
    k.ring(centre+.012*a,a,radius*1.02,.0038,STEEL,44)
    # Hand laid luminous-paint style ticks, unlit pigment only.
    o = centre+.0127*a
    for i,t in enumerate(np.linspace(-2.2,2.2,25)):
        v = np.cos(t)*u+np.sin(t)*Y
        tint = RED if i>20 else (INK if face==BONE else BONE)
        k.shaft(o+radius*(.68 if i%4==0 else .79)*v,o+radius*.9*v,
                .00118 if i%4==0 else .00065,tint,n=6)
    k.shaft(centre+.011*a,centre+.01485*a,.0047,BRASS,n=18)


def instruments(lib):
    # +WHEEL_AXIS turns the up-pointing hand towards +Y. Match the
    # engraved scale (-2.2 .. +2.2 radians), not a full-circle dial.
    a,u = WHEEL_AXIS,WHEEL_UP
    vermilion = ('df4723',.44,.04,.32)
    for i,(_,_,r,face) in enumerate(GAUGES):
        k = Yard()
        k.shaft(-.21*r*u,.82*r*u,.0024,vermilion,.00112,n=12)
        k.shaft(-.24*r*u,-.15*r*u,.00265,BONE if face==INK else INK,n=10)
        k.shaft(-.00245*a,.0025*a,.0053,INK,n=24)
        k.shaft(.0023*a,.0035*a,.00395,BRASS,n=20)
        k.shaft(.0034*a,.00395*a,.0015,SLATE,n=12)
        k.write(lib,f'SM_LaunchNeedle{i}')

    # A rotating card, not a second sighting line. Red lance is north
    # (+X at rest); short bone feathers distinguish the other three points.
    k = Yard()
    k.shaft(0*Z,.003*Z,.053,INK,n=64)
    k.ring(.003*Z,Z,.034,.0008,BRASS,52,7)
    for i in range(32):
        v = np.cos(i*np.pi/16)*X+np.sin(i*np.pi/16)*Y
        tint = vermilion if i==0 else BONE
        k.shaft(.0034*Z+(.037 if i%2==0 else .044)*v,.0034*Z+.050*v,
                .0016 if i%4==0 else .00088,tint,n=8)
        if i%8==0:
            side = np.cross(Z,v)
            tip = (.040 if i==0 else .030)*v
            width = .0048 if i==0 else .003
            k.shaft(.0055*Z+.003*v,.004*Z+tip,width,tint,.0009,n=12)
            for sign in (-1,1):
                k.shaft(.004*Z+.52*tip+.005*sign*side,.004*Z+tip,.00155,tint,.001,n=8)
    k.shaft(.0028*Z,.008*Z,.0057,BRASS,.004,n=18)
    k.write(lib,'SM_LaunchCompass')


def console(k):
    # Narrow pedestal flaring out into a raked binnacle. A relief around
    # the foot and the dark removable fascia catch light at different angles.
    def loft(rows,col,base=False):
        k.mould([(z,x,f,.30,w,r) for z,x,f,w,r in rows],col,8,scuff,(base,True))
    loft([(.164,.066,.788,.303,.066),(.182,.066,.788,.303,.066),
          (.20,.082,.772,.285,.063),(.204,.097,.76,.275,.055)],LINER)
    loft([(.197,.096,.76,.273,.055),(.237,.103,.75,.263,.054),
          (.48,.127,.74,.253,.057),(.69,.141,.724,.249,.056),
          (.757,.137,.716,.258,.06),(.819,.091,.715,.277,.065),
          (.862,.089,.709,.279,.065),(.895,.110,.705,.28,.063),
          (1.289,.3195,.659,.28,.053),(1.33,.342,.644,.276,.047),
          (1.354,.369,.619,.264,.041),(1.362,.395,.593,.247,.037)],GEL)
    for y in (.009,.591):
        for x in (.189,.68):
            k.bolt(np.array([x,y,.191]),r=.011)
    a,u = WHEEL_AXIS,WHEEL_UP
    # Panel centre at wheel axis intersection with moulded face.
    o = WHEEL-.216*a
    k.box(o+.011*a+.11*u,(.019,.442,.421),.008,SLATE,(0,28,0),4)
    for y in (-.201,.201):
        for z in (-.083,.300):
            k.bolt(o+.0205*a+y*Y+z*u,a,.005)
    k.shaft(o,o+.067*a,.079,TYRE,.063,n=38)
    k.shaft(o+.064*a,o+.147*a,.055,CAST,.041,n=28)
    k.shaft(o+.145*a,o+.157*a,.048,INK,n=28)
    for i in range(3):
        k.ring(o+(.048+.014*i)*a,a,.068-i*.008,.0037,INK,32)
    for h,y,r,face in GAUGES:
        gauge(k,dial_centre(h,y),r,face)
    for i in range(4):
        key = o+.025*a+.143*Y+u*(.064-.043*i)
        k.box(key,(.014,.054,.034),.004,INK,(0,28,0),2)
        k.box(key+.008*a,(.015,.044,.023),.004,RED if not i else CAST,(0,36,0),2)
        k.shaft(key+.011*a-.013*Y,key+.017*a-.013*Y,.002,BONE,n=8)
    # Compass hood and sighting line sit below the grab rail.
    c = BINNACLE
    k.shaft(c,c+.026*Z,.079,INK,.072,n=38)
    k.shaft(c+.024*Z,c+.060*Z,.072,SLATE,.057,n=40)
    k.ring(c+.057*Z,Z,.055,.003,STEEL)
    k.shaft(c+.059*Z,c+.0607*Z,.011,CAST,n=24)
    k.box(c+.059*X+.0595*Z,(.008,.009,.014),.002,INK)
    k.box(c+.059*X+.0665*Z,(.007,.003,.0015),.0005,HONEY,N=2)
    # Protective hoop, attached to return cheeks rather than floating.
    for sign in (-1,1):
        y = .30+sign*.299
        k.box((.49,y,1.23),(.123,.047,.119),.014,CAST)
        k.shaft((.49,y,1.277),(.49,y,1.327),.024,TYRE)
        for x in (.454,.526):
            k.bolt(np.array([x,y+sign*.023,1.209]),sign*Y)
        k.cord([(.49,y,1.3),(.49,y,1.377),(.49,y,1.441),(.49,y-sign*.018,1.489),
                (.49,y-sign*.072,1.508),(.49,y-sign*.138,1.508),(.49,.30,1.508)],
               .015,STEEL,16,6)
    k.shaft((.49,.182,1.508),(.49,.418,1.508),.019,TYRE,n=22)
    for y in (.185,.414):
        k.ring((.49,y,1.508),Y,.018,.0027,HONEY,26)
    # Starboard throttle quadrant and detents.
    k.box((.194,.588,1.011),(.215,.055,.158),.026,TYRE,N=4)
    k.shaft(LEVER-.059*Y,LEVER-.012*Y,.061,SLATE,n=36)
    k.ring(LEVER-.014*Y,Y,.052,.0037,CAST)
    for i in range(-3,4):
        v = np.cos(.31*i)*Z+np.sin(.31*i)*X
        k.shaft(LEVER-.012*Y+.04*v,LEVER-.012*Y+.048*v,.0014,RED if not i else BONE,n=7)
    # Red coiled lanyard hangs from a switch to an old snap on the skirt.
    p = o+.025*a-.15*Y-.017*u
    k.shaft(p-.01*a,p+.027*a,.023,INK,n=20)
    k.shaft(p+.025*a,p+.036*a,.018,RED,n=20)
    t = np.linspace(0,1,160)
    start = p+.035*a
    loop = start-.081*X-.048*Z
    k.cord([start,start-.026*X+.006*Z,loop+.018*X+.026*Z,loop+.009*Y],.0035,RED)
    lead = loop+np.c_[.009*np.sin(t*35*np.pi),
                           .009*np.cos(t*35*np.pi)-.011*t,-.268*t]
    k.cord(lead,.0025,RED,7,1)
    k.cord([lead[-1],(.05,.13,.651),(.064,.13,.626),(.113,.133,.603)],.0028,RED)
    k.ring((.123,.133,.607),Y,.019,.003,STEEL,20)
    k.shaft((.113,.133,.607),(.157,.133,.607),.006,CAST)



def sleeve(k, at, axis, length, bore, radius, colour, n=32):
    # Turned through-bore. Independent shoulders prevent shading across
    # the flat ends; leave running clearance even at the polygon flats.
    f = min(.0015,.08*length,.2*(radius-bore))
    k.lathe(at,axis,[(0,radius-f),(f,radius),(length-f,radius),
                     (length,radius-f)],colour,n)
    k.lathe(at,axis,[(length,bore),(0,bore)],SLATE,n)
    k.lathe(at,axis,[(0,bore),(0,radius-f)],colour,n)
    k.lathe(at,axis,[(length,radius-f),(length,bore)],colour,n)


def propeller(k):
    axle = SCREW
    k.shaft(axle+.045*X,axle+.012*X,.021,STEEL,n=28)
    k.shaft(axle+.020*X,axle-.077*X,.057,CAST,.051,n=32)
    k.ring(axle-.077*X,X,.045,.006,STEEL)
    k.shaft(axle-.077*X,axle-.078*X,.039,INK,n=24)
    k.bolt(axle-.078*X,-X,.024,BRASS)
    # Closed, cupped blade sections sweep around the axis and lose pitch
    # towards the rounded tips. Independent leading and trailing edges.
    s,t = np.meshgrid(np.linspace(0,1,25),np.linspace(0,2*np.pi,27),indexing='ij')
    for i in range(3):
        angle = i*2*np.pi/3+.14+.33*s**1.5
        pitch = 1.1-.72*s
        radius = .045+.123*s
        sweep = -.013-.041*s
        chord = (.031+.051*np.sin(s*1.98))*np.sqrt(1.015-s**4)
        u = chord*np.cos(t)
        v = (.0064-.0034*s)*np.sin(t)-.064*chord*np.cos(t)**2
        along = u*np.sin(pitch)+v*np.cos(pitch)
        across = u*np.cos(pitch)-v*np.sin(pitch)
        p = axle+np.stack([sweep+along,radius*np.cos(angle)-across*np.sin(angle),
                            radius*np.sin(angle)+across*np.cos(angle)],-1)
        k.panel(*np.moveaxis(p,2,0),STEEL,-1,uv=np.stack([s,t*.15],-1))
        end = p[-1,:-1]
        a = np.arange(len(end))
        disk = np.vstack([np.mean(end,axis=0),end])
        k.add(disk,np.c_[a*0,a+1,(a+1)%len(a)+1],STEEL,disk[:,:2]*8)


def bracket(k):
    # Fixed clamp and steering head. Hose tails terminate on the pressure
    # block, not on the swivelling cowling. The tilt tube does not animate.
    k.box((-2.253,0,.444),(.028,.484,.396),.013,TYRE)
    k.box((-2.211,0,.648),(.16,.388,.043),.012,CAST)
    k.shaft((-2.313,-.279,.508),(-2.313,.279,.508),.034,STEEL,n=24)
    k.shaft((-2.313,-.123,.508),(-2.313,.123,.508),.046,SLATE,n=28)
    sleeve(k,KINGPIN-.119*Z,Z,.242,.021,.043,CAST,40)
    for z in (.312,.531):
        k.ring((-2.403,0,z),Z,.043,.005,BRASS,36)
    for sign in (-1,1):
        y = sign*.161
        k.box((-2.276,y,.437),(.043,.074,.344),.017,CAST)
        k.shaft((-2.28,y,.318),(-2.313,y,.508),.033,CAST,.045)
        k.shaft((-2.313,y,.508),(-2.377,sign*.028,.483),.036,SLATE,.026)
        k.shaft((-2.284,y,.328),(-2.378,sign*.028,.337),.029,STEEL,.024)
        k.shaft((-2.168,y,.54),(-2.166,y,.645),.036,CAST)
        k.bolt(np.array([-2.137,y,.559]),X,.021)
        k.bolt(np.array([-2.313,sign*.275,.508]),sign*Y,.027)
        k.shaft((-2.296,y,.355),(-2.357,y*.51,.494),.019,STEEL)
    k.box((-2.326,.198,.551),(.119,.135,.077),.015,SLATE)
    # Rotary steering housing on the fixed journal. Short return loops
    # run outboard of the starboard strut to the bottom of the block.
    sleeve(k,KINGPIN-.049*Z,Z,.078,.042,.062,SLATE,40)
    for z in (.378,.442):
        k.ring((-2.403,0,z),Z,.062,.0036,CAST,40,8)
    for side in (-1,1):
        z = .410+side*.012
        o = np.array([-2.403,.057,z])
        k.shaft(o,o+.021*Y,.011,BRASS,n=6)
        k.shaft(o+.020*Y,o+.031*Y,.009,STEEL,n=12)
        p = np.array([-2.369,.220-side*.020,.516])
        k.shaft(p-.023*Z,p,.012,CAST,n=8)
        elbow = CubicSpline([0,1],[o+.027*Y,p-.016*Z],
                            bc_type=((1,.228*Y),(1,.195*Z)))
        k.cord(elbow(np.linspace(0,1,7)),.0075,TYRE,10)
    for y,r in [(.174,.024),(.236,.013)]:
        c = np.array([-2.298,y,.585])
        k.shaft(c,c+.021*Z,r*1.25,CAST,n=8)
        k.shaft(c+.019*Z,c+.050*Z,r*1.16,INK,r*1.07,n=16)
        k.ring(c+.033*Z,Z,r*1.13,.0027,STEEL,20,7)
    # Enter the vertical compression boots square, rather than cutting
    # through their side walls as the service loops return to the locker.
    def lead(points, r, colour, sides):
        path = CubicSpline(np.arange(len(points)),points,bc_type=((1,.09*Z),(1,-.09*Z)))
        k.cord(path(np.linspace(0,len(points)-1,3*(len(points)-1)+1)),r,colour,sides,3)
    lead([(-2.298,.174,.62),(-2.275,.194,.701),(-2.211,.245,.746),
          (-2.135,.3,.746),(-2.078,.366,.705),(-2.058,.41,.644),
          (-2.059,.425,.573),(-2.059,.426,.492)],.024,TYRE,12)
    lead([(-2.298,.236,.62),(-2.282,.267,.706),(-2.218,.326,.75),
          (-2.139,.387,.741),(-2.079,.449,.698),(-2.051,.502,.64),
          (-2.04,.531,.571),(-2.038,.534,.492)],.013,SLATE,11)


def engine(k):
    # Vertical spindle passes through the fixed casting. Upper and lower
    # yokes swing with the leg; symmetric about the steering plane.
    k.shaft(KINGPIN-.15*Z,KINGPIN+.158*Z,.018,STEEL,n=32)
    for z in (.274,.57):
        c = np.array([-2.403,0,z])
        k.shaft(c-.022*Z,c+.022*Z,.044,SLATE,n=32)
        k.shaft(c,c-.174*X,.021,CAST,n=18)
        for side in (-1,1):
            k.shaft(c+side*.025*Y,c-.164*X+side*.058*Y,.018,CAST,n=16)
        k.bolt(c+(.022 if z>.5 else -.022)*Z,Z if z>.5 else -Z,.014)
    # Narrow cast leg broadens beneath the softly rounded cowling.
    def casing(rows,col,n=7):
        k.mould([(z,x,f,0,w,r) for z,x,f,w,r in rows],col,n,age,(True,True))
    graphite = ('364350',.34,.38,.38)
    casing([(-.41,-2.841,-2.601,.032,.029),(-.21,-2.85,-2.572,.047,.042),
            (.02,-2.849,-2.571,.056,.052),(.26,-2.857,-2.535,.079,.068),
            (.448,-2.882,-2.496,.104,.083),(.536,-2.91,-2.481,.13,.094),
            (.638,-2.943,-2.447,.146,.11),(.681,-2.962,-2.402,.17,.126)],graphite)
    casing([(.601,-2.911,-2.438,.151,.117),(.657,-2.964,-2.373,.18,.13),
            (.725,-3.011,-2.358,.204,.137),(.767,-3.013,-2.355,.206,.137)],SLATE)
    casing([(.745,-3.014,-2.351,.209,.138),(.767,-3.021,-2.35,.212,.14),
            (.78,-3.021,-2.35,.212,.14)],INK)
    casing([(.774,-3.016,-2.352,.209,.14),(.8,-3.025,-2.36,.218,.14),
            (.883,-3.014,-2.364,.225,.148),(1.004,-2.977,-2.37,.223,.149),
            (1.086,-2.937,-2.389,.214,.149),(1.144,-2.89,-2.418,.197,.15),
            (1.185,-2.837,-2.459,.161,.136),(1.202,-2.791,-2.509,.093,.083),
            (1.206,-2.76,-2.54,.06,.04)],graphite,12)
    # Inset vent ribs, handle recess, sacrificial trim and gearbox.
    for side in (-1,1):
        for i in range(6):
            x = -2.803+.025*i
            k.box((x,side*.222,.957),(.014,.011,.078),.005,INK,(0,23,0),3)
        k.box((-2.69,side*.223,.843),(.346,.008,.016),.003,SEA,(0,4,0))
        k.box((-2.69,side*.222,.863),(.346,.007,.006),.002,GEL,(0,4,0))
        for i in range(5):
            k.box((-2.689,side*.048,-.236-.017*i),(.084,.008,.009),.003,INK,N=2)
    k.box((-2.966,0,1.04),(.036,.222,.063),.017,INK,(0,26,0))
    k.box((-2.986,0,1.058),(.043,.246,.024),.011,CAST,(0,26,0))
    k.box((-3.021,0,.763),(.033,.077,.078),.013,TYRE)
    k.box((-3.042,0,.765),(.015,.056,.033),.006,CAST)
    for z,b,aft in [(-.207,.128,-3.012),(-.106,.102,-2.92)]:
        casing([(z-.012,aft,-2.545,b-.005,.077),(z-.006,aft-.005,-2.54,b,.082),
                (z,aft,-2.545,b-.005,.077)],SLATE)
    sleeve(k,SCREW+.026*X,X,.026,.024,.062,SLATE)
    k.shaft(SCREW+.051*X,(-2.615,0,-.415),.062,SLATE,.058,n=28)
    k.shaft((-2.628,0,-.415),(-2.506,0,-.415),.058,SLATE,.014,n=28)
    casing([(-.631,-2.833,-2.799,.008,.006),(-.617,-2.847,-2.765,.011,.008),
            (-.485,-2.828,-2.614,.014,.011),(-.443,-2.833,-2.584,.023,.02)],SLATE)




def locker(k):
    # Engine hoses terminate in compression boots on a sealed stern locker.
    k.box((-1.995,0,.298),(.337,1.437,.275),.034,GEL,N=5)
    k.box((-1.996,0,.429),(.338,1.44,.021),.01,TYRE)
    k.box((-1.996,0,.445),(.347,1.447,.029),.014,BONE)
    for x,y,r in [(-2.059,.426,.040),(-2.038,.534,.03)]:
        c = np.array([x,y,.459])
        k.shaft(c-.003*Z,c+.024*Z,r*1.25,CAST,r,n=24)
        k.shaft(c+.021*Z,c+.056*Z,r,TYRE,r*.66,n=24)
        k.ring(c+.042*Z,Z,r*.77,.004,INK,24)
    k.box((-1.993,-.211,.461),(.249,.816,.006),.002,LINER)
    for y in (-.494,.084):
        k.box((-2.114,y,.464),(.068,.063,.008),.003,CAST,N=2)
        k.shaft((-2.115,y-.035,.469),(-2.115,y+.035,.469),.007,STEEL,n=12)
        for x in (-2.137,-2.092):
            k.bolt(np.array([x,y,.468]),r=.005)
    k.box((-1.823,-.213,.385),(.013,.079,.102),.006,TYRE)
    k.box((-1.811,-.213,.388),(.019,.059,.089),.008,STEEL)
    k.box((-1.806,-.213,.415),(.023,.078,.018),.005,CAST)
    for y in (-.57,.54):
        k.shaft((-1.83,y,.241),(-1.813,y,.241),.043,CAST)
        k.shaft((-1.814,y,.241),(-1.809,y,.241),.034,INK)
        for i in range(-2,3):
            k.box((-1.807,y,.241+i*.011),(.009,.058-.005*abs(i),.004),.001,CAST,N=2)


def tanks(k):
    # Two individually repainted bottles in a welded low cradle, with
    # boot cups, cam straps, shrouded valves and ribbed hand wheels.
    k.box((-1.456,.591,.179),(.618,.294,.033),.015,CAST)
    k.box((-1.456,.591,.197),(.591,.274,.012),.005,TYRE)
    for x in (-1.738,-1.456,-1.174):
        k.shaft((x,.714,.187),(x,.714,.724),.015,STEEL)
        k.shaft((x,.714,.187),(x,.714,.231),.023,CAST)
        k.bolt(np.array([x,.483,.202]),r=.009)
    k.shaft((-1.765,.714,.719),(-1.147,.714,.719),.018,STEEL)
    for z in (.369,.661):
        k.box((-1.456,.702,z),(.606,.036,.078),.012,WEB)
        k.box((-1.456,.724,z),(.605,.019,.053),.007,CAST)
    for i,x in enumerate([-1.61,-1.302]):
        o = np.array([x,.591,0.])
        tint = HONEY if i else SEA
        alloy = ('b6b5a6' if i else 'a3afad',.48,.57,.53)
        k.shaft(o+.199*Z,o+.255*Z,.105,INK,.102,n=36)
        k.shaft(o+.212*Z,o+.275*Z,.101,TYRE,.096,n=36,grip=.014)
        # Lathed shoulder and neck, streaked with oxidised salt spray.
        z = np.r_[np.linspace(.248,.775,37),.79,.806,.823,.838,.849,.855,.860,.869]
        rad = np.r_[np.full(37,.0915),.091,.088,.081,.069,.055,.039,.028,.026]
        ang = np.linspace(0,2*np.pi,57)[None,:]
        k.panel(x+rad[:,None]*np.cos(ang),.591+rad[:,None]*np.sin(ang),z[:,None],
                alloy,-1,scuff,np.stack(np.broadcast_arrays(ang*.34,z[:,None]*4),-1))
        for h,dh,col in [(.287,.008,CAST),(.725,.036,tint),(.765,.008,GEL)]:
            k.shaft(o+h*Z,o+(h+dh)*Z,.0928,col,n=36)
        for z in (.369,.661):
            c = o+z*Z
            k.lathe(c,Z,[(-.027,.092),(-.025,.096),(.025,.096),(.027,.092)],
                    WEB if not i else TYRE,36)
            latch = c-.098*Y-.021*X
            k.box(latch,(.069,.018,.062),.006,INK)
            k.box(latch-.009*Y,(.053,.009,.045),.004,CAST)
            k.box(latch-.014*Y,(.028,.006,.036),.002,WEB,N=2)
            k.shaft(latch-.025*X-.015*Y-.026*Z,latch-.025*X-.015*Y+.026*Z,.005,STEEL,n=10)
            k.box(c+.09*Y,(.064,.026,.057),.006,TYRE)
        k.shaft(o+.852*Z,o+.875*Z,.031,CAST,n=24)
        k.shaft(o+.873*Z,o+.901*Z,.024,BRASS,n=8)
        c = o+.917*Z
        k.box(c,(.062,.048,.062),.012,STEEL)
        k.shaft(c-.043*X,c+.056*X,.018,BRASS,n=16)
        k.shaft(c+.046*X,c+.091*X,.028,TYRE,n=40,grip=.095)
        k.bolt(c+.091*X,X,.013,BRASS)
        k.shaft(c-.026*Y,c-.044*Y,.021,CAST,n=24)
        k.shaft(c-.042*Y,c-.049*Y,.018,INK,n=24)
        k.ring(c-.049*Y,Y,.013,.002,tint,24,7)
        k.shaft(c-.049*Y,c-.057*Y,.011,TYRE,n=16)
        k.cord([c-.051*Y,c-.068*Y-.031*Z,c-.053*Y-.046*Z,c+.031*X-.018*Z],
               .002,INK,7,5)


def knuckle(k, lower, s):
    # Offset outboard of the treads. Fold around -X from 0 to pi;
    # on return the lower rails lie parallel to, not through, the stays.
    c = HINGE+s*.272*X
    rail = c+.061*Y
    k.shaft(rail+.005*Z,rail+.035*Z,.024,CAST,n=24)
    lower.shaft(rail-.036*Z,rail-.005*Z,.024,CAST,n=24)
    for sign in (-1,1):
        ear = c+sign*.018*X
        k.box(ear+.033*Y+.017*Z,(.010,.061,.023),.003,CAST)
        k.shaft(ear-.0055*X,ear+.0055*X,.020,STEEL,n=28)
    # Shoulder bolt with a captive thumb cap on the outside cheek.
    axis = s*X
    k.shaft(c-.025*axis,c+.029*axis,.0065,STEEL,n=24)
    k.bolt(c-.023*axis,-axis,.012,BRASS)
    k.shaft(c+.023*axis,c+.027*axis,.016,SLATE,n=28)
    k.shaft(c+.026*axis,c+.038*axis,.012,HONEY,n=40,grip=.075)
    k.shaft(c+.037*axis,c+.039*axis,.007,INK,n=16)
    k.box(c+.039*axis,(.002,.003,.010),.0007,BONE,N=2)
    sleeve(lower,c-.011*X,X,.022,.008,.019,BRASS)
    lower.box(c+.033*Y-.017*Z,(.019,.055,.021),.0035,STEEL)
    lower.shaft(rail-.041*Z,rail-.034*Z,.021,HONEY,n=20)
    # Inboard over-travel shoe bears against the back of the lower cuff.
    k.box(rail+.022*Y+.020*Z,(.024,.029,.018),.004,CAST)
    k.box(rail+.032*Y+.003*Z,(.024,.012,.060),.003,SLATE)
    k.bolt(rail+.038*Y-.014*Z,Y,.006)

    # At full fold the rubber heel nests in a lined saddle.
    # Keep both lips above the crossbar, away from the handhold wrap.
    h = np.array([rail[0],rail[1],.691])
    k.shaft(h-.021*Z,h+.012*Z,.024,CAST,n=20)
    k.shaft(h-.012*Y,h-.087*Y,.014,STEEL,n=18)
    k.box(h-.086*Y,(.062,.014,.028),.004,CAST)
    k.box(h-.093*Y,(.046,.009,.023),.003,TYRE)
    for side in (-1,1):
        tab = h+side*.028*X
        k.box(tab-.107*Y,(.006,.052,.021),.0025,STEEL)
        k.shaft(tab-.132*Y-.010*Z,tab-.132*Y+.010*Z,.004,HONEY,n=14)
        k.bolt(tab+side*.003*X-.088*Y,side*X,.005)


def ladder(k, lower):
    # Dedicated port access. Parallel handholds leave a clear central slot.
    cx = -1.02
    for s in (-1,1):
        x = cx+s*.272
        w,h,*_ = lines(x)
        y = -.93*w
        c = np.array([x,y,h+.023])
        k.box(c,(.113,.098,.017),.008,CAST)
        for off in (-.04,.04):
            k.bolt(c+.008*Z+off*X,r=.008)
        k.shaft(c,c+.068*Z,.026,STEEL)
        knuckle(k,lower,s)
        k.shaft((x,-1.194,.125),(x,-1.194,.702),.018,STEEL,n=20)
        lower.shaft((x,-1.194,-.472),(x,-1.194,.105),.018,STEEL,n=20)
        lower.shaft((x,-1.194,-.478),(x,-1.194,-.431),.022,TYRE)
        j = np.arange(49)
        grip = (j>=11)&(j<=31)
        k.cord([(x,-1.194,.698),(x,-1.194,.779),(x,-1.179,.855),
                (x,-1.122,.912),(x,(y-1.189)*.5,.922),(x,y-.048,.9),
                (x,y-.004,.836),(x,y,.773),(x,y,.678)],np.where(grip,.021,.018),STEEL,18,6)
        c = k.parts[-1][-1].reshape(49,19,4)
        c[grip] = np.r_[srgb(HONEY[0]),HONEY[1]]
        k.parts[-1][3].reshape(49,19,2)[grip] = HONEY[2:]
        for h0 in (.172,.552):
            t = (h0-lines(x)[2])/(h-lines(x)[2])
            q = lines(x)[4]
            face = -w*mix(q,1.,t*(1.28-.28*t))
            k.shaft((x,face+.012,h0),(x,face-.018,h0),.044,TYRE,n=22)
            k.shaft((x,face-.01,h0),(x,-1.205,h0),.014,STEEL,n=16)
            k.shaft((x,-1.194,h0-.027),(x,-1.194,h0+.027),.023,CAST)
            k.bolt(np.array([x,-1.216,h0]),-Y,.008)
        k.shaft((x,-1.194,.34),(x,-1.194,.475),.0197,TYRE,n=16)
        k.shaft((x,-1.194,.468),(x,-1.194,.486),.02,HONEY,n=16)
    for z in (-.43,-.19,.05,.29,.53):
        rung = lower if z < HINGE[2] else k
        rung.shaft((cx-.28,-1.194,z),(cx+.28,-1.194,z),.017,STEEL,n=16)
        rung.box((cx,-1.194,z),(.456,.089,.036),.014,TYRE)
        for o in (-.027,-.009,.009,.027):
            rung.box((cx,-1.194+o,z+.018),(.438,.009,.006),.002,CAST if o==.027 else INK,N=2)
    # Cap pad and an inboard low step.
    k.box((cx,-.912,.653),(.426,.125,.02),.009,TYRE)
    k.box((cx,-.771,.394),(.526,.237,.054),.019,GEL)
    k.box((cx,-.771,.421),(.494,.213,.013),.006,TYRE)
    for y,z in [(-.91,.663),(-.77,.428)]:
        for i in range(-4,5):
            k.box((cx,y+i*.012,z),(.411,.006,.005),.002,CAST,N=2)
    for d in (-.209,.209):
        k.shaft((cx+d,-.706,.181),(cx+d,-.706,.393),.019,STEEL)
        k.shaft((cx+d,-.706,.164),(cx+d,-.706,.202),.031,CAST)



def identification(k):
    # The field tag is riveted to a recess. Local +X is up the page and
    # +Y is the reader's right. Closed contours are deliberately hand drawn.
    k.box((0,0,.222),(.184,.254,.008),.004,TYRE)
    k.box((0,0,.226),(.17,.239,.004),.002,('e7dbb2',.63,.02,.22))
    for i in (-1,1):
        for j in (-1,1):
            c = np.array([.069*i,.104*j,.2275])
            k.shaft(c,c+.002*Z,.0053,BRASS,n=12)
            k.shaft(c+.002*Z,c+.0023*Z,.0022,INK,n=9)
    def ink(y, points):
        # Sweep in the plane of the tag, with tapered paint edges. Keep
        # the profile normal constant around the tight return in the six.
        pts = [(v*.001,y+u*.001,0.) for u,v in points]
        curve = CubicSpline(np.arange(len(pts)),pts)
        t = np.linspace(0,len(pts)-1,len(pts)*5)
        side = mesh.unit(np.cross(Z,curve(t,1)))
        d = np.array([-.0075,-.006,-.003,.003,.006,.0075])
        p = curve(t)[:,None,:]+side[:,None,:]*d[None,:,None]
        p[...,2] = .22935-.0012*(d/.0075)**4
        if len(pts)==4:
            p[...,2] += .00032
        k.panel(*np.moveaxis(p,2,0),INK,uv=p[...,:2]*11)
    ink(-.049,[(-31,30),(-24,47),(-7,55),(13,54),(27,43),(30,24),
               (22,7),(8,-7),(-8,-21),(-23,-35),(-30,-48)])
    ink(-.049,[(-34,-51),(-13,-51),(11,-51),(35,-51)])
    ink(.049,[(26,43),(15,53),(-1,55),(-18,47),(-27,29),(-31,6),
              (-30,-16),(-27,-34),(-18,-47),(-2,-53),(15,-50),(27,-38),
              (31,-20),(26,-5),(14,5),(-1,8),(-17,5),(-30,-8)])
    # A tiny embossed camera pictogram on the separate moulded lip.
    k.box((-.118,0,.224),(.032,.054,.007),.003,INK)
    k.box((-.102,0,.224),(.009,.024,.007),.003,INK)
    k.ring((-.118,0,.228),Z,.010,.0017,BONE,24,7)
    k.box((-.111,-.019,.228),(.005,.007,.002),.0008,BONE,N=2)


def camera_case(lib):
    k = Yard()
    paint = ('ce7431',.58,.04,.48)
    ochre = ('d98c41',.51,.03,.45)
    # Tapered lower tub, raised corner protectors, seal and hinged lid.
    k.mould([(.006,-.133,.133,0,.197,.028),(.014,-.148,.148,0,.212,.031),
             (.035,-.155,.155,0,.219,.032),(.131,-.162,.162,0,.227,.034),
             (.148,-.16,.16,0,.225,.032)],paint,8,scuff,(True,False))
    k.mould([(.14,-.166,.166,0,.231,.036),(.149,-.169,.169,0,.234,.039),
             (.158,-.169,.169,0,.234,.039),(.162,-.165,.165,0,.23,.035)],INK,8)
    k.mould([(.157,-.168,.168,0,.233,.038),(.169,-.171,.171,0,.236,.041),
             (.18,-.17,.17,0,.235,.04),(.187,-.163,.163,0,.228,.033),
             (.211,-.156,.156,0,.221,.033),(.22,-.144,.144,0,.209,.029),
             (.222,-.133,.133,0,.198,.027)],ochre,8,scuff)
    for side in (-1,1):
        for x in (-.117,.117):
            k.box((x,.17*side,.008),(.061,.083,.016),.007,TYRE)
            k.box((x,.223*side,.08),(.03,.024,.131),.01,ochre)
        for y in (.145,.185):
            k.box((0,y*side,.221),(.281,.019,.016),.007,paint)
        y = side*.146
        k.box((-.165,y,.142),(.024,.069,.113),.008,TYRE)
        k.box((-.178,y,.141),(.014,.059,.096),.006,INK)
        k.box((-.186,y,.141),(.009,.043,.073),.004,CAST)
        k.box((-.19,y,.134),(.009,.028,.042),.004,TYRE)
        for z in (.104,.173):
            k.shaft((-.184,y-.034,z),(-.184,y+.034,z),.005,STEEL,n=12)
        # Hinge ears and captive pin on the opposite face.
        k.box((.16,y,.149),(.022,.082,.069),.009,paint)
        k.shaft((.171,y-.045,.153),(.171,y+.045,.153),.012,TYRE,n=16)
        k.shaft((.171,y-.048,.153),(.171,y+.048,.153),.005,BRASS,n=12)
        # Carry handle parked flat.
        c = np.array([-.174,side*.074,.124])
        k.box(c,(.036,.031,.034),.011,INK)
        k.bolt(c-.018*X,-X,r=.008)
        k.shaft(c-.008*X,c-.008*X-.065*Z,.009,CAST)
    k.shaft((-.182,-.079,.059),(-.182,.079,.059),.015,TYRE,n=20)
    for i in range(-4,5):
        k.ring((-.182,.016*i,.059),Y,.0145,.0018,INK,18,6)
    k.shaft((-.16,0,.121),(-.18,0,.121),.022,INK,n=28)
    k.shaft((-.179,0,.121),(-.187,0,.121),.014,CAST,n=24,grip=.074)
    # Small diagonal scars in the high ribs, not a grunge overlay.
    rng = np.random.default_rng(26)
    for i in range(24):
        x = rng.uniform(-.116,.116)
        y = rng.choice([-.185,-.145,.145,.185])+rng.uniform(-.005,.005)
        k.box((x,y,.229),(.012*rng.uniform(.25,1.4),.0014,.0008),.00032,
              HONEY if i%3 else LINER,(0,0,rng.uniform(-30,20)),2)
    identification(k)
    k.write(lib,'SM_LaunchCase')



def sole(x,y,z,c):
    scuff(x,y,z,c)
    room = lining(x,z)-abs(y)
    toe = sat((room-.065)*55.)*sat((1.66-x)*38.)*sat((x+1.91)*24.)
    wash = sat(1-np.abs(room-.030)*32.)
    sand = mottle(x*125,y*120)
    boot = np.exp(-((x+.48)**2/.125+(abs(y-.3)-.148)**2/.007))
    c[...,:3] *= (1.09-.12*toe-.21*wash+.125*boot+.2*toe*(sand-.5))[...,None]
    c[...,:3] = mix(c[...,:3],srgb('798786'),(.33*toe)[...,None])
    c[...,3] += .11*toe-.088*boot


def hatch(k, o, dx, dy, fore=False):
    # Low-profile inspection lids. Perimeter seam, coaming, serrated field,
    # hinge straps and flush folding pulls.
    a,b = dx/2,dy/2
    for z,col,m in [(.001,TYRE,0.),(.003,BONE,.009),(.0045,LINER,.036)]:
        k.box(o+z*Z,(dx-2*m,dy-2*m,.004),.0019,col)
    for i in (-1,1):
        for j in (-1,1):
            c = o+i*(a-.021)*X+j*(b-.02)*Y+.005*Z
            k.bolt(c,r=.0045)
        c = o+(a-.014)*X+i*b*.61*Y+.0051*Z
        k.box(c,(.062,.051,.003),.0013,CAST,N=2)
        k.shaft(c-.028*Y+.003*Z,c+.028*Y+.003*Z,.0046,STEEL,n=12)
        k.bolt(c-.019*X+.0015*Z,r=.004)
        k.bolt(c+.019*X+.0015*Z,r=.004)
    c = o-(a-.072)*X+.006*Z
    k.shaft(c,c+.003*Z,.035,CAST,n=28)
    k.shaft(c+.002*Z,c+.004*Z,.027,INK,n=24)
    k.ring(c+.005*Z,Z,.019,.0032,STEEL,28,8)
    k.shaft(c-.018*Y+.005*Z,c+.018*Y+.005*Z,.004,CAST,n=12)
    # A ribbed lip on the forward step but no tall detail on the sole.
    for u in np.arange(-b+.059,b-.058,.022 if fore else .03):
        x0 = -.5*dx+(.121 if abs(u)<.04 else .056)
        x1 = .5*dx-.055
        k.box(o+.5*(x0+x1)*X+u*Y+.0066*Z,(x1-x0,.005,.0022),.001,
              ('989e91',.72,.05,.59),N=2)


def deck(k):
    hatch(k,np.array([-1.381,.013,DECK]),.515,.558)
    hatch(k,np.array([2.031,0,.547]),.502,.786,True)
    # Coved base at the inboard edge of the moulding, interrupted drains.
    for side in (-1,1):
        x = np.linspace(-1.834,1.701,79)
        k.cord(np.c_[x,side*(cockpit(x)-.006),DECK+x*0+.006],.011,GEL,10,1)
        x = np.linspace(1.70,3.187,43)
        z = .547+.29*sat((x-2.85)/.36)
        k.cord(np.c_[x,side*(lining(x,z)-.003),z+.003],.008,LINER,9,1)
        c = np.array([-1.734,side*.349,DECK])
        k.shaft(c-.001*Z,c+.005*Z,.047,CAST,n=28)
        k.shaft(c+.004*Z,c+.006*Z,.036,INK,n=24)
        for i in range(-3,4):
            k.box(c+i*.009*X+.006*Z,(.004,.074-.003*i*i,.0025),.001,STEEL,N=2)
        # Triangular aft knees close the joint at the corners of the liner.
        y = side*.789
        k.mould([(.322,-2.238,-2.106,y,.052,.025),(.59,-2.245,-2.03,y,.068,.026),
                 (.646,-2.247,-2.002,y,.072,.029),(.656,-2.24,-2.01,y,.067,.028)],
                GEL,5,scuff,(True,True))
        for x in (-2.182,-2.057):
            k.bolt(np.array([x,y,.655]),r=.007)
    # Toe strip and sliding-door catch on the forward locker face.
    k.box((1.697,0,.315),(.016,1.073,.245),.007,LINER)
    k.box((1.689,0,.315),(.009,1.043,.219),.004,GEL)
    k.box((1.681,0,.315),(.014,.028,.218),.006,LINER)
    for y in (-.078,.078):
        c = np.array([1.687,y,.345])
        k.shaft(c,c-.011*X,.024,TYRE)
        k.shaft(c-.01*X,c-.018*X,.019,CAST)
        k.bolt(c-.017*X,-X,.009)
    k.box((1.706,0,.552),(.046,1.262,.013),.006,LINER)
    for y in (-.556,-.319,0,.319,.556):
        k.bolt(np.array([1.706,y,.558]),r=.005)


def washboard(x,side):
    w,h,*_ = lines(x)
    return np.array([x,.931*side*w,h+.025])


def foot(k,p,r=.035):
    k.shaft(p-.006*Z,p+.008*Z,r,CAST,n=20)
    k.shaft(p+.007*Z,p+.035*Z,.021,STEEL,.016,n=18)
    for s in (-1,1):
        k.bolt(p+s*r*.76*X+.008*Z,r=.004)


def cleat(k, p, yaw):
    i = len(k.parts)
    k.box(p,(.179,.055,.018),.008,CAST)
    for sign in (-1,1):
        k.shaft(p+sign*.032*X,p+sign*.042*X+.048*Z,.016,STEEL,.012)
        k.shaft(p+.041*Z,p+.057*Z+sign*.119*X,.017,STEEL,.009)
        k.bolt(p+sign*.066*X+.008*Z,r=.007)
    k.turn(p,(0,-3,yaw),i)


def rails(k):
    for side in (-1,1):
        # Low waist rail and a taller pair running around the flare of the
        # bow. Nothing crosses the working gap on the boarding side.
        def rail(x,h):
            return washboard(x,side)+h*Z
        for x in (-.222,.952,1.234,1.962,2.573,2.764):
            foot(k,rail(x,0),.026 if x>2.5 else .035)
        k.cord([rail(x,h) for x,h in [(-.222,.018),(-.222,.080),(-.196,.134),
                (-.127,.153),(.044,.154),(.36,.15),(.681,.154),(.864,.153),
                (.934,.131),(.952,.079),(.952,.017)]],.0145,STEEL,14,7)
        k.cord([rail(x,h) for x,h in [(1.234,.019),(1.24,.148),(1.299,.236),
                (1.424,.284),(1.676,.299),(1.962,.288),(2.28,.274),(2.573,.248),
                (2.714,.197),(2.762,.133),(2.764,.018)]],.016,STEEL,16,7)
        for x,h in [(1.962,.288),(2.573,.248)]:
            k.shaft(rail(x,.022),rail(x,h),.013,STEEL)
            k.shaft(rail(x,h-.039),rail(x,h),.015,CAST)
        # Abraded rubber on the middle working grip.
        k.cord([rail(x,.151) for x in (.141,.234,.328,.422,.516,.61)],.0177,TYRE,14,3)
        for x in (.14,.609):
            k.ring(rail(x,.151),rail(x+.05,.151)-rail(x,.151),.017,.0026,CAST,18,7)
        cleat(k,rail(-1.852,.004),side*5)
        cleat(k,rail(1.091,.004),-side*7)
        # Transom tie eyes and low rail fasteners.
        p = np.array([-2.254,side*.594,.408])
        k.shaft(p+.009*X,p-.011*X,.032,CAST,n=18)
        k.ring(p-.028*X,Y,.026,.008,STEEL,24)
        for x in np.linspace(-1.55,2.62,13):
            w,h,*_ = lines(x)
            k.bolt(np.array([x,side*(w+.030),h-.025]),side*Y,.005,CAST)
    # A stem band ties off the two rubber rails and caps the point.
    k.box((3.212,0,.924),(.048,.107,.099),.016,CAST,N=4)
    k.bolt(np.array([3.235,0,.935]),X,.012)
    k.ring((3.227,0,.812),Y,.039,.009,STEEL,32)
    k.box((3.21,0,.807),(.031,.054,.127),.013,CAST)
    cleat(k,np.array([2.729,0,.551]),90)



HEMP = ('b59d71',.76,.01,.95)
CABLE = ('c68435',.61,.02,.71)


def mooring(k):
    # Flattened skein laid on the foredeck, end turned around the cleat.
    a = np.linspace(.6,11.86*np.pi,320)
    r = .049+.00264*a+.003*np.cos(3*a+.1)
    coil = np.c_[2.486+r*np.cos(a),r*np.sin(a)*1.24,.556+.001*np.cos(2*a)]
    k.cord(coil,.0083,HEMP,10,1)
    k.cord([coil[-1],(2.644,-.026,.556),(2.655,.026,.562),(2.676,.058,.573),
            (2.714,.065,.579),(2.751,.048,.581),(2.741,.016,.584),
            (2.708,-.022,.583),(2.706,-.057,.581),(2.737,-.065,.585),
            (2.761,-.041,.583),(2.791,.035,.568),(2.811,.148,.561)],.0084,HEMP,10,5)
    k.shaft((2.809,.13,.561),(2.815,.168,.56),.009,INK,n=12)
    # A single soft cylindrical fender on the landing side. Moulded eyes,
    # old blue end caps, dirt and a length of line over the middle rail.
    o = np.array([.089,-1.096,.324])
    z = np.linspace(-.156,.156,24)
    a = np.linspace(0,2*np.pi,45)[None,:]
    r = .074+.008*np.cos(z[:,None]*8)+.0015*np.cos(10*a)
    k.panel(o[0]+r*np.cos(a),o[1]+r*np.sin(a),o[2]+z[:,None],
            ('c4c6b0',.63,.01,.58),-1,age)
    for i in (-1,1):
        c = o+i*.146*Z
        k.lathe(c,i*Z,[(0,.072),(.009,.077),(.026,.072),(.043,.061),
                       (.056,.044),(.060,.023),(.061,.007)],BLUE,32)
        k.ring(c+.012*i*Z,Z,.0745,.0035,SEA,32,8)
        k.ring(c+.071*i*Z,X,.023,.011,BLUE,26)
    a = np.linspace(0,4*np.pi,45)
    wrap = np.c_[.071+.00143*a,-.948+.024*np.cos(a),.815+.024*np.sin(a)]
    k.cord(wrap,.0057,HEMP,9,1)
    k.cord([wrap[0],(.068,-.987,.758),(.06,-1.078,.675),(.066,-1.113,.589),
            (.067,-1.108,.548),(.091,-1.11,.534),(.114,-1.107,.561),
            (.096,-1.108,.602),(.074,-1.106,.617),(.075,-1.09,.651)],.0059,HEMP,9,6)
    k.cord([wrap[-1],(.109,-.918,.786),(.121,-.931,.765),(.124,-.961,.784),
            (.118,-.934,.803),(.095,-.901,.774),(.078,-.875,.672)],.0058,HEMP,9,5)
    k.shaft((.077,-.875,.67),(.081,-.881,.694),.0064,INK,n=12)


def reel(k):
    # Portable survey reel with a small calibration scale, two bronze
    # journals, perforation-like bolt bosses and a parked swivel.
    base = washboard(-.772,1)
    k.box(base+.011*Z,(.361,.138,.027),.013,SLATE)
    k.box(base+.031*Z,(.328,.12,.021),.009,CAST)
    c = base+.204*Z
    for s in (-1,1):
        p = c+s*.126*X
        k.box(p-.079*Z,(.026,.082,.177),.012,CAST)
        k.shaft(p-.019*X,p+.019*X,.043,SLATE,n=28)
        k.shaft(p-.028*X,p+.028*X,.029,BRASS,n=22)
        k.shaft(c+s*.088*X,c+s*.101*X,.137,SLATE,n=48)
        k.ring(c+s*.096*X,X,.134,.006,CAST,44)
        for i in range(8):
            v = np.cos(i*np.pi/4)*Y+np.sin(i*np.pi/4)*Z
            k.bolt(c+s*.101*X+.105*v,s*X,.007,BRASS)
        for off in (-.039,.039):
            k.bolt(base+s*.15*X+off*Y+.04*Z,r=.008)
    k.shaft(c-.11*X,c+.11*X,.095,('986a35',.72,.05,.62),n=44)
    for i in range(20):
        k.ring(c+(-.082+.0086*i)*X,X,.098+.001*np.sin(i),.0048,
               CABLE if i not in (2,3,14) else RED,42,7)
    k.shaft(c-.168*X,c+.169*X,.022,CAST,n=22)
    k.bolt(c-.166*X,-X,.017)
    stem = c+.158*X
    grip = stem-.114*Y-.041*Z
    k.shaft(stem,grip,.014,STEEL)
    k.shaft(grip,grip+.083*X,.018,TYRE,.022,n=22,grip=.03)
    k.bolt(grip+.083*X,X,.01,BRASS)
    # Stowed cable end hung from the bracket, not trailing behind the hull.
    a = c-.028*X+.087*Y+.049*Z
    b = base+.106*Y+.024*Z
    k.cord([a,a+.035*Y-.045*Z,b+.036*Y+.094*Z,b+.023*Y+.042*Z,b],.0048,CABLE,10,6)
    k.shaft(b,b+.037*Z+.021*Y,.008,BRASS)
    k.ring(b-.012*Y,X,.02,.004,STEEL,22)
    k.shaft(base+.048*Y+.02*Z,base+.089*Y+.02*Z,.009,SLATE)


def field_details(k):
    # Rubber angle stops leave the lid and the inspection number unobscured.
    o = np.asarray(MOUNTS['SM_LaunchCase'])-DATUM
    for sx in (-1,1):
        for sy in (-1,1):
            p = o+sx*.167*X+sy*.217*Y
            k.box(p+.017*Z,(.026,.079,.041),.008,TYRE)
            k.box(p+.023*X*sx+.005*Z,(.052,.08,.012),.005,CAST)
            for i in (-1,1):
                k.bolt(p+.035*X*sx+.025*i*Y+.011*Z,r=.005)
    # Bright edges, a few stale fastener runs, hatch and ladder wear.
    rng = np.random.default_rng(907)
    for j in range(58):
        x = rng.choice([-.97,-1.23,.12,-1.805,1.08])+rng.normal(0,.073)
        p = washboard(x,-1 if j<49 else 1)+rng.uniform(-.031,.031)*Y
        dz = lines(x+.001)[1]-lines(x)[1]
        k.box(p,(rng.uniform(.007,.044),.0025,.0015),.00055,
              LINER if j%4 else CAST,(0,-np.degrees(np.arctan(dz/.001)),rng.uniform(-14,14)),2)
    for side in (-1,1):
        # Contrasting sacrificial scuff pads along the outside chine.
        x = np.linspace(-2.208,2.38,122)
        w,h,ch,ke,q = lines(x)
        for t in (.51,.926):
            path = np.c_[x,side*w*q*t,mix(ke,ch,t*(1.17-.17*t))]
            k.cord(path,.014*sat((2.8-x)*.88),SLATE,9,1,width=1.36)
        # Recessed drain collars beside the transom.
        p = np.array([-2.25,side*.645,.196])
        k.shaft(p+.003*X,p-.009*X,.034,CAST,n=24)
        k.shaft(p-.009*X,p-.012*X,.022,INK,n=20)
        k.ring(p-.012*X,X,.022,.003,BRASS,24,7)



def handset(k):
    # Rubberised portable radio in a bolted drop-in holster; blank dark
    # screen. The short whip sits clear of the binnacle rail.
    c = np.array([.376,-.032,1.061])
    k.box(c+.041*Y,(.138,.039,.232),.017,CAST)
    k.box(c,(.096,.058,.191),.019,TYRE,N=4)
    k.box(c-.032*Y+.041*Z,(.084,.019,.082),.009,INK)
    k.box(c-.043*Y+.049*Z,(.065,.005,.033),.002,('516557',.27,.15,.13))
    for i in range(-2,3):
        k.box(c-.043*Y+.014*X*i+.016*Z,(.011,.008,.011),.003,RED if i==-2 else CAST,N=2)
    for i in range(7):
        k.box(c-.029*Y-(.008+.006*i)*Z,(.071,.009,.003),.001,INK,N=2)
    for i in (-1,1):
        for j in (-1,1):
            k.bolt(c+.052*i*X+.096*j*Z-.011*Y,-Y,.006)
    k.box(c-.077*Z,(.115,.084,.049),.011,SLATE)
    k.box(c-.077*Z-.043*Y,(.077,.006,.02),.002,HONEY,N=2)
    o = c+.091*Z-.025*X
    k.shaft(o,o+.044*Z,.011,INK,.008)
    k.shaft(o+.036*Z,o+.289*Z+.014*X,.007,TYRE,.004)
    k.shaft(o+.274*Z+.013*X,o+.291*Z+.014*X,.005,INK)
    k.shaft(o+.048*X,o+.048*X+.023*Z,.014,INK,n=24,grip=.09)
    k.cord([c+.047*X,c+.077*X-.036*Z,c+.072*X-.168*Z,c+.041*X-.22*Z,
            c+.028*X-.219*Z+.027*Y,c+.028*X-.213*Z+.064*Y],.0042,INK,9,7)
    k.shaft(c+.028*X-.213*Z+.039*Y,c+.028*X-.213*Z+.069*Y,.013,CAST)
    # Hinged access panel below, with finger pull and mismatched hinges.
    c = np.array([.442,.035,.49])
    k.box(c,(.414,.027,.378),.013,LINER)
    k.box(c-.013*Y,(.382,.01,.345),.005,TYRE)
    k.box(c-.019*Y,(.368,.014,.331),.007,GEL)
    for s in (-1,1):
        p = c+.186*X-.029*Y+s*.115*Z
        k.box(p,(.051,.012,.056),.005,CAST if s>0 else STEEL)
        k.shaft(p-.031*Z-.007*Y,p+.031*Z-.007*Y,.006,CAST,n=12)
        k.bolt(p-.016*X-.006*Y,-Y,.005)
        k.bolt(p+.016*X-.006*Y,-Y,.005)
    p = c-.131*X-.029*Y
    k.shaft(p+.007*Y,p-.006*Y,.027,CAST,n=24)
    k.shaft(p-.006*Y,p-.009*Y,.022,INK,n=24)
    k.box(p-.01*Y,(.034,.009,.011),.003,STEEL)


def topsides_wear(k):
    # Chips in the enamel are narrow tapering strokes following the actual
    # flare, concentrated under the fender, boarding gear and two old repairs.
    rng = np.random.default_rng(1168)
    for side in (-1,1):
        clusters = [(-1.28,.813),(-.74,.787),(.087,.706),(.14,.612),(-1.92,.574),
                    (1.43,.767),(1.54,.352)] if side<0 else [(-.765,.821),(-1.3,.57),
                    (-1.88,.705),(1.814,.765)]
        for x0,u0 in clusters:
            for i in range(14):
                x = x0+rng.normal(0,.085)
                u = u0+rng.normal(0,.043)
                if not (-2.15<x<2.1 and .18<u<.895):
                    continue
                t = np.linspace(-1,1,7)[:,None]
                x = x+t*rng.uniform(.009,.058)
                width = rng.uniform(.0015,.0085)*(.17+.86*(1-t*t))*rng.uniform(.45,1.5,t.shape)
                u = u+t*rng.uniform(-.011,.016)+width*np.array([-1.,1.])
                w,h,ch,_,q = lines(x)
                y = w*mix(q,1.,u*(1.28-.28*u))
                coat = GEL if u0>.68 and i%3 else (LINER if i%4 else CAST)
                k.panel(x,side*(y+.00078+.000035*i),mix(ch,h,u),coat,-side)


def tarnish(k):
    # Warm brown pinpricks around fittings, magnesium bloom and a few
    # polished contact zones. Leave intact material on the radio screen.
    for p,_,_,uv,c in k.parts:
        if uv[0,0]<.3 or len(p)<12:
            continue
        x,y,z = p.T
        salt = mottle(41*x+13*y,21*z+42*y)
        bright = mottle(29*x-8*z,47*y+21*z)
        loss = sat((salt-.57)*4.3)*sat((bright-.48)*3)
        c[:,:3] *= (.92+.16*bright)[:,None]
        c[:,:3] = mix(c[:,:3],srgb('895132'),(.51*loss)[:,None])
        c[:,3] = sat(c[:,3]+.19*loss)
        uv[:,0] *= 1.-.49*loss


def build(lib):
    k = Yard()
    shell(k)
    topsides_wear(k)
    for p,*_ in k.parts:
        p += DATUM
    k.write(lib,'SM_Launch')
    fit, motor, screw, lift = Yard(), Yard(), Yard(), Yard()
    console(fit)
    bracket(fit)
    engine(motor)
    propeller(screw)
    locker(fit)
    tanks(fit)
    ladder(fit,lift)
    deck(fit)
    rails(fit)
    mooring(fit)
    reel(fit)
    field_details(fit)
    handset(fit)
    tarnish(fit)
    for p,*_ in fit.parts:
        p += DATUM
    fit.write(lib,'SM_LaunchFit')
    controls(lib)
    camera_case(lib)
    instruments(lib)
    for moving,name in [(motor,'SM_LaunchMotor'),(screw,'SM_LaunchScrew'),
                        (lift,'SM_LaunchLift')]:
        tarnish(moving)
        for p,*_ in moving.parts:
            p += DATUM-MOUNTS[name]
        moving.write(lib,name)


if __name__ == '__main__':
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='New or empty transfer directory')
    target = parser.parse_args().output
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        parser.error('output must be new or empty')
    inventory = Assets(target)
    build(inventory)
    inventory.commit()