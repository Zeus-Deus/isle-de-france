"""Contact recorder at the dry return. Metres in the frame of the passage.

Leave the housing at the origin. Place the hand at PIVOT, unrotated, then
turn about NORMAL. Zero is upright; positive swings clockwise to the reader.
"""
import numpy as np
from scipy.interpolate import CubicSpline
from assets import mesh
from hardware import srgb
from sounder import (Bench, U, R, N, INK, GUM, ENAMEL, SEAM, BRASS, CAST, RIM,
                     BONE, RED, DARK_RED, OCHRE, LEAD, SALT)


# Work in millimetres: up the face, reader's right, out through the bezel.
_y, _p = np.deg2rad([19., 16.])
_right = np.array([-np.sin(_y), np.cos(_y), 0.])
_up = np.array([np.sin(_p)*np.cos(_y), np.sin(_p)*np.sin(_y), np.cos(_p)])
NORMAL = np.cross(_up, _right)
_FRAME = np.stack((_up, _right, NORMAL))
_CENTRE = np.array([101.228, 6.32, 1.60])
_DIAL = -42*R
_PIN = _DIAL-21*U
PIVOT = _CENTRE+(_PIN+6.7*N) @ _FRAME*.001
READ = _CENTRE+(_DIAL+5*N) @ _FRAME*.001
TRAVEL = (-48, 48)

CREAM = ('eedeb1', .56, .06, .38)
BISCUIT = ('c8ad78', .67, .04, .63)
ORANGE = ('e16720', .52, .035, .42)
BLUE = ('21575b', .61, .09, .64)
BOOT = ('212929', .82, .01, .49)


def _emit(lib, k, name, origin):
    p, t, uv, finish, c = map(np.vstack, zip(*k.parts))
    # Angle-weight before translation: keep small turned edges round even
    # on the distant side of the passage, and split at material boundaries.
    a, b, d = p[t].transpose(1, 0, 2)
    face = mesh.unit(np.cross(b-a, d-a))
    normal = np.zeros_like(p)
    for i in range(3):
        x = p[t[:, i]]
        e = mesh.unit(p[t[:, (i+1) % 3]]-x)
        f = mesh.unit(p[t[:, (i+2) % 3]]-x)
        angle = np.arccos(np.clip((e*f).sum(1), -1, 1))
        np.add.at(normal, t[:, i], face*angle[:, None])
    lib.add(name, 'M_SurveyMetal', origin+p @ _FRAME*.001, t, uv=uv, uv1=finish,
            c=c, n=mesh.unit(normal) @ _FRAME, nanite=False, collision=False)


def _bar(y, z):
    # Piecewise-linear iron between the two middle stations. No vertical
    # stand-in: the bars lean across the opening as well as into the cut.
    return np.array([101440., y-36, 1190.])+np.array([-.032, .076, 1.])*(z-1190)


def _jaws(k, at):
    # Coordinates here are passage millimetres. Compression is in the rubber,
    # not in the two cast halves. Leave daylight along the parting line.
    r = 24-.004*(at[2]-1190)
    slope = np.array([-.032, .076, 1.])
    for side in (-1, 1):
        t = np.linspace(-1.555, 1.555, 33)[:, None]+(np.pi if side < 0 else 0)
        q = U*np.cos(t)+R*np.sin(t)
        for inside, outside, h, col in [(r-1.38, 26.4, 15, BOOT), (26, 31.6, 12, CAST)]:
            section = [(inside,-h),(outside-1,-h),(outside,1-h),
                       (outside,h-1),(outside-1,h),(inside,h),(inside,-h)]
            for (a,b),(c,d) in zip(section, section[1:]):
                v = np.stack([q*a+slope*b, q*c+slope*d])
                k.add(at+v, mesh.grid(2,len(t))[:, ::-1], col,
                      np.stack([np.broadcast_to(t[:,0],(2,len(t))),v[...,2]*.013],-1))
            ends = np.array(section[:-1])
            tri = np.array([[0,1,2],[0,2,3],[0,3,4],[0,4,5]])
            for j in (0,-1):
                k.add(at+ends[:,:1]*q[j]+ends[:,1:]*slope,
                      tri[:,::-1] if j else tri, col, ends*.017)
        for i in (-1,1):
            k.box(at+side*6*U+i*36*R, (10,16,19), 1.9, CAST)
        a = at+side*37*R
        k.tube(a-17*U, a+16*U, 2.95, RIM, n=12)
        k.tube(a-16*U, a-10*U, 5.7, BRASS, n=6)
        k.tube(a+10*U, a+17*U, 5.5, SALT, n=6)


def _lead(k, start, end):
    way = np.array([start, start+28*_right, [101203,6546,1604],
                    [101285,6556,1650], [101350,6540,1679], end])
    d = np.r_[0,np.cumsum(np.linalg.norm(np.diff(way,axis=0),axis=1))]
    path = CubicSpline(d, way, bc_type=((1,_right),(1,-R)))
    steps = np.linspace(0,d[-1],289)
    t = mesh.unit(path(steps,1))
    u = mesh.unit(np.cross(t,N))
    v = np.cross(t,u)
    # Six carriers with two ochre tracers. Lift the crossing yarns in turn
    # on the surface of the sheath; don't model a nest of separate cables.
    a,z = np.meshgrid(np.linspace(0,2*np.pi,49),steps)
    q = np.cos(a[...,None])*u[:,None,:]+np.sin(a[...,None])*v[:,None,:]
    warp, weft = a+z*.133, a-z*.133
    l, r = np.cos(6*warp), np.cos(6*weft)
    over = (np.cos(3*warp)*np.cos(3*weft)+1)*.5
    relief = .5*(l+r)+.5*(l-r)*(over-.5)
    p = path(steps)[:,None,:]+q*(4.6+.23*relief)[...,None]
    pick = np.clip((np.cos(2*warp)-.61)*3,0,1)*(.51+.49*over)
    rgb = srgb('354747')+(srgb('d1aa6b')-srgb('354747'))*pick[...,None]
    rgb *= (1+.28*relief[...,None])
    c = np.c_[rgb.reshape(-1,3),np.full(z.size,.74)]
    k.add(p,mesh.grid(*p.shape[:2])[:,::-1],(c,np.tile([.02,.92],(z.size,1))),
          np.stack([a*.095,z*.017],-1))
    # Self-amalgamating tape at the old splice, tied off with waxed thread.
    for offset,length,radius,col in [(94,30,5.7,BOOT),(96,9,6.1,ORANGE),
                                     (104,10,6.34,ORANGE),(113,9,6.17,OCHRE),
                                     (116,1.9,6.55,BOOT),(119,1.9,6.56,BOOT)]:
        s = np.linspace(offset,offset+length,6)
        tangent = mesh.unit(path(s,1))
        x = mesh.unit(np.cross(tangent,N))
        y = np.cross(tangent,x)
        a = np.linspace(0,2*np.pi,25)[None,:,None]
        ring = np.cos(a)*x[:,None,:]+np.sin(a)*y[:,None,:]
        rad = np.array([4.3,radius-.16,radius,radius,radius-.16,4.3])
        v = path(s)[:,None,:]+ring*rad[:,None,None]
        k.add(v,mesh.grid(*v.shape[:2])[:,::-1],col,
              np.stack(np.meshgrid(a.ravel()*.07,s*.019),-1))


def _bracket(k):
    k.box([-1,-79,-75], (124,52,10), 4, SEAM)
    first = len(k.parts)
    for h, s in [(1480,-49),(1600,32)]:
        a = _bar(6270,h)
        _jaws(k,a)
        end = _CENTRE*1000+(s*U-79*R-78*N) @ _FRAME
        k.tube(a-29*U, a-47*U, 14, SEAM, 11, 24)
        k.tube(a-41*U, end, 9.5, CAST, n=20)
        k.tube(end-6*NORMAL, end+4*NORMAL, 15, BRASS, n=24)
        rod = end-a+41*U
        for u in (.11,.83):
            p = a-41*U+u*rod
            k.tube(p, p+rod*.058, 10.6, RIM, n=20)
    a = _bar(6451,1680)
    _jaws(k,a)
    k.tube(a-29*U, a-45*U, 15, BRASS, 25, 36)
    k.tube(a-43*U, a-62*U, 28, ENAMEL, n=48)
    k.tube(a-59*U, a-65*U, 29, RIM, n=48)
    k.tube(a-64*U, a-67*U, 24, BOOT, n=48)
    k.tube(a-66*U, a-68*U, 20, BISCUIT, n=48)
    k.tube(a-67*U, a-70*U, 16, CAST, 14, 48)
    k.tube(a-69*U, a-71*U, 10, SEAM, n=40)
    k.tube(a-70*U, a-73*U, 5, BRASS, n=8)
    for i in range(6):
        t = i*np.pi/3
        p = a+26*(np.cos(t)*R+np.sin(t)*N)
        k.tube(p-64*U, p-66*U, 1.94, LEAD, n=12)
    gland = a-51*U
    k.tube(gland+25*R, gland+51*R, 9, INK, 5, 16)
    k.tube(gland+27*R,gland+35*R,10.6,BRASS,n=8)
    k.tube(gland+36*R,gland+41*R,8.5,RIM,n=18)
    start = _CENTRE*1000+(-10*U+157*R-32*N) @ _FRAME
    k.tube(start-32*_right, start+2*_right, 10, BOOT, 6, 18)
    k.tube(start-31*_right,start-24*_right,14,SEAM,n=28)
    k.tube(start-25*_right,start-18*_right,12.5,BRASS,n=8)
    for j in range(4):
        p = start+(-16+4*j)*_right
        k.tube(p,p+2.3*_right,9.3-.52*j,GUM,n=22)
    _lead(k, start, gland+48*R)
    for p,*_ in k.parts[first:]:
        p[:] = (p-_CENTRE*1000) @ _FRAME.T


def _press(k, centre, section, colour, caps=(False,False)):
    # Drawn shell: half-height, half-width, corner radius and depth at each
    # station. Run the grain round the rolled edge rather than through it.
    a = np.linspace(0,np.pi/2,11)+np.arange(4)[:,None]*np.pi/2
    radial = np.cos(a[...,None])*U+np.sin(a[...,None])*R
    rings = []
    for h,w,r,z in section:
        corners = np.array([[h-r,w-r,0], [r-h,w-r,0], [r-h,r-w,0], [h-r,r-w,0]])
        rings.append(centre+z*N+(corners[:,None,:]+radial*r).reshape(-1,3))
    x = np.array(rings)
    n = x.shape[1]
    p = np.concatenate((x,x[:,:1]),axis=1)
    s = np.cumsum(np.linalg.norm(np.diff(p[0], axis=0),axis=1))
    d = np.cumsum(np.linalg.norm(np.diff(p[:,0], axis=0),axis=1))
    uv = np.stack(np.meshgrid(np.r_[0,s],np.r_[0,d]),-1)*.01
    k.add(p,mesh.grid(len(section),n+1)[:,::-1],colour,uv)
    for i,cap in zip((0,-1),caps):
        if cap:
            v = np.vstack((x[i],x[i].mean(0)))
            tri = np.c_[np.full(n,n),np.arange(n),(np.arange(n)+1)%n]
            k.add(v,tri if i else tri[:,::-1],colour,v[:,:2]*.01)


def _tag(k):
    # The same two strokes and loop as on the launch case. A bent keeper
    # replaces the missing upper right rivet. This plate went on by eye.
    first = len(k.parts)
    c = 32*U+73*R
    _press(k,c,[(28,40,5,-1),(28,40,5,1.3),(27,39,4,2)],BOOT,(False,True))
    _press(k,c,[(26,38,3,1.7),(26,38,3,3.2),(25,37,2,3.6)],
           ('e8d39e',.68,.02,.43),(False,True))

    def brush(x,points,level):
        curve = CubicSpline(np.arange(len(points)),np.array(points)*.311)
        t = np.linspace(0,len(points)-1,6*len(points))
        dx,dy = mesh.unit(curve(t,1)).T
        across = np.stack([-dy,dx],-1)
        w = (2.66+.22*np.sin(2.4*t)+.115*np.cos(8.7*t))[:,None]
        f = np.array([-1,-.77,0,.81,1])
        pos = curve(t)[:,None,:]+across[:,None,:]*(w*f)[...,None]
        p = c+x*R+pos[...,1:]*U+pos[...,:1]*R+(level-.25*f[:,None]**4)*N
        # A dry brush ran out along the outer edges of the plate.
        rubbed = .015+.11*np.abs(f)**3*(.5+.5*np.sin(t[:,None]*11.6))**4
        rgb = srgb(INK[0])+(srgb('e8d39e')-srgb(INK[0]))*rubbed[...,None]
        colour = np.c_[rgb.reshape(-1,3),np.full(rubbed.size,.68)]
        k.add(p,mesh.grid(len(t),len(f))[:,::-1],
              (colour,np.tile([.02,.16],(rubbed.size,1))),p[...,:2]*.012)

    brush(-15,[(-31,30),(-24,47),(-7,55),(13,54),(27,43),(30,24),
               (22,7),(8,-7),(-8,-21),(-23,-35),(-30,-48)],4.12)
    brush(-15,[(-34,-51),(-13,-51),(11,-51),(35,-51)],4.43)
    brush(15,[(26,43),(15,53),(-1,55),(-18,47),(-27,29),(-31,6),
              (-30,-16),(-27,-34),(-18,-47),(-2,-53),(15,-50),(27,-38),
              (31,-20),(26,-5),(14,5),(-1,8),(-17,5),(-30,-8)],4.15)
    for a,b in [(-20,-32),(20,-32),(-20,32)]:
        p = c+a*U+b*R
        k.tube(p+3.4*N,p+4.9*N,2.64,BRASS,2.3,18)
        k.tube(p+4.8*N,p+5.1*N,1.1,INK,n=12)
    k.box(c+21*U+32*R+4.2*N,(7,17,1.34),.6,SALT,(0,0,26))
    k.screw(c+22*U+33*R+4.72*N,2.2,-28,RIM)
    k.turn(c,(0,0,-2.6),first)


def _grille(k):
    c = -31*U+73*R
    _press(k,c,[(25,39,12,-.7),(25,39,12,2),(22,36,9,4),
                (21,35,8,4),(20,34,7,2.4)],BLUE)
    _press(k,c,[(21,35,8,.1),(21,35,8,2.7)],INK,(False,True))
    for i in range(-8,9):
        k.box(c+3.67*i*R+2.7*N,(37-.11*i*i,1.18,1.4),.48,GUM)
    for i in range(-2,3):
        k.box(c+7.3*i*U+4.6*N,(3.8,72-1.6*i*i,5.9),1.6,
              ENAMEL,(0,17,0),N=3)
    for side in (-1,1):
        k.screw(c+side*42*R,2.75,52+76*side,CAST)


def _case(k):
    o = 0*N
    _press(k,o,[(68,115,13,-74),(73,120,16,-73),(77,124,19,-68),
                (80,127,20,-55),(81,128,20,-27)],BLUE,(True,False))
    _press(k,o,[(80,127,20,-30),(83,130,22,-29),(84,131,23,-27),
                (84,131,23,-21),(82,129,21,-19),(79,126,19,-19)],BOOT)
    _press(k,o,[(79,126,19,-20),(82,129,21,-18),(82,129,21,-10),
                (81,128,20,-6),(78,125,17,-2),(74,121,13,0)],CREAM,(False,True))
    for sign in (-1,1):
        for side in (-1,1):
            a = 67.5*sign*U+109*side*R
            k.screw(a,4.1,84*side+33*sign,BRASS if sign==side else CAST)
            # Zinc slide catches bridge the dark gasket on the sides.
            b = 46*sign*U+side*128*R-26*N
            k.box(b,(21,6,36),2.9,SEAM,N=3)
            k.box(b+2.6*side*R,(17,5,29),2.2,CAST,N=3)
            k.tube(b+10*U-6*N+side*4*R,b-10*U-6*N+side*4*R,3.4,RIM,n=16)
            k.box(b+5*side*R+6*N,(11,3,7),1.1,LEAD)
    # Ridged transport key, sunk between two shoulders against knocks.
    top = 81*U+67*R-44*N
    k.box(top,(9,68,31),4,BOOT,N=3)
    for s in (-1,1):
        k.box(top+3*U+32*s*R,(20,8,34),3.7,CAST,N=3)
    k.box(top+7*U,(17,46,24),4.6,ORANGE,(0,0,-5),N=4)
    for j in range(-3,4):
        k.box(top+(15.1+.43*j)*U+j*5*R,(2,2.7,19),.9,('f78e33',.61,.04,.45))
    _tag(k)
    _grille(k)
    _wear(k)


def _wear(k):
    # Break the paint where the case rubs in its bag, particularly along
    # the bottom and around the two screws most often taken out in the field.
    rng = np.random.default_rng(216)
    zinc = ('9b9d88',.55,.47,.59)
    under = ('89724f',.68,.22,.52)
    for axis,limit,runs in [(U,74,[(-1,-96,15),(-1,11,21),(-1,87,9),
                               (1,68,12),(1,-92,8),(1,-17,9)]),
                            (R,121,[(-1,43,17),(-1,-25,8),(1,-50,10),(1,25,7)])]:
        for side,centre,length in runs:
            outward = side*axis
            along = np.cross(N,outward)
            x = np.linspace(-1,1,15)
            for i,col in enumerate((under,zinc)):
                w = (1-x*x)*rng.uniform(.6,2.7,len(x))*(1-.38*i)+.1
                band = np.stack([-w,0*w,.9*w],-1)
                p = (centre+.5*length*x)[:,None,None]*along+(limit+band[...,None])*outward
                p += (.15+.14*i-.5*np.maximum(0,band))[...,None]*N
                k.add(p,mesh.grid(*band.shape)[:,::-1],col,p[...,:2]*.02)
            for j in range(5):
                a = centre+rng.uniform(-.7,.7)*length
                point = a*along+(limit-rng.uniform(3.2,6.1))*outward
                p = np.array([point+along*rng.uniform(-4,-.8),point-.36*outward,
                              point+along*rng.uniform(1,3),point+.52*outward])+.21*N
                k.add(p,np.array([[0,2,1],[0,3,2]]),BISCUIT if j%2 else SALT,p[:,:2]*.016)
    # Short witness scratches from the driver, oxide and a chalky drip.
    for x,y in [(-109,67.5),(109,-67.5)]:
        for i in range(6):
            d = rng.uniform(5,11)*np.sign(x)
            r = rng.uniform(4,9)*np.sign(y)
            k.line([(x-d,y-r),(x-d*1.35,y-r*1.66),(x-d*2.15,y-r*1.98)],
                   .16+.04*i,[.23,1.08,.15],(BISCUIT,SALT,under)[i%3])
    for j,(a,w) in enumerate([(16,5.1),(97,3),(105,1.9),(207,9.3),(329,4.6)]):
        k.band((69.8,13.21),(68.5,13.21),zinc if j%2 else LEAD,5,(a,a+w),_DIAL)
        k.band((69.6,13.35),(69,13.35),SALT,3,(a+.4,a+w*.65),_DIAL)


def _meter(k):
    g = _DIAL
    k.tube(g-N,g+3*N,74,INK,n=96)
    k.tube(g+2*N,g+3.5*N,65,BONE,n=96)
    section = [(73,1),(74,5),(73,8),(72,11),(70,13),(66,13),
               (65,12),(65,10),(64,9),(63,4),(63,3)]
    for a,b,col in zip(section,section[1:],[CAST,SEAM,BLUE,ENAMEL,SEAM,
                                         RIM,BRASS,CAST,INK,LEAD]):
        k.band(a,b,col,n=96,o=g)
    for j in range(6):
        t = np.deg2rad(22+j*60)
        k.screw(g+68*(np.cos(t)*U+np.sin(t)*R)+12.92*N,1.93,17+j*119,RIM)
    k.band((62.98,3.8),(60.9,3.8),BISCUIT,n=96,o=g)
    k.band((60.9,3.8),(60.1,3.8),LEAD,n=96,o=g)
    # Relative deflection, not a compass rose. Narrowed red over-range,
    # blued reference arc and three hand-lettered major intervals.
    k.band((73,3.9),(72,3.9),INK,66,(-48,48),_PIN)
    k.band((61.5,3.9),(59.9,3.9),ENAMEL,60,(-48,32),_PIN)
    k.band((61.5,3.9),(57.2,3.9),DARK_RED,16,(33,48),_PIN)
    for i in range(-12,13):
        width, depth = (2.4,11.5) if i%4==0 else ((1.6,8) if i%2==0 else (1,5))
        k.band((72.6,4.13),(72.6-depth,4.13),DARK_RED if i>8 else INK,
               2,(4*i-width/2,4*i+width/2),_PIN)
    k.line([(-81,18),(-83,17),(-83,11),(-81,10),(-79,10),
            (-77,11),(-77,17),(-79,18),(-81,18)],4.04,1.64,INK)
    k.line([(-45,32),(-42,34),(-42,26)],4.04,1.7,INK)
    k.line([(-45,26),(-39,26)],4.16,1.72,INK)
    k.line([(-7,16),(-5,18),(-2,18),(-1,16),(-1,15),(-7,10),(-1,10)],4.04,1.72,DARK_RED)
    # Two short china-graph witness marks and the launch's split tide notch.
    for a in (-26,-19):
        k.band((78,4.1),(74,4.1),LEAD,3,(a-1,a+.9),_PIN)
    for side in (-1,1):
        k.line([(-42+20*side,-42),(-42+14*side,-42),(-42+7*side,-49)],
               4.12,[1.45,2.4,1.86],ENAMEL)
        k.screw(g-21*U+31*side*R+3.43*N,2.22,side*33,CAST)
    k.band((15.4,4),(13.9,4),LEAD,52,o=_PIN)
    k.tube(_PIN+3*N,_PIN+5.5*N,12,INK,n=40)
    k.tube(_PIN+5.3*N,_PIN+6.7*N,2.4,BRASS,n=20)


def _vane(k):
    k.tube(0*N,6*N,9,SEAM,n=32)
    k.tube(5*N,8*N,7,BRASS,n=36)
    k.tube(7*N,9*N,3.8,INK,n=24)
    k.box(9*N,(1,5,.36),.14,RIM,(0,0,-12))
    # Folded, enamelled aluminium with a dark tip over the scale. The
    # short counterpoise is on the same spindle, clear of the bearing cup.
    stations = [(5,2.8),(40,3.65),(44,5.1),(53,4.2),(68.5,.51)]
    for j,((a,l),(b,r)) in enumerate(zip(stations,stations[1:])):
        for side in (-1,1):
            centre = np.array([[a,0,4.8],[b,0,4.8]])
            edge = np.array([[a,l*side,2.55],[b,r*side,2.55]])
            bottom = np.array([[a,0,1.2],[b,0,1.2]])
            tone = INK if j==3 else (RED if side<0 else DARK_RED)
            tri = mesh.grid(2,2)
            for u,v,col in [(centre,edge,tone),(edge,bottom,LEAD)]:
                p = np.stack([u,v],axis=1)
                k.add(p,tri if side>0 else tri[:,::-1],col,p[...,:2]*.019)
    p = np.array([[68.5,0,4.8],[68.5,-.51,2.55],[68.5,0,1.2],[68.5,.51,2.55]])
    k.add(p,np.array([[0,1,2],[0,2,3]]),INK,p[:,1:]*.016)
    k.tube(-17*U+2.55*N,-4*U+2.55*N,1.8,INK,n=12)
    k.tube(-17*U+.4*N,-17*U+5.3*N,5.1,BRASS,n=24)
    k.tube(-17*U+5*N,-17*U+5.8*N,2.9,LEAD,n=20)


def build(lib):
    body, hand = Bench(), Bench()
    _case(body)
    _meter(body)
    _bracket(body)
    _vane(hand)
    _emit(lib, body, 'SM_ReturnPickup', _CENTRE)
    _emit(lib, hand, 'SM_ReturnVane', np.zeros(3))
