"""Short channel fins over reef boots. Local measurements in mm, transfer in m."""
import sys
import numpy as np
from numpy import pi, sin, cos, exp
from scipy.interpolate import CubicSpline, PchipInterpolator
from assets import Assets, block, mesh
from hardware import srgb

# Dye (sRGB), roughness, metallic, age/weave.
RUBBER = ('242c30', .51, 0, .47)
FOAM = ('465556', .74, 0, .91)
GRAPHITE = ('35434a', .39, 0, .36)
SLATE = ('536267', .43, 0, .54)
HARD = ('22292c', .34, 0, .32)
BLACK = ('151b1d', .49, 0, .34)
AMBER = ('cd872f', .40, 0, .50)
GUM = ('92602c', .52, 0, .41)
BUFF = ('b29972', .60, 0, .68)
STEEL = ('b6b8ac', .33, .85, .41)


def xyz(*fields):
    return np.stack(np.broadcast_arrays(*fields), axis=-1)


def smooth(x):
    t = np.clip(x, 0, 1)
    return t*t*(3-2*t)


def unit(a):
    return a / np.maximum(1e-14, np.linalg.norm(a, axis=-1, keepdims=True))


def spow(a, power):
    return np.sign(a)*np.abs(a)**power


def interp(table, at):
    a = np.array(table)
    return np.moveaxis(PchipInterpolator(a[:, 0], a[:, 1:])(at), -1, 0)


def paint(dye):
    return np.r_[srgb(dye[0]), dye[1:]]


def mix(a, b, weight):
    return a + (b-a)*np.asarray(weight)[..., None]


def ring(n):
    return 2*pi*np.arange(n)[None, :]/n


class Mould:
    def __init__(self):
        self.parts = []
        self.n = 0

    def solid(self, p, t, finish, uv=None, shade=1.):
        p = np.asarray(p, float)
        ink = paint(finish) if isinstance(finish, tuple) else finish
        cols = np.broadcast_to(ink, (*p.shape[:-1], 6)).copy()
        cols[..., :3] *= np.asarray(shade)[..., None]
        if uv is None:
            x, y, z = np.moveaxis(p, -1, 0)
            uv = xyz(x+.34*z, y+.78*z)
        p = p.reshape(-1, 3)
        a, b, c = p[t].transpose(1, 0, 2)
        if np.sum((a-a[0])*np.cross(b-a, c-a)) < 0:
            t = t[:, [0, 2, 1]]
        self.parts.append((p, t+self.n, cols.reshape(-1, 6), uv.reshape(-1, 2)/105))
        self.n += len(p)

    def loft(self, p, finish, shade=1.):
        """Closed section sweeps; centre fans on the two ends."""
        h, w, _ = p.shape
        i = np.arange(h*w).reshape(h, w)
        a = i[:-1].ravel()
        b = np.roll(i, -1, axis=1)[:-1].ravel()
        t = [xyz(a, a+w, b+w), xyz(a, b+w, b)]
        ink = paint(finish) if isinstance(finish, tuple) else finish
        cols = np.broadcast_to(ink, (h, w, 6)).copy()
        cols[..., :3] *= np.asarray(shade)[..., None]
        for k, j in enumerate((i[0], i[-1])):
            t.append(xyz(j, np.roll(j, 1 if k else -1), h*w+k))
        pp = np.vstack([p.reshape(-1, 3), p[[0,-1]].mean(axis=1)])
        cc = np.vstack([cols.reshape(-1, 6), cols[[0,-1]].mean(axis=1)])
        self.solid(pp, np.vstack(t), cc)

    def sweep(self, path, width, height, finish, axis=(0,0,1), power=.65, n=16, shade=1.):
        d = unit(np.gradient(path, axis=0))
        u = unit(np.cross(d, axis))
        v = np.cross(u, d)
        a = ring(n)[..., None]
        sec = (u*np.asarray(width).reshape(-1, 1))[:, None]*spow(cos(a), power)
        sec += (v*np.asarray(height).reshape(-1, 1))[:, None]*spow(sin(a), power)
        self.loft(path[:, None]+sec, finish, shade)

    def stud(self, center, axis, profile, finish, n=20):
        h, r = np.array(profile).T
        path = np.array(center)+h[:, None]*unit(np.asarray(axis))
        aux = (0,0,1) if abs(unit(np.asarray(axis))[2]) < .8 else (1,0,0)
        self.sweep(path, r, r, finish, aux, power=1., n=n)

    def emit(self, lib, left):
        p, t, ink, uv = [np.vstack(q) for q in zip(*self.parts)]
        if left:
            p[:, 1] *= -1
            t = t[:, [0, 2, 1]]
        # Rub through on crests rather than in grooves. Salt and bruising
        # have a different history on each side, even on the matched dies.
        x, y, z = p.T
        phase = 2.71 if left else .13
        drift = .45+.21*cos(.065*x-.202*y+phase)+.17*sin(.19*x+.39*y-phase)
        drift += .13*cos(.62*x-.51*y+.26*z+phase)
        rim = smooth((abs(y)-64)/26)*smooth((x-210)/105)
        stop = smooth((x-456)/49)
        rub = .29*rim*drift**2+.23*stop*drift**3
        rub += .14*smooth((22-z)/17)*smooth((58-x)/32)*drift
        ink[:, :3] = mix(ink[:, :3], srgb('aa9a7c'), rub)
        ink[:, 3] -= .063*drift*rim
        # Angle-weighted normals preserve the small radii beside broad panels.
        tri = p[t]
        n = np.zeros_like(p)
        for k in range(3):
            a = unit(tri[:, k-2]-tri[:, k])
            b = unit(tri[:, k-1]-tri[:, k])
            w = np.arccos(np.clip((a*b).sum(1), -1, 1))
            np.add.at(n, t[:, k], unit(np.cross(a,b))*w[:, None])
        name = 'SM_FlukeLeft' if left else 'SM_Fluke'
        lib.add(name, 'M_SurveyMetal', p*.001, t, uv=uv, uv1=ink[:, 4:],
                c=ink[:, :4], n=unit(n), nanite=False, collision=False)


# Rear extent, instep, half breadth, lateral offset. The forward cut is
# buried inside the foot pocket; there is no duplicate shoe inside the fin.
LAST = [(1,-57,94,34,2), (5,-63,101,39,2), (18,-64,108,41,2),
        (34,-63,112,41,2), (58,-61,112,40,2), (75,-58,101,39,1),
        (89,-54,80,40,0), (101,-50,60,41,0), (117,-46,45,41,0),
        (129,-41,36,37,0), (140,-31,25,29,0), (148,-17,11,15,0),
        (151,-7,1,4,0)]


def boot_skin(z, a, r=0):
    back, front, w, y = interp(LAST, z)
    power = .74+.26*smooth((z-58)/50)
    h = (front-back)*.5
    wrinkle = .76*sin(z*.56+cos(3*a)*1.3)*exp(-((z-98)/19)**2)
    return xyz(back+h+(h+r+wrinkle)*spow(cos(a), power),
               y+(w+r+wrinkle)*spow(sin(a), power), z)


def boot(m):
    z = np.r_[1,2,4,6,9,10,12,15,16,19,23,27,32,38,44,49,54,
              np.arange(58,141,2),144,147,149,150,151][:, None]
    a = ring(72)
    p = boot_skin(z, a)
    # Cut rubber heel counter rises through the back; knit above it.
    rim = 27+29*exp(-((cos(a)+1)/.49)**2)+4*sin(3*a)
    c = mix(paint(RUBBER), paint(FOAM), smooth((z-rim)/3))
    c = mix(c, paint(BLACK), smooth((18-z)/2))
    c = mix(c, paint(SLATE), smooth((2-abs(z-11))/1.4)*.65)
    shade = (1-.36*smooth((z-102)/36))*(.97+.052*cos(a*8+z*.073))
    # Soft undercut below the broad heel band and under the rolled lip.
    shade *= 1-.37*exp(-((z-51-.14*(p[...,0]+60))/16)**4)
    shade *= 1-.29*smooth((p[...,0]-34)/25)*smooth((105-z)/14)
    m.loft(p, c, shade)
    # Doubled binding follows the boot cut and disappears beneath the fin.
    for side in (-1, 1):
        h = np.linspace(27,123,49)
        angle = side*(1.64+.53*cos((h-24)*.039))
        path = boot_skin(h, angle, .25-2.7*(1-smooth(np.minimum(h-27,123-h)/7)))
        m.sweep(path, 1.65, 1.0, BLACK, axis=(0,side,0), n=10)
        for j in range(4,44,2):
            q = boot_skin(h[j:j+2], angle[j:j+2], 1.1)
            m.sweep(q, .39, .39, SLATE, axis=(0,side,0), n=6)
    for x in range(-48,60,12):
        span = 30-10*exp(-((x+49)/19)**2)
        q = np.linspace(-1,1,11)
        m.sweep(xyz(x-4*q*q, 2+q*span, 1.0), 4, 2.2, HARD, n=10)


# Width and crown drop from a soft instep into a narrow toe fairing.
VAMP = [(0,48,100,2), (20,51,95,2), (48,54,87,3), (85,57,74,2),
        (119,56,62,-1), (156,49,50,-6), (176,38,37,-7),
        (195,22,18,-4), (210,12,6,-2), (223,4,0,0)]


def skin(u, a, lift=0):
    w, top, y = interp(VAMP, u)
    f = smooth(u/210)
    x = 26+u+(45*spow(np.maximum(sin(a),0), 1.7)+9*cos(a)**2)*(1-f)**2
    c = spow(cos(a), .76)
    s = spow(sin(a), .78)
    floor = -3-3.1*smooth((u-171)/52)
    h = (top-floor)*.5
    return xyz(x, y+(w+lift)*c*(1-.094*s), h+floor+(h+lift)*s)


def pocket(m):
    u = np.r_[0,.9,2,3.8,5.2,7,9,12,np.arange(15,198,3),199,203,207,211,216,220,223][:,None]
    a = ring(72)
    edge = 3.8*exp(-((u-3.8)/3)**2)-1.2*exp(-((u-9)/1.9)**2)
    p = skin(u, a, edge)
    panels = smooth((abs(cos(a))-.55-.24*sin(u/50))/ .09)
    c = mix(paint(GRAPHITE), paint(RUBBER), panels)
    c = mix(c, paint(BLACK), smooth((10-u)/2))
    c = mix(c, paint(AMBER), smooth((2.3-abs(u-3.8))/1.5)*.81)
    shade = .88+.12*sin(a)+.045*cos(u*.16+2*cos(a))
    m.loft(p, c, shade)

    # Moulded pads straddle the instep. Fine stipple, not a repeating decal.
    for side in (-1,1):
        for j in range(5):
            for i in range(16-j):
                u0 = 18+i*6+2.6*j
                a0 = pi/2+side*(.29+j*.106+.11*sin((u0-24)/39))
                h = skin(u0, a0)
                n = unit(np.cross(skin(u0,a0+.01)-h, skin(u0+.3,a0)-h))
                m.stud(h,n,[(-.95,1.56),(.31,1.61),(.89,1.11)],GRAPHITE,n=8)
        for j, dye in enumerate((BLACK, SLATE)):
            b = np.linspace(0,1,39)
            q = skin(12+b*164, pi/2+side*(.97+.08*j+.2*sin(pi*b)), .22)
            m.sweep(q,1.5,1.6,dye,n=10)


def paddle(s, v):
    # Normalised half-span v. The toe carries a little medial bias.
    tail = smooth((s-411)/103)
    cut = 22*exp(-(v/.35)**2)+16*abs(v)**13
    x = s-tail*cut+(1-smooth((s-48)/60))*v*v*15
    span, mid = interp([(48,42,2), (89,51,3), (145,59,2), (190,65,0),
                        (235,74,-2), (315,84,-1), (448,95,0), (490,96,0),
                        (523,92,0)], s)
    y = mid+v*span
    run = np.maximum(0, x-190)
    fade = smooth((x-177)/115)
    channel = abs(v)-(.46+.13*tail)
    z = -.7-.115*run*smooth(run/137)-.000147*run**2
    z += fade*(9*v*v-4*exp(-(channel/.107)**2)+1.4*cos(2*pi*v))
    thick = 4.65-2.95*smooth((s-170)/346)-.55*fade*exp(-(channel/.085)**2)
    return x, y, z, thick


def blade(m):
    # Four closed, through-cut gills in the web. Offset each bank and rack
    # the leading and trailing edges; round the corners in station space.
    s, v = np.meshgrid(np.r_[np.arange(48,208,8), np.arange(208,328,2),
                              np.arange(328,512,6), 515,518,520.],
                       np.arange(-46,47)/46, indexing='ij')
    holes = np.zeros((len(s)-1, s.shape[1]-1), bool)
    station = s.copy()
    rack = v.copy()
    lip = np.zeros_like(s)
    for lo, hi, begin, end in [(6,18,262,302),(25,36,226,288)]:
        w = abs(v)*46
        inner = (w >= lo-.1)&(w <= hi+.1)&(s >= begin)&(s <= end)
        holes |= inner[1:,1:] & inner[1:,:-1] & inner[:-1,1:] & inner[:-1,:-1]
        du = abs(s-(begin+end)/2)-(end-begin)/2
        dv = (abs(w-(lo+hi)/2)-(hi-lo)/2)*1.7
        edge = np.maximum(du,dv)
        lip += exp(-((edge-1.6)/2.8)**2)
        corner = 2.45*exp(-((du/4.5)**2+(dv/4.2)**2))
        station -= np.sign(s-(begin+end)/2)*corner
        rack -= np.sign(v)*np.sign(w-(lo+hi)/2)*corner/78
    station -= 19*abs(v)**1.5*smooth((s-175)/54)*smooth((359-s)/49)
    x,y,z,h = paddle(station, rack)
    z += 1.4*lip
    h += .45*lip
    q = xyz(x,y,z+h)
    r = xyz(x,y,z-h)
    channel = abs(v)-(.46+.13*smooth((s-411)/103))
    fan = smooth((s-266+abs(v)*42)/79)
    ink = mix(paint(GRAPHITE), paint(SLATE), .66*fan)
    ink = mix(ink, paint(BLACK), smooth((.145-abs(channel))/.036)*fan)
    amber = smooth((.081-abs(channel-.014))/.027)*fan*smooth((520-s)/15)
    ink = mix(ink, paint(AMBER), amber)
    ink = mix(ink, paint(RUBBER), lip*.78)
    ink = mix(ink, paint(BLACK), smooth((s-506)/9))
    # Abraded distal edge and rubbed, desaturated crests of the channels.
    rub = .44*smooth((s-513)/7)*(.7+.24*sin(y*.18)+.21*cos(y*.68))
    rub += .12*fan*exp(-((abs(channel)-.15)/.034)**2)
    ink = mix(ink, paint(BUFF), rub)
    shade = .985+.029*sin(.07*x+.056*y)+.038*sin(.17*y-.023*x)+.021*cos(.34*x-.63*y)
    ink[..., :3] *= shade[...,None]
    # Boundary half-edges on the top surface include all vent perimeters.
    t = mesh.grid(*s.shape)[np.repeat(~holes.ravel(),2)]
    e = np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]])
    _, i, counts = np.unique(np.sort(e,axis=1),axis=0,return_index=True,return_counts=True)
    a,b = e[i[counts==1]].T
    n = s.size
    faces = np.vstack((t,t[:,[0,2,1]]+n,xyz(a,b+n,b),xyz(a,a+n,b+n)))
    keep, ids = np.unique(faces.ravel(),return_inverse=True)
    colors = np.vstack([ink.reshape(-1,6),mix(ink,paint(RUBBER),.25).reshape(-1,6)])
    m.solid(np.vstack([q.reshape(-1,3),r.reshape(-1,3)])[keep],
            ids.reshape(-1,3), colors[keep])
    # Co-moulded rising rail and thin reveal, both taper into the tip.
    for side in (-1, 1):
        b = np.r_[60,62,66,np.arange(70,511,5),513,516,518,519]
        rx, ry, rz, _ = paddle(b, side*.98)
        width, depth, rise = interp([(60,4,6,6), (83,8,14,9), (159,9,17,10),
                                    (230,8,15,7), (318,7,11,5), (463,5,6,3),
                                    (509,4,4,1), (519,1,1,0)], b)
        path = xyz(rx,ry,rz+rise)
        rail_ink = mix(paint(RUBBER),paint(SLATE), smooth((b-469)/12)*smooth((513-b)/5))
        m.sweep(path,width,depth,rail_ink[:,None],n=24,power=.64)
        path[:,2] += depth*.94
        path[:,1] += side*width*.38
        gleam = mix(paint(SLATE),paint(AMBER),smooth((b-137)/18)*smooth((401-b)/24))
        m.sweep(path[3:-8],width[3:-8]*.34,depth[3:-8]*.18,gleam[3:-8,None],n=12)
    # Short clusters of pale rubs taper back into the rubber at both ends.
    rng = np.random.default_rng(815)
    for bx, by in [(481,.7), (461,-.25), (407,-.75), (369,.31), (329,-.17), (496,-.6)]:
        for _ in range(7):
            t = np.linspace(-1,1,7)
            b = bx+rng.uniform(-7,7)+rng.uniform(3,12)*t
            w = by+rng.uniform(-.061,.061)+rng.uniform(-.037,.05)*t
            x,y,z,h = paddle(b,w)
            path = xyz(x,y,z+h-.45*t*t-.01)
            m.sweep(path,rng.uniform(.22,.6)*(1-.9*t*t),.23,('8c8a77',.6,0,.62),n=5)


def clip(m, side):
    # The strap runs between cheeks, over a buried barrel and back under a
    # ribbed latch. Construct the assembly in the inclined strap frame.
    out = np.array([0, side, 0])
    def loc(x, y, z):
        z = np.asarray(z)
        return xyz(x+.223*z, 2+side*y, 65-.223*(x-9)+z)

    def plate(x, y, z, width, tall, finish, n=16, power=.46):
        x = np.asarray(x)
        path = loc(x, np.asarray(y), np.asarray(z))
        edge = np.minimum(x-x.min(), x.max()-x)
        radius = min(np.min(width),np.min(tall))*.4
        bevel = radius*(1-smooth(edge/(1.3*radius)))
        m.sweep(path, width-bevel, tall-bevel, finish, n=n, power=power)

    # Locking post with shoulder and nickel head.
    m.stud(loc(73,45,0),out,[(0,16),(8,17),(12,17),(14,15),(15,12),(18,12)],RUBBER,32)
    plate([52,54,57,61,72,80,84,86,87],61,0,6.6,[9,13,14,15,16,14,11,7,5],HARD)
    m.stud(loc(73,66,0),out,[(0,10),(2,10.5),(3,10),(3.8,8.5)],GRAPHITE,32)
    m.stud(loc(73,69,0),out,[(0,6),(1,6), (1.7,5.2),(2,4.1)],STEEL,28)
    plate([69.8,70.2,75.8,76.2],71,0,.24,.71,BLACK,n=8)
    # Short ratcheted tail, held flat by a cross keeper at the rear.
    plate([-4,-3,0,7,17,28,40,47,50],[57,57.5,58,60,63,65,66,65,63],0,
          2.45,[6,8,9,10,10,10,10,10,9],RUBBER,n=12)
    for j in range(7):
        x = 1+4.65*j
        y = 60.6+.23*x
        m.sweep(loc(x+np.array([.25,0,0,.25]),y+np.zeros(4),[-8,-7,7,8]),
                [.6,1,1,.6],.97,GRAPHITE,axis=(0,side,0),n=8)
    plate([12,12.5,14,17,18.5,19],60,0,7.3,12.4,HARD)
    for sign in (-1,1):
        plate([24,25,27,34,48,55,59,61],62,sign*12.7,
              [4,5,6.5,7.8,8,7.6,6,5],3.7,GRAPHITE)
        plate([28,29,31,45,50,51],69,sign*12.6,1.56,1.85,AMBER,n=12)
        m.stud(loc(51,68,sign*12.7),out,[(0,2.25),(2.3,2.25),(3,1.82)],STEEL,n=16)
    plate([36,37,41,46,54,57,58],66,0,5.4,10.7,BLACK)
    plate([32,33,35,41,49,53,54],[70,71,72,72,71,70,69],0,
          [2,2.4,3.2,3.7,3.7,3.3,3],8.3,AMBER)
    for x in (35,39,43,47):
        m.sweep(loc(x,75.35-max(0,x-41)*.12,[-6.3,-5,5,6.3]),
                [.6,1,1,.6],.93,GUM,axis=(0,side,0),n=8)


STRAP = [(51,60,55.7), (35,59,59.2), (16,56,63.4), (-7,51,61),
         (-29,45,56), (-48,37,52), (-60,23,49), (-65,11,48.5), (-66,0,48)]


def strap_curve(t):
    half = np.array(STRAP)
    data = np.vstack([half, half[-2::-1]*[1,-1,1]])
    return CubicSpline(np.arange(len(data)), data)(t)+[0,1.5,0]


def harness(m):
    # One uninterrupted heel band, wide at the Achilles and narrow at the jaws.
    t = np.linspace(0,16,129)
    path = strap_curve(t)
    pad = smooth((3.3-abs(t-8))/1.4)
    depth = 10.1+5.8*pad
    width = 3.25+2.35*pad
    ink = mix(paint(GRAPHITE),paint(SLATE),pad*.89)
    m.sweep(path,width,depth,ink[:,None],n=24,power=.46)
    normal = unit(np.cross(np.gradient(path,axis=0), [0,0,1]))
    for k in (-1,1):
        line = path+normal*width[:,None]*.91
        line[:,2] += k*depth*.71
        m.sweep(line,1.15,1.06,BLACK,n=9)
    # Large pull eye, canted behind the heel rather than across the cuff.
    q = np.array([[-66,-17,73],[-73,-17,77],[-83,-16,82],[-94,-12,87],
                  [-97,0,89],[-94,12,87],[-83,16,82],[-73,17,77],[-66,17,73]])
    grip = CubicSpline(np.arange(len(q)),q)(np.linspace(0,8,51))+[-2,1.5,-25]
    m.sweep(grip,4.6,6.6,RUBBER,n=16,power=.59)
    for y in np.arange(-8,9,4):
        z = np.linspace(-1,1,8)
        m.sweep(xyz(-103.2+.013*y*y+1.6*z**4,1.5+y,64+z*5.8),.9,1.08,GUM,
                axis=(1,0,0),n=8)
    for side in (-1,1):
        clip(m,side)


def mend(m):
    # Tarred thread whipping over a canvas splint on the left outboard strap.
    t = np.linspace(3.13,3.94,15)
    p = strap_curve(t)
    m.sweep(p,4.14,10.9,('605b48',.74,0,.94),power=.48,n=24)
    for i,k in enumerate(np.linspace(3.18,3.89,8)):
        theta = np.linspace(0,2*pi+.35,35)
        v = k+.075*(theta/pi-1)*.52
        q = strap_curve(v)
        normal = unit(np.cross(np.gradient(q,axis=0), [0,0,1]))
        q += normal*(4.37*spow(cos(theta),.47))[:,None]
        q[:,2] += 11.1*spow(sin(theta),.47)
        m.sweep(q,.79,.79,BUFF if i not in (2,6) else GUM,axis=(-1,-.28,.16),n=8)


def build(lib):
    m = Mould()
    boot(m)
    pocket(m)
    blade(m)
    harness(m)
    m.emit(lib, False)
    mend(m)
    m.emit(lib, True)


if __name__ == '__main__':
    library = Assets(sys.argv[1])
    build(library)
    library.commit()
