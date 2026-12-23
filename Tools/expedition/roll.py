"""Opening survey case, dial and compact optical outfit. Metres, +Z up.

The tub retains the launch mount. The lid and each instance of the draw
catch turn about local Y. The camera looks along +X. The removable dial's
obverse faces +Z, with the primary index along +X.
"""
import numpy as np
from scipy.spatial import Delaunay
from assets import Assets, block, mesh
from hardware import basis, srgb
from launch import (Yard, scuff, identification, X, Y, Z, INK, TYRE, STEEL,
                    CAST, BONE, LINER, HONEY, BRASS, SLATE, mottle)


PAINT = ('ce7431', .58, .04, .48)
OCHRE = ('d98c41', .51, .03, .45)
FOAM = ('374044', .91, .01, .61)
CUT = ('23292b', .89, .01, .46)
RUBBER = ('1c2221', .72, .01, .39)
BLACK = ('101617', .47, .24, .24)
ALLOY = ('c3c6b8', .32, .77, .31)
BRONZE = ('936534', .39, .75, .55)
GOLD = ('d7ab62', .32, .76, .35)
ENAMEL = ('eedeb1', .56, .06, .27)
OXIDE = ('b5391d', .49, .08, .42)
LEAD = ('555046', .74, .06, .32)
SMOKE = ('30575b', .22, .21, .14)
ICE = ('77aeab', .21, .18, .16)
EDGE = ('b2d8ca', .19, .29, .17)
TAU = np.pi*2
HINGE = np.array([.184, 0., .1575])
CATCH = np.array([-.193, 0., .104])
CAMERA = np.array([0., 0., .078])
DISK = np.array([0., 0., .176])


def mm(x):
    return np.asarray(x, dtype=float)*.001


def roundrect(x, y, r, n=10, straight=1):
    path = []
    for i, (a, b) in enumerate(((x-r, y-r), (r-x, y-r), (r-x, r-y), (x-r, r-y))):
        t = np.linspace(i, i+1, n)*TAU/4
        arc = np.c_[a+r*np.cos(t), b+r*np.sin(t)]
        if path:
            path.extend(np.linspace(path[-1], arc[0], straight+1)[1:-1])
        path.extend(arc)
    path.extend(np.linspace(path[-1], path[0], straight+1)[1:-1])
    return np.asarray(path)


def circle(r, n=96, x=0, y=0):
    t = np.arange(n)*TAU/n
    return np.c_[x+r*np.cos(t), y+r*np.sin(t)]


class Bench(Yard):
    """Millimetre tooling on the same transfer stock as the launch."""
    def pad(self, o, size, r, col, angle=None, n=3):
        self.box(mm(o), mm(size), r*.001, col, angle, n)

    def pin(self, a, b, r, col, n=24, grip=0):
        self.shaft(mm(a), mm(b), r*.001, col, n=n, grip=grip)

    def rim(self, o, axis, r, w, col, n=72, sides=8):
        self.ring(mm(o), axis, r*.001, w*.001, col, n, sides)

    def bore(self, o, axis, profile, col, n=64, grip=0):
        self.lathe(mm(o), axis, mm(profile), col, n, grip)

    def border(self, rows, col, reverse=False, n=10):
        # Stations run up an exterior wall, over the lip and down inside.
        rings = [np.c_[roundrect(x, y, r, n), np.full(n*4, z)] for z,x,y,r in rows]
        self.band(rings, col, reverse)

    def band(self, rings, col, reverse=False):
        p = mm([np.vstack([a, a[0]]) for a in rings])
        lengths = np.linalg.norm(np.diff(p[0], axis=0), axis=1)
        u = np.broadcast_to(np.r_[0, lengths.cumsum()], p.shape[:2])
        v = np.linalg.norm(np.diff(p, axis=0), axis=2).cumsum(axis=0)
        uv = np.stack([u, np.vstack([np.zeros_like(u[0]), v])], -1)*8
        self.panel(*np.moveaxis(p, 2, 0), col, 1 if reverse else -1, uv=uv)

    def shift(self, centre):
        for p,*_ in self.parts:
            p -= centre

    def screw(self, o, axis, r, twist=0, col=STEEL):
        o = np.array(o)
        self.pin(o-axis*r*.27, o+axis*r*.24, r, col, 16)
        a, b, _ = basis(axis)
        v = (a*np.cos(twist)+b*np.sin(twist))*r*.66
        q = o+axis*r*.235
        self.pin(q-v, q+v, r*.088, BLACK, 7)


def bedding(k):
    # One continuous die-cut liner, including two thumb reliefs. The four
    # rear pads of the camera bear on the 34 mm lower layer, not the finder.
    k.mould([(.015,-.143,.143,0,.207,.026),(.034,-.149,.149,0,.213,.027)], CUT, 10)
    def well(x,y,r,z,scoop=0):
        p = roundrect(x,y,r,8,36)
        u = np.clip(1.-(p[:,0]/32)**2, 0, 1)
        p[:,1] += np.sign(p[:,1])*scoop*u**1.5
        return np.c_[p, z+u*0]
    k.band([well(148,212,27,33), well(155,220,30,125), well(154,219,29,130),
            well(151,216,28,131)], FOAM)
    outer = well(151,216,28,131)
    inner = well(79,110,15,131,28)
    rings = []
    for a in np.linspace(0,1,32):
        p = (1-a)*outer+a*inner
        x,y = p[:,:2].T
        p[:,2] += .75*np.sin(np.pi*a)*(mottle(x*.094,y*.094)-.5)
        rings.append(p)
    k.band(rings, FOAM)
    p,_,_,_,c = k.parts[-1]
    x,y = p[:,:2].T
    c[:,:3] *= (.81+.32*mottle(115*x,97*y)+.16*mottle(239*x,220*y))[:,None]
    k.band([inner, well(76,107,13,129,28), well(75,106,12,126,28),
            well(75,106,12,86,26), well(75,106,12,33)], CUT)
    # Graded support steps alongside the film back.
    for s in (-1,1):
        k.pad((s*64,0,50),(23,143,33),3,FOAM)
        k.pad((0,s*97,44),(73,17,21),3,FOAM)


def hinges(body, lid, y):
    # Bored centre knuckle between stationary ears, with a continuous pin.
    body.pin((184,y-48,157.5),(184,y+48,157.5),4.6,BRASS)
    for s in (-1,1):
        v = y+33*s
        body.pad((170,v,136),(33,22,23),4,PAINT)
        body.pad((181,v,144),(18,22,23),4,TYRE)
        body.pin((184,v-12,157.5),(184,v+12,157.5),10,TYRE)
        body.pin((184,y+45*s,157.5),(184,y+48.5*s,157.5),6.1,ALLOY,12)
    lid.pad((170,y,178),(30,37,16),4,OCHRE)
    lid.pad((178,y,173),(12,37,20),3,TYRE)
    lid.bore((184,y-20,157.5),Y,[(0,5),(0,9),(.9,10),(39.1,10),(40,9),
                              (40,5),(39,4.95),(1,4.95),(0,5)],TYRE,32)


def catches(body, lid, y):
    # The upper roller belongs to the cover; the draw tongue pivots on the
    # lower pin. Leave clearance on both sides for the entire release arc.
    body.pad((-166,y,113),(23,69,55),7,TYRE)
    body.pin((-193,y-35,104),(-193,y+35,104),4,STEEL)
    for s in (-1,1):
        u = y+30*s
        body.pad((-181,u,104),(32,9,24),4,TYRE)
        body.pin((-193,u-4.6,104),(-193,u+4.6,104),7,CAST)
        body.screw((-197,u,112),-X,2.4,s)
    lid.pad((-170,y,176),(22,69,32),6,TYRE)
    lid.pad((-182,y,176),(9,45,20),4,INK)
    lid.pin((-182,y-34,173),(-182,y+34,173),5,STEEL)


def tongue(k):
    # Local zero is the captured axle. One mesh is instanced twice.
    k.bore((0,-24.5,0),Y,[(0,4.35),(0,7),(1,8),(48,8),(49,7),
                          (49,4.35),(48,4.3),(1,4.3),(0,4.35)],INK,28)
    k.pad((-2,0,42),(10,48,73),4,INK)
    k.pad((-7,0,40),(6,39,62),2.6,CAST)
    k.pad((-10,0,33),(6,28,40),2.7,TYRE)
    for z in range(21,51,6):
        k.pad((-13,0,z),(2,23,2.5),.9,INK,n=2)
    k.pad((-6,0,78),(15,47,10),3,INK)
    for s in (-1,1):
        # Rolled return over each end of the upper latch pin.
        a = np.linspace(0,1.37,14)
        path = np.c_[11-6.72*np.cos(a),np.full(len(a),s*25.8),69+6.72*np.sin(a)]
        k.cord(mm(path),.0015,STEEL,10,1,width=1.55)
        k.pad(path[-1],(2,4.6,3),.95,STEEL,(0,-11,0),3)
        k.pad((.2,s*23.4,69),(7.8,6,6),1.25,CAST)
        k.screw((-10,s*13,63),-X,2.6,s*.53)
        k.pad((-3,s*21,41),(7,4,68),1.6,SLATE)
    k.pad((-14,0,78),(3,39,6),1.35,TYRE)


def case(body, lid):
    # Retain the tapered launch tub, external ribs and field plate. Neither
    # the shell nor its seal spans the mouth of the lower tray.
    body.mould([(.006,-.133,.133,0,.197,.028),(.014,-.148,.148,0,.212,.031),
                (.035,-.155,.155,0,.219,.032),(.131,-.162,.162,0,.227,.034),
                (.148,-.16,.16,0,.225,.032)],PAINT,8,scuff,(True,False))
    body.border([(15,142,206,25),(35,149,213,27),(131,156,221,30),
                 (148,155,220,29)],PAINT,True)
    body.border([(140,159,224,31),(140,166,231,36),(149,169,234,39),
                 (155,169,234,39),(157.5,166,231,36),(157.5,157,222,31),
                 (156,154,219,28),(145,154,219,28),(143,156,221,29)],INK)
    lid.mould([(.1575,-.168,.168,0,.233,.038),(.169,-.171,.171,0,.236,.041),
               (.18,-.17,.17,0,.235,.04),(.187,-.163,.163,0,.228,.033),
               (.211,-.156,.156,0,.221,.033),(.22,-.144,.144,0,.209,.029),
               (.222,-.133,.133,0,.198,.027)],OCHRE,8,scuff)
    lid.border([(157.5,168,233,38),(157.5,158,223,31),(159,155,220,28),
                (182,154,219,29),(209,147,212,27)],OCHRE,True)
    for side in (-1,1):
        for x in (-.117,.117):
            body.box((x,.17*side,.008),(.061,.083,.016),.007,TYRE)
            body.box((x,.223*side,.08),(.03,.024,.131),.01,OCHRE)
        for y in (.145,.185):
            lid.box((0,y*side,.221),(.281,.019,.016),.007,PAINT)
        hinges(body,lid,side*146)
        catches(body,lid,side*146)
        c = np.array([-.174,side*.074,.124])
        body.box(c,(.036,.031,.034),.011,INK)
        body.bolt(c-.018*X,-X,r=.008)
        body.shaft(c-.008*X,c-.008*X-.065*Z,.009,CAST)
    body.shaft((-.182,-.079,.059),(-.182,.079,.059),.015,TYRE,n=20)
    for i in range(-4,5):
        body.ring((-.182,.016*i,.059),Y,.0145,.0018,INK,18,6)
    body.shaft((-.16,0,.121),(-.18,0,.121),.022,INK,n=28)
    body.shaft((-.179,0,.121),(-.187,0,.121),.014,CAST,n=24,grip=.074)
    rng = np.random.default_rng(26)
    for i in range(24):
        x = rng.uniform(-.116,.116)
        y = rng.choice([-.185,-.145,.145,.185])+rng.uniform(-.005,.005)
        lid.box((x,y,.229),(.012*rng.uniform(.25,1.4),.0014,.0008),.00032,
                HONEY if i%3 else LINER,(0,0,rng.uniform(-30,20)),2)
    identification(lid)
    bedding(body)
    cushion(lid)
    lid.shift(HINGE)


def cushion(k):
    # A scalloped foam lid with a circular friction cup, two finger hollows
    # and a dark liner visible through the removable brass plate.
    n = 256
    v = circle(1,n)
    x,y = v.T
    r = np.minimum(151/np.maximum(abs(x),.01),216/np.maximum(abs(y),.01))
    r -= 15*np.exp(-((np.abs(x*r)-151)**2+(np.abs(y*r)-216)**2)/850)
    hole = 93+22*abs(y)**68
    def row(u,z):
        return np.c_[x*u,y*u,z+0*x]
    foam = [row(r,193), row(r,171)]
    for t in np.linspace(0,1,64):
        u = r+(hole-r)*t
        # Convoluted foam: rows of low domes set between each other. Deeper, or
        # square on, a low sun turns it into a chessboard.
        wave = [np.cos(.330*(x*u*np.cos(a)+y*u*np.sin(a))) for a in (.12, .12+TAU/6, .12+TAU/3)]
        flute = .62*(sum(wave)-.4)
        foam.append(row(u,168+np.sin(t*np.pi)**.32*flute))
    k.band(foam,FOAM,True)
    p,_,_,_,c = k.parts[-1]
    a,b,h = (p*1000).T
    c[:,:3] *= (1.0+.23*mottle(a*.19,b*.19)-.05*np.clip(h-168,-3,3))[:,None]
    k.band([row(hole,168),row(hole-2,170),row(hole-2,189)],CUT,True)
    k.mould([(.189,-.154,.154,0,.219,.029),(.207,-.148,.148,0,.213,.027)],
            CUT,10,lids=(True,False))
    k.rim((0,0,187.8),Z,40,1.8,TYRE,112)
    for a in np.linspace(0,TAU,8,endpoint=False)+TAU/16:
        k.pad((92*np.cos(a),92*np.sin(a),179),(6,14,12),2,RUBBER,(0,0,np.degrees(a)))


def wedge(k, xy, z, col):
    p = mm([[x,y,z] for x,y in xy])
    ids = np.arange(1,len(p)-1)
    t = np.c_[ids*0, ids, ids+1]
    if np.cross(p[1]-p[0],p[2]-p[0])[2] < 0:
        t = t[:,[0,2,1]]
    k.add(p,t,col,p[:,:2]*12)


def stroke(k, points, width, z, col, rng=None):
    xy = np.asarray(points, dtype=float)
    d = np.gradient(xy, axis=0)
    tangent = d/np.linalg.norm(d,axis=1)[:,None]
    perp = tangent[:,::-1]*[-1,1]
    t = np.linspace(0,1,len(xy))
    w = width*(.36+.64*np.sin(t*np.pi)**.32)
    if rng is not None:
        w *= rng.uniform(.72,1.22,len(w))
        xy += perp*rng.normal(0,.12,(len(w),1))
    path = xy[:,None,:]+perp[:,None,:]*w[:,None,None]*np.array([-.5,.5])[None,:,None]
    k.panel(*np.moveaxis(mm(path),2,0),z*.001,col,uv=mm(path)*9)


def glass(k, o, radius, depth):
    # The meniscus is opaque. Tint deepens toward the iris; the outer edge
    # picks up the colour of the heavy green port and violet antireflection.
    r,a = np.meshgrid(np.linspace(1,.01,36), np.linspace(0,TAU,97), indexing='ij')
    x,y = np.cos(a)*r,np.sin(a)*r
    p = np.stack([radius*x,radius*y,depth*(1.-r*r)],-1)+o
    k.panel(*np.moveaxis(mm(p),2,0),('152f39',.137,.32,.035),-1,uv=mm(p[...,:2])*6)
    c = k.parts[-1][-1].reshape(*x.shape,4)
    def bloom(x0,y0,dx,dy):
        return np.exp(-((x-x0)/dx)**2-((y-y0)/dy)**2)
    iris = np.clip((r-.31)*42,0,1)
    iris *= .62+.23*np.cos(8*a+14*r)+.1*np.cos(73*a+23*r)
    fall = np.clip((1-r)*9,0,1)
    shine = np.exp(-((r-.78)/.09)**2)*(.5-.5*np.cos(a+.6))**4
    c[...,:3] = (srgb('09121a')+iris[...,None]*fall[...,None]*srgb('193b40')
                 +shine[...,None]*srgb('498482')+bloom(.57,-.25,.25,.13)[...,None]*srgb('658590')
                 +bloom(-.3,.27,.25,.21)[...,None]*srgb('443957')
                 +bloom(.49,-.29,.072,.054)[...,None]*srgb('cadacf'))
    k.pin(o-.25*Z,o+depth*Z,.34,('09121a',.14,.32,.035),12)


def optic(k):
    o = np.array([4.,-5.,0.])
    def z(h): return o+h*Z
    # Port shoe, slotted bezel, reddish elastomer and coiled retaining seal.
    k.pin(z(31),z(38),46.5,SLATE,96)
    k.pin(z(37),z(41),45,ALLOY,96)
    k.rim(z(40.4),Z,42.8,.63,BRONZE,96)
    for i in range(12):
        a = TAU*i/12
        k.screw(z(41)+40.85*np.array([np.cos(a),np.sin(a),0]),Z,1.6,a*7.7)
    k.pin(z(40),z(48.5),38,SMOKE,96)
    k.rim(z(42.4),Z,37.9,1.26,OXIDE,96)
    a = np.linspace(-.9,3.8*np.pi-.9,197)
    coil = np.c_[37.85*np.cos(a),37.85*np.sin(a),np.linspace(44.3,48.5,len(a))]
    k.cord(mm(coil+o),.00104,RUBBER,10,1)
    for i in (0,-1):
        v = coil[i]+o
        k.pin(v-Z,v+Z,1.29,SLATE,16)
    # Axial knurl interrupted by real, closely spaced circumferential cuts.
    k.pin(z(47),z(62.5),36.4,BLACK,96)
    k.bore(o,Z,[(48.1,36),(48.8,37.1),(49.4,37.3),(58.6,37.3),(59.2,37.1),
                (59.6,36)],RUBBER,256,.018)
    for h in (60.1,61.65):
        k.rim(z(h),Z,36.45,.54,CAST,96)
    k.pin(z(62),z(67),37.2,SLATE,96)
    k.rim(z(62.9),Z,37.1,.46,GOLD,96)
    k.bore(o,Z,[(65,36.3),(66,38),(72.6,38),(74,37.5),(75,36),
                (75,34),(74,33),(69,32.6),(68,31.7)],BLACK,112)
    k.rim(z(74.93),Z,35.65,.42,STEEL,112)
    k.bore(o,Z,[(66,33),(69,33),(69.7,32.4),(69.7,30.5),(67,29),
                (67,27.8),(68.5,27.8),(68.5,26.8),(66.2,26.2)],CAST,96)
    k.rim(z(69.7),Z,31.9,.26,BRASS,96)
    k.rim(z(68.32),Z,27.5,.51,BLACK,96)
    glass(k,z(66),26.6,3.8)
    for i in range(48):
        a = TAU*i/48
        n = X*np.cos(a)+Y*np.sin(a)
        k.pin(z(75)+n*34.1,z(75)+n*(35.15 if i%4 else 35.6),.24,
              BONE if i else OXIDE,7)
    for i in (-1,1):
        k.pad(z(75)+i*34.85*Y,(3.4,1.2,.48),.17,BLACK,n=2)


def port(k, x, y, w, h, z):
    k.pad((x,y,z),(h+5,w+5,4),1.9,SLATE)
    k.pad((x,y,z+1.6),(h+3,w+3,2.4),1.1,ALLOY)
    k.pad((x,y,z+2.6),(h+1,w+1,1.6),.7,BLACK)
    k.pad((x,y,z+3.45),(h-1,w-1,.8),.37,('1f3a43',.13,.37,.09))
    k.pad((x-h*.28,y-w*.15,z+3.82),(h*.11,w*.48,.18),.08,ICE,n=2)


def controls(k):
    # Two tall fluted shafts pass through the top. Each has a seal,
    # calibrated shoulder, raised driver and a scored indicator.
    for i,y in enumerate((-53,43)):
        r = 12 if i else 13.5
        o = np.array([-50.,y,5.])
        k.pin(o+X,o-5*X,r+1.6,CAST,40)
        k.rim(o-5*X,X,r-.9,1.32,RUBBER,48)
        k.pin(o-4*X,o-9*X,r-3,ALLOY,36)
        k.pin(o-8*X,o-16*X,r,BLACK if i else ALLOY,112,.042)
        k.pin(o-15.6*X,o-17.5*X,r*.86,SLATE,44)
        k.pin(o-17*X,o-18.2*X,r*.51,ALLOY,32)
        for j in range(20):
            v = np.cos(j*TAU/20)*Y+np.sin(j*TAU/20)*Z
            c = o-17.5*X
            k.pin(c+v*r*.58,c+v*r*(.83 if not j%5 else .74),.24,BONE if j else OXIDE,7)
        k.screw(o-18.2*X,-X,3.1,-.45+i)
    o = np.array([-50.,65.,17.])
    k.pin(o+3*X,o-6*X,7.9,SLATE,32)
    k.rim(o-6*X,X,6.1,1,GOLD,32)
    k.pin(o-6*X,o-12*X,4,ALLOY,24)
    k.pin(o-11.6*X,o-15*X,8.2,OXIDE,36)
    k.pin(o-14.9*X,o-15.7*X,6.7,('e37939',.4,.15,.41),32)
    k.pad((-51,0,3),(5,30,25),2,CAST)
    for s in (-1,1):
        k.pad((-54,s*12,3),(4,4,23),1,ALLOY)
        k.pad((-55.3,s*10,3),(2,6,23),.7,STEEL)
    k.pin((-52,0,4),(-54,0,4),4,BLACK,20)
    k.pin((-53,0,4),(-54.5,0,4),2,GOLD,20)


def clamps(k):
    for s in (-1,1):
        # Folded metal bail and an over-centre tab bridge the two halves.
        for i in (-1,1):
            x = i*26
            k.pad((x,s*84,-1),(27,5,39),2,SLATE)
            k.pad((x,s*87,-7),(18,5,24),2,STEEL)
            k.pad((x,s*90,-6),(11,3,17),1.3,CAST)
            k.pad((x,s*87,15),(21,6,9),2,ALLOY)
            for z in (-16,15):
                k.pin((x-13,s*89,z),(x+13,s*89,z),2.6,STEEL,18)
            for j in (-1,1):
                v = x+j*10
                k.cord(mm([(v,s*89,-15),(v,s*92,0),(v,s*89,15)]),.0014,ALLOY,9,5)
            k.screw(np.array([x,s*91.5,-8]),s*Y,2.4,s*i)
        k.pad((0,s*85,18),(14,7,12),2,CAST)
        k.rim((0,s*92,18),Z,6,1.7,ALLOY,36)
    # Sealed tripod socket and flash sync connection with a knurled cap.
    k.pin((48,0,3),(55,0,3),13,SLATE,48)
    k.pin((54,0,3),(55.7,0,3),9,BRASS,32)
    k.pin((55.4,0,3),(56,0,3),4.4,BLACK,24)
    k.rim((55.9,0,3),X,4.35,.35,GOLD,32)
    k.pin((49,-49,7),(58,-49,7),8.5,CAST,32)
    k.pin((56,-49,7),(64,-49,7),9.2,BLACK,64,.06)
    k.rim((57,-49,7),X,9,.64,OXIDE,48)
    k.screw(np.array([64,-49,7]),X,4,.93)


def camera(k):
    # Modelled on its back. Thick green edges turn pale where the front
    # and rear pressure flanges are polished. No alpha blending or screen.
    k.pad((0,0,2),(101,166,60),11,SMOKE,n=5)
    for z,col,w in [(-18,ICE,7),(-12.9,RUBBER,3.4),(-8.1,ICE,6.6)]:
        k.mould([((z-w/2)*.001,-.051,.051,0,.084,.013),
                 (z*.001,-.052,.052,0,.085,.014),
                 ((z+w/2)*.001,-.051,.051,0,.084,.013)],col,12,lids=(False,False))
    k.border([(-21.5,51,84,13),(-21.5,48,81,12)],ICE,True)
    k.border([(-4.8,51,84,13),(-4.8,48,81,12)],ICE)
    k.border([(19,50,82.5,12),(26,50,82.5,12),(32,47,80,10),
              (34,44,77,9),(34,42,75,8)],ICE)
    k.border([(32.6,46.6,79.7,10),(33.8,44.5,77.5,9),(34.5,43,76,8)],EDGE)
    # Tint concentrates on the deep flanks. A pale reflected seam follows
    # the outer moulding; cloudy flecks are restricted to exposed corners.
    for p,_,_,_,rgba in k.parts:
        x,y,h = (p*1000).T
        wear = np.clip((abs(y)+abs(x)-100)/20,0,1)*mottle(.21*x,.23*h)
        milky = np.maximum(0,np.cos((h-24)*.35))**6
        rgba[:,:3] *= (.86+.2*mottle(.12*y,.16*x)+.13*milky)[:,None]
        rgba[:,:3] += (wear*.17)[:,None]*srgb('dae4cf')
        rgba[:,3] += .11*wear
    k.pad((0,0,29),(89,155,9),4,('364e4f',.28,.19,.28))
    k.pad((-30,0,32),(25,147,5),2,('b7c8bc',.32,.52,.32))
    k.pad((9,0,32),(53,149,5),2,('203132',.47,.15,.52))
    k.pad((39,0,32),(6,143,5),2,STEEL)
    k.pad((-16,0,34),(2,143,1.8),.7,GOLD)
    # Separated range window and finder. The right-hand grip is ribbed,
    # with a mechanical self-timer and a worn amber release detent.
    port(k,-29,-56,22,12,35)
    port(k,-29,41,12,10,35)
    k.pad((5,61,34),(67,26,13),6,RUBBER)
    for i in range(-4,5):
        k.pad((6+6.6*i,61,40.4),(2.6,19-.22*i*i,2),.9,('394642',.63,.02,.43))
    for x in (-37,37):
        for y in (-70,70):
            k.screw(np.array([x,y,34.4]),Z,2.35,x*y*.017)
    k.pin((8,-62,33),(8,-62,38),8.1,ALLOY,36)
    k.pad((15,-65,38),(21,5,3),1.4,CAST,(0,0,-23))
    k.pin((8,-62,37),(8,-62,40.2),4,OXIDE,24)
    k.pin((-6,-61,34),(-6,-61,36),3.1,BRASS)
    optic(k)
    controls(k)
    clamps(k)
    # Rear film door, off-centre eye cup, counter, service screws and feet.
    k.pad((0,0,-27),(96,157,11),5,ICE,n=4)
    k.pad((0,0,-31),(88,148,6),2.8,SLATE)
    k.pad((6,0,-34),(57,126,3),1.3,RUBBER)
    k.pad((7,-5,-35),(49,105,2),.9,('293b39',.62,.02,.58))
    k.pad((-29,-43,-35),(22,34,7),3,BLACK)
    k.pad((-29,-43,-38),(18,28,5),2.3,RUBBER)
    k.pad((-29,-43,-40),(12,19,2),.95,CAST)
    k.pad((-29,-43,-41),(9,16,1.4),.6,('1a3342',.13,.44,.07))
    k.pad((-31,-46,-41.7),(1,6,.22),.09,ICE,n=2)
    k.pin((-29,33,-33),(-29,33,-36),7.3,STEEL,36)
    k.pin((-29,33,-35),(-29,33,-37),5.9,BLACK,36)
    for i in range(12):
        a = TAU*i/12
        c = [-29+4.4*np.cos(a),33+4.4*np.sin(a),-37]
        k.pin(c,c-.35*Z,.52,BONE if i else OXIDE,9)
    for i in (-1,1):
        for s in (-1,1):
            k.pin((i*33,s*65,-32),(i*33,s*65,-44),7.9,RUBBER,28)
            k.screw(np.array([i*38,s*20,-34]),-Z,2.2,i*s)
    for x in (-13,27):
        k.pad((x,-5,-36),(1.6,96,.77),.35,SLATE)
    for j in range(17):
        k.pad((7,-48+5.25*j,-36),(31,.75,.49),.21,('384845',.63,.02,.57),n=2)
    k.pad((4,57,-35),(39,7,3),1.4,CAST)
    for x in (-9,17):
        k.screw(np.array([x,57,-36.5]),-Z,1.85,x*.4)
    # Localised rubs on the plate and the forward edges of the pressure rim.
    rng = np.random.default_rng(358)
    for i in range(52):
        x,y = rng.choice([-1,1])*rng.uniform(38.1,39.8),rng.uniform(-61,61)
        k.pad((x,y,34.51),(.28,rng.uniform(1,6),.17),.075,
              ICE if i%3 else LINER,(0,0,rng.uniform(-33,33)),2)
    for i in range(23):
        a = rng.uniform(0,TAU)
        k.pad((4+35.96*np.cos(a),-5+35.96*np.sin(a),74.92),(.57,rng.uniform(.8,3.6),.24),
              .09,CAST if i%4 else GOLD,(0,0,np.degrees(a)+rng.uniform(-21,21)),2)
    for i in range(18):
        y = rng.choice([-1,1])*rng.uniform(23,66)
        k.pad((-50.49,y,rng.uniform(-2,17)),(.24,rng.uniform(1,6),.42),.095,
              EDGE if i%4 else STEEL,(rng.uniform(-32,26),0,0),2)
    k.turn(np.zeros(3),(0,90,0))


def plate(k, rim, holes, z, col, reverse=False):
    # Triangulate only the material between the actual apertures. Convex
    # circular holes have no interior samples, so their boundary edges are
    # Delaunay. Verify rather than silently bridging an edge on a rebuild.
    loops = [rim,*holes]
    xy = np.vstack(loops)
    t = Delaunay(xy).simplices
    centre = xy[t].mean(axis=1)
    keep = np.ones(len(t),bool)
    for hole in holes:
        v = hole.mean(axis=0)
        keep &= np.linalg.norm(centre-v,axis=1)>np.linalg.norm(hole[0]-v)
    t = t[keep]
    edges = np.sort(np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1)
    edge, counts = np.unique(edges,axis=0,return_counts=True)
    boundary = set(map(tuple,edge[counts==1]))
    first = 0
    for loop in loops:
        for i in range(len(loop)):
            boundary.remove(tuple(sorted((first+i,first+(i+1)%len(loop)))))
        first += len(loop)
    assert not boundary
    k.add(mm(np.c_[xy,np.full(len(xy),z)]),t[:,[0,2,1]] if reverse else t,col,mm(xy)*9)


def insert(k):
    # The cream scale and brass shoulder share a single cut profile. One
    # split at the shoulder picks out an observed bearing between the ticks.
    centres = [circle(61,16)[i] for i in (-1,0,1)]
    holes = [circle(5.1,40,*q) for q in centres]
    plate(k,circle(78,192),holes,0,ENAMEL)
    plate(k,circle(78,192),holes,-10,BRONZE,True)
    def lip(r,h):
        b = circle(r,192)
        b[24] *= (r-7.7)/r
        b[[23,25]] *= (r-1.6)/r
        return np.c_[b,np.full(len(b),h)]
    def ring(r,h): return np.c_[circle(r,192), np.full(192,h)]
    k.band([ring(78,-10),ring(79,-10),lip(88.8,-9.6),lip(89,-8.6),
            lip(89,-.75),lip(88.5,.4),lip(87,1.3),ring(80,1.3),ring(78,0)],GOLD)
    for i,(x,y) in enumerate(centres):
        def edge(r,h): return np.c_[circle(r,40,x,y),np.full(40,h)]
        k.band([edge(5.1,0),edge(4.5,-.4),edge(4.5,-9.4),edge(5.1,-10)],BRONZE)
        k.rim((x,y,.04),Z,5.75,.62,BRASS,40)
        k.rim((x,y,.04),Z,6.65,.26,LEAD,40,6)
        k.rim((x,y,-10),Z,5.7,.45,GOLD,40,6)
    k.rim((0,0,.03),Z,77.4,.51,BRONZE,144)
    k.rim((0,0,.02),Z,68.4,.28,LEAD,128,6)
    k.rim((0,0,.02),Z,51.7,.36,BRONZE,128,6)
    k.rim((0,0,.02),Z,49.8,.22,BRONZE,128,6)
    for i in range(120):
        a = TAU*i/120
        ray = X*np.cos(a)+Y*np.sin(a)
        u = 69 if not i%10 else 71 if not i%5 else 73.1
        k.pin(ray*u, ray*76.5, .82 if not i%10 else .46 if not i%5 else .28, INK,7)
        if i%10==0 and i not in (0,10,30,90,110):
            q = np.array([[54,0],[64,-1.7],[64,1.7]])
            if i%30==0: q=np.array([[53,0],[66,-4.5],[62,0],[66,4.5]])
            wedge(k,q@np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]]),.12,SLATE)
    # Paired tide symbols: full water and a low strand at the opposite limb.
    for s in (-1,1):
        u = np.linspace(-7,7,30)
        for j in range(3 if s>0 else 1):
            v = s*(59.6+(j-1)*3.1+.98*np.sin(.76*u))
            stroke(k,np.c_[u,v],1.29,.21,SLATE)
        if s<0:
            wedge(k,[(-4,-63.5),(4,-63.5),(0,-60.3)],.19,BRONZE)
    # Pencil study: twin shoulders, backwash and the gap in the middle.
    rng = np.random.default_rng(116)
    for s in (-1,1):
        for i in range(4):
            y = np.linspace(-34,34,76)
            x = s*(6.6+i*3.1+15*np.exp(-((y+6+s*4)/15)**2)
                   +3*np.sin(.18*y+1.1*s)+.6*np.cos(.56*y+s))
            p = np.c_[x,y]
            stroke(k,p,1.65 if i==0 else .7,.16+i*.06,LEAD if i<2 else ('968769',.79,.02,.35),rng)
        for i in range(11):
            y = rng.uniform(-25,22)
            x = s*(22+12*np.cos(.052*y))
            v = np.linspace(0,1,7)
            stroke(k,np.c_[x+s*v*6,y+v*5],.51,.45+i*.012,('a5997d',.87,.01,.28),rng)
    for i in range(6):
        y = np.linspace(-40,40,75)
        x = -3+1.2*i+1.8*np.sin(.09*y)+np.sin(.18*y+.2*i)
        stroke(k,np.c_[x,y],.7,.44+.032*i,('857556',.8,.03,.35),rng)
    # Pivot and the split-colour direction hand, with a balance tail.
    k.pin((0,0,-.2),(0,0,1.1),11.7,BRONZE,48)
    k.pin((0,0,1),(0,0,2.4),10.4,BLACK,48)
    k.rim((0,0,2.4),Z,8.5,.5,GOLD,48)
    for length,colours in [(49,(INK,GOLD)),(-30,(BRONZE,STEEL))]:
        for s,col in zip((-1,1),colours):
            p = mm([(0,0,3.65),(0,6*s,2.3),(length,0,2.7),(0,0,1.8)])
            faces = np.array([(0,1,2),(0,3,1),(3,2,1),(2,3,0)])
            if s*length>0:
                faces = faces[:,[0,2,1]]
            for f in faces:
                k.add(p[f],np.array([[0,1,2]]),col,p[f,:2]*12)
    k.pin((0,0,2.3),(0,0,4.6),6.4,GOLD,48)
    k.screw(np.array([0,0,4.5]),Z,4,.72,BRONZE)
    # Two distinct red strokes against the enamel, under the split shoulder.
    for a in (.744,.826):
        p = np.linspace(53,67,13)
        stroke(k,np.c_[p*np.cos(a),p*np.sin(a)],2.95,.36,OXIDE,rng)
    for r in (16,18.3,69,74):
        k.rim((0,0,-10),Z,r,.4,GOLD if r!=69 else SLATE,100,6)
    k.pin((0,0,-9.9),(0,0,-10.65),13,BRASS,48)
    k.screw(np.array([0,0,-10.65]),-Z,5,.72)


def build(lib):
    body, lid, catch, outfit, dial = [Bench() for _ in range(5)]
    case(body,lid)
    tongue(catch)
    camera(outfit)
    insert(dial)
    for part,name in [(body,'SM_CaseBody'),(lid,'SM_CaseLid'),(catch,'SM_CaseTongue'),
                      (outfit,'SM_RecoveredCamera'),(dial,'SM_CaseDisk')]:
        part.write(lib,name)


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,help='New or empty transfer directory')
    target = parser.parse_args().output
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        parser.error('output must be new or empty')
    inventory = Assets(target)
    build(inventory)
    inventory.commit()
