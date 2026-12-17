"""Procedural right-side coastal walking kit. Pattern cutting in mm, output in m."""
import argparse
from pathlib import Path

import numpy as np
from numpy import pi, sin, cos, exp
from scipy.interpolate import CubicSpline, PchipInterpolator


def length(x):
    return np.linalg.norm(x, axis=-1)


def unit(x):
    return x / length(x)[..., None]


def arc(x):
    return np.r_[0, np.cumsum(length(np.diff(x, axis=0)))]


def xyz(*args):
    return np.stack(np.broadcast_arrays(*args), axis=-1)


def dye(hexcode, roughness=.81):
    s = np.array(list(bytes.fromhex(hexcode))) / 255
    return np.r_[((s+.055)/1.055)**2.4, roughness]


def tint(base, factor):
    return base * xyz(factor, factor, factor, 1)


class Pattern:
    """Independent UV islands for cut pieces. Columns U, rows V, U cross V faces out."""
    def __init__(self):
        self.parts = []
        self.count = 0

    def add(self, p, t, c, uv, seam=None):
        p = p.reshape(-1, 3)
        t = t.reshape(-1, 3)
        a, b, d = p[t].transpose(1, 0, 2)
        fn = unit(np.cross(b-a, d-a))
        n = np.zeros_like(p)
        for corners in t.T:
            np.add.at(n, corners, fn)
        if seam is not None:
            i, j = seam
            n[i] = n[j] = n[i] + n[j]
        n = unit(n)
        self.parts.append((p, t+self.count, n, uv.reshape(-1, 2), c.reshape(-1, 4)))
        self.count += len(p)

    def cut(self, p, c, *, flip=False, wrap=False, uv=None, scale=96):
        h, w, _ = p.shape
        grid = np.arange(h*w).reshape(h, w)
        t = grid[:-1, :-1, None] + [0, 1, w, 1, w+1, w]
        if flip:
            t = t.reshape(-1, 3)[:, ::-1]
        if uv is None:
            u = np.r_[0, np.cumsum(length(np.diff(p, axis=1)).mean(axis=0))]
            v = np.r_[0, np.cumsum(length(np.diff(p, axis=0)).mean(axis=1))]
            uv = xyz(u, v[:, None]) / scale
        self.add(p, t, np.broadcast_to(c, (h, w, 4)), uv,
                 (grid[:, 0], grid[:, -1]) if wrap else None)

    def save(self, path):
        arrays = {key: np.concatenate(parts).astype('i4' if key == 't' else 'f4')
                  for key, parts in zip(('p', 't', 'n', 'uv', 'c'), zip(*self.parts))}
        arrays['p'] *= .001
        arrays['c'] = arrays['c'].clip(.005, .95)
        print(path.name, len(arrays['p']), 'vertices', len(arrays['t']), 'triangles',
              arrays['p'].min(0), arrays['p'].max(0))
        np.savez(path, **arrays)


# Last: wider fifth metatarsal, pronounced medial waist, toe biased to hallux.
PLAN = np.array([(210,-10), (205,9), (185,31), (152,48), (122,52.7), (90,50),
                 (43,46), (0,42), (-36,39), (-60,30), (-70,5), (-65,-19),
                 (-47,-36), (-20,-40), (15,-36), (49,-33), (86,-39),
                 (124,-49), (156,-51), (188,-44), (204,-30), (210,-10)], float)
EDGE = CubicSpline(arc(PLAN), PLAN, bc_type='periodic')


def lift(x):
    return 11*(np.maximum(0, x-141)/69)**2.3 + 3*(np.maximum(0, -37-x)/33)**2


def sole(mesh):
    s = np.linspace(0, EDGE.x[-1], 109)
    x, y = EDGE(s).T
    nx, ny = unit(EDGE(s, 1)).T
    gum, rubber = dye('92724f', .63), dye('e3ded0', .56)
    line = dye('53665f', .49)
    # Insets, elevation, compound, ambient wear. Fine pinstripe below rolled lip.
    mould = [(3,0,gum,.73), (1.4,.85,gum,.88), (1,2.6,gum,.91), (1,3,gum,.59),
             (.65,3.2,rubber,.68), (.1,4,rubber,.89), (.1,5.1,rubber,.96),
             (.44,5.55,rubber,.66), (.16,6.1,rubber,.93), (.1,14.7,rubber,1),
             (.08,15.2,rubber,.95), (0,15.35,line,.9), (0,17.1,line,.98),
             (.12,17.25,rubber,1), (.12,19,rubber,1), (.58,19.5,rubber,.75),
             (.15,20.2,rubber,.97), (.15,22.4,rubber,1), (.7,23.1,rubber,1),
             (2,23.5,rubber,.92), (5,23,rubber,.58), (8,21,rubber,.4)]
    def rim(inset, h):
        return xyz(x-inset*ny, y+inset*nx, lift(x)+h)
    p = np.array([rim(i, z) for i, z, _, _ in mould])
    rng = np.random.default_rng(515)
    c = np.array([tint(col, v*(1 + rng.normal(size=len(s))*.024 -
                  .2*(z < 8)*rng.random(len(s))**4)) for i, z, col, v in mould])
    c[:, -1] = c[:, 0]
    mesh.cut(p, c, wrap=True, scale=15)
    # Cut the bottom along the transverse axis so the toe can rock up.
    r = p[0, :-1]
    i, j = r[:, 0].argmin(), r[:, 0].argmax()
    r = np.roll(r, -j, axis=0)
    i = (i-j) % len(r)
    left, right = r[:i+1][::-1], np.vstack([r[i:], r[0]])
    X = np.unique(r[:, 0])[1:-1]
    Y = np.array([np.interp(X, a[:, 0], a[:, 1]) for a in (right, left)])
    bottom = xyz(X, Y, lift(X))
    mesh.cut(bottom, gum, flip=True, uv=bottom[..., :2]/20)
    for sign, k in [(-1, 0), (1, -1)]:
        pts = np.vstack([bottom[:, k], r[r[:, 0].argmax() if sign == 1 else i]])
        mesh.add(pts, np.array([[0,1,2] if sign == 1 else [0,2,1]]),
                 np.tile(gum, (3,1)), pts[:, :2]/20)


# Widths of the inner last; the foxing overlaps the lasting allowance.
_outline = EDGE(np.linspace(0, EDGE.x[-1], 4001))
_back = np.argmin(_outline[:,0])
_L, _R = _outline[_back:], _outline[:_back+1][::-1]
CENTRE = PchipInterpolator([-67,-65,-63,-57,-48,-32,0,20,37,48,62,80,100,120,
                            145,168,180,192,200,204,206,207],
                           [27,64,78,88,91,84,78,85,96,100,94,83,71,63,
                            55,51,49,46,43,40,36,29])


def smooth(x):
    q = np.clip(x, 0, 1)
    return q*q*(3-2*q)


def power(x, exponent):
    return np.sign(x)*np.abs(x)**exponent


def cloth(x, a):
    """Warp position on the upper; a runs from medial to lateral."""
    x, a = np.broadcast_arrays(x, a)
    u = (x+67)*280/274 - 70
    hi, lo = (np.interp(u, side[:,0], side[:,1]) for side in (_R, _L))
    mid = (hi+lo)/2
    width = (hi-lo)*.466
    top = cos(a).clip(0, 1)
    # Subtle pulling towards the instep and away from the little toes.
    ankle = smooth((110-x)/72)
    ease = smooth(width/22)
    y = mid + width*sin(a)*(1-.105*ankle*top) - ease*top**2*(ankle*2+2.6)
    base = 17 + lift(x)
    z = base + (CENTRE(x)-base)*top**(.73-ankle*.20)
    z += 1.8*exp(-((x-167)/26)**2-((y+20)/14)**2)
    z -= 2.4*exp(-((x-159)/30)**2-((y-28)/15)**2)
    # Memory of toe flex in the canvas, curved, imperfectly parallel.
    f = x + .004*y*y + .13*y
    trough = (1.55*exp(-((f-145)/3.7)**2) + .89*exp(-((f-153-.17*y)/3.1)**2)
              - .73*exp(-((f-149)/3)**2) + .84*exp(-((f-138+.17*y)/2.8)**2))
    z -= top*trough*(.67+.34*sin(y/12))
    y += ease*top*sin(a)*(.65*sin(x*.13+a*3.1)+.46*sin(x*.24-a*4.3))
    z += .38*ease*top*sin(.17*x+1.4*a)*sin(.29*y-.08*x)
    return xyz(x, y, z)


def fabric(x, a, offset=0):
    da = cloth(x,a+.0002) - cloth(x,a-.0002)
    dx = cloth(x+.002,a) - cloth(x-.002,a)
    outward = unit(np.cross(dx,da))
    return cloth(x,a)+outward*np.asarray(offset)[..., None], outward


def upper(mesh):
    x = 70-136.96*cos(np.linspace(0, pi, 94))
    a = np.linspace(-pi/2,pi/2,41)[:, None]
    p = cloth(x, a)
    y, z = p[...,1], p[...,2]
    rng = np.random.default_rng(7)
    v = (.98+.035*sin(x*.14+a*4)*cos(.19*y)+rng.normal(size=z.shape)*.022)
    v *= (.53+.47*smooth((z-lift(x)-20)/11))
    v *= (1-.32*exp(-((x+1)/50)**4-(y/36)**8))
    v *= (1-.19*exp(-((x-86)/56)**6-(y/24)**6))
    v *= (1-.11*exp(-((x+.004*y*y+.13*y-145)/3.7)**2))
    uv = xyz(x/96, np.broadcast_to(a*51/96,z.shape))
    mesh.cut(p, tint(dye('d8cdb8'),v), uv=uv)
    for i, flip in ((0, True),(-1,False)):
        q = p[:, i]
        q = np.vstack([q, [x[i], q[:,1].mean(), q[0,2]-.01]])
        faces = np.arange(len(q)-2)[:,None] + [0,1,0]
        faces[:,2] = len(q)-1
        mesh.add(q, faces if flip else faces[:, ::-1],
                 np.tile(dye('b1a490'), (len(q),1)), q[:,1:]/96)


def sock(mesh):
    # Rib-knit stocking, compressing between the cushioned collar and turn-up.
    a = np.linspace(0, 2*pi, 121)
    z = np.array([53,66,72,76,80,84,88,92,96,101,108,115,126,140,
                  154,171,193,210,220,227,230])[:,None]
    rx = np.interp(z,[53,66,79,85,104,121,154,165,190,230],
                   [33,36,42,43,38,35,23,20,12,3])
    ry = np.interp(z,[53,66,75,90,120,154,165,190,230],[21,23,29,31,31,29,24,16,3])
    rib = cos(30*a)
    r = .55*rib + .66*sin(5*a+z*.04) + 1.4*exp(-((z-98+4*sin(3*a))/5)**2)
    r += 2.7*exp(-((z-84)/11)**2)*sin(a)**6
    # The hidden upper stocking tapers to clear the shin during pitch.
    r *= 1-smooth((z-165)/61)
    p = xyz((rx+r)*cos(a)-2-2*smooth((z-120)/41),(ry+r)*sin(a),z)
    tone = (.92+.085*rib)*(.47+.53*smooth((z-74)/24))*(1-.42*smooth((z-99)/31))
    mesh.cut(p, tint(dye('d7d0bc',.9),tone), wrap=True,scale=68)
    close_ring(mesh,p[-1],True,dye('c0b49f',.9))



def sample(points, count):
    p = np.asarray(points, float)
    t = arc(p)
    return CubicSpline(t, p)(np.linspace(0, t[-1], count))


def basis(path, normal):
    tangent = unit(np.gradient(path, axis=0))
    across = unit(np.cross(normal,tangent))
    return across, np.cross(tangent,across)


def braid(mesh, path, normal, width, thick, color, sides=8, roll=0, flat=1):
    b, up = basis(path,normal)
    angle = np.linspace(0, 2*pi, sides+1)
    r = np.asarray(roll)[...,None]
    side = cos(r)*b + sin(r)*up
    height = cos(r)*up - sin(r)*b
    p = (path[:,None] + (side*np.asarray(width)[...,None])[:,None]*power(cos(angle),flat)[:,None]
         + (height*np.asarray(thick)[...,None])[:,None]*power(sin(angle),flat)[:,None])
    mesh.cut(p, tint(color,.92+.08*sin(angle)),wrap=True,scale=68)


def stitches(mesh, path, normal, color, pitch=3.65, radius=.33):
    # Each stitch pierces at both ends; a small tent profile catches grazing light.
    d = arc(path)
    count = int(d[-1]/pitch)
    k = (np.arange(count)[:,None]+[.11,.5,.89])*d[-1]/count
    p = CubicSpline(d,path)(k)
    n = unit(CubicSpline(d,normal)(k))
    b = unit(np.cross(n,np.gradient(p,axis=1)))
    p += n*np.array([0,.17,0])[None,:,None]
    q = np.stack([p-b*radius, p+n*radius*.8, p+b*radius],axis=1)
    idx = np.array([0,1,3,1,4,3,1,2,4,2,5,4])
    t = 9*np.arange(count)[:,None]+np.r_[idx,idx+3]
    c = tint(color,np.array([[.73,.84,.73],[.84,1,.84],[.73,.84,.73]]))
    uv = xyz(np.arange(3)*.016, np.arange(3)[:,None]*.005)
    mesh.add(q,t,np.tile(c,(count,1,1,1)),np.tile(uv,(count,1,1,1)))


THREAD = dye('f5edd9', .86)
EYES = np.arange(48,124,15)


def eye_a(x,sign):
    return sign*(.68-.263*(x-48)/75) - .025


def eye(mesh, x, sign):
    a = eye_a(x,sign)
    pos, n = fabric(x,a,2.38)
    i = unit(cloth(x+.1,a)-cloth(x-.1,a))
    j = np.cross(n,i)
    angle = np.linspace(0, 2*pi, 17)
    radial = cos(angle[:,None])*i+sin(angle[:,None])*j
    # Rolled, patinated nickel rim, dark recessed barrel with a fabric backing.
    ring = [(5.45,-.6,'776348'), (4.72,.45,'94816c'), (4.45,1.14,'d0c4aa'),
            (3.61,1.43,'e1d7c6'), (3.02,1.03,'80735d'), (2.82,.38,'39362e'),
            (.05,.30,'28251f')]
    q = np.array([pos+r*radial+h*n for r,h,_ in ring])
    c = np.array([dye(hue,.32) for _,_,hue in ring])
    mesh.cut(q,c[:,None],wrap=True,scale=12)


def tailoring(mesh):
    # Tongue and rolled binding. Lift just behind the top pair of eyelets.
    x = np.linspace(34,130,27)
    a = np.linspace(-.51,.49,13)[:,None]
    loft = 1.4+10*exp(-((x-34)/10)**2)*(1-.68*a*a)
    p,n = fabric(x+12*a*a,a,loft)
    mesh.cut(p,tint(dye('c9bda6'),.81+.16*smooth((abs(a)-.11)/.34)))
    braid(mesh,p[:,0],n[:,0],1.3,1.25,dye('c7bca9'))
    stitches(mesh,p[:,1],n[:,1],THREAD)
    # Low cut around ankle with a bound throat and warm grey lining.
    collar = sample([(45,-17,93),(28,-27,80),(5,-34,71),(-18,-35,74),
                     (-39,-32,81),(-53,-23,86),(-58,-3,90),(-55,18,87),
                     (-41,31,81),(-17,36,73),(3,37,69),(21,34,76),
                     (33,29,85),(45,24,93)],64)
    rad = unit(collar*xyz(1,1,0))
    up = np.zeros_like(rad)+[0,0,1]
    # Facing returns under the roll. Lower edge beds into the main quarter.
    v = np.linspace(0,1,9)[:,None]
    seat = collar-8*rad-41*up
    skirt = seat[None]+(collar-seat)[None]*v[...,None]
    skirt += (2.8*sin(pi*v)+1.4*v)[...,None]*rad
    mesh.cut(skirt,tint(dye('d6cab4'),.98-.19*v**5),flip=True)
    stitches(mesh,skirt[-2]+.3*rad,rad,THREAD)
    braid(mesh,collar-1.6*rad,up,4.8,3.8,dye('98876c'),10)
    braid(mesh,collar+1.55*rad,up,2.4,3.6,dye('d4c7b0'),8)
    stitches(mesh,collar+3.9*rad,rad,THREAD)
    for sign in (-1,1):
        # Flared facing extensions and twin rows of lockstitch.
        x = np.linspace(39,132,27)
        u = np.array([-1,-.95,-.84,-.64,-.25,0,.3,.64,.84,.95,1])[:,None]
        a = eye_a(x,sign)+sign*u*(.247-.052*smooth((x-48)/75))
        offset = 2.45-.29*u**2-2*smooth((abs(u)-.92)/.08)
        offset = offset*(.05+.95*smooth((132-x)/3.3)*smooth((x-39)/3.3))
        q,n = fabric(x-4*u*u,a,offset)
        mesh.cut(q,tint(dye('d8ccb4'),1-.45*abs(u)**10),flip=sign<0)
        for k in (3,7):
            stitches(mesh,q[k],n[k],THREAD)
        for x0 in EYES:
            eye(mesh,x0,sign)
        # Dropping quarter seam with a second curve wrapping the heel counter.
        for controls in [[(126,.625),(121,.8),(106,.94),(84,1.08),(70,1.28),(68,1.53)],
                         [(-42,.82),(-36,1.04),(-22,1.22),(1,1.32),(9,1.53)]]:
            coords = np.array(controls)*[1,45]
            x,a = sample(coords,23).T
            p,n = fabric(x,sign*a/45, .39)
            b,_ = basis(p,n)
            braid(mesh,p,n,1.08,.51,dye('b09c80'),6)
            for k in (-1,1):
                stitches(mesh,p+2.42*k*b,n,THREAD)
    # Bias-cut toe reinforcement, slightly skewed by the medial forefoot.
    a = np.linspace(-1.51,1.51,41)[:,None]
    u = np.array([-1.8,-1.15,-.4,.4,1.25,2.4,4,6,6.6])
    x = 164-12*sin(a)**2+2.6*sin(a)+u
    p,n = fabric(x,a,[.1,.37,.98,1.07,.82,.59,.63,.61,-.3])
    mesh.cut(p,tint(dye('d6c9af'),[.59,.66,.85,1,.97,.87,.94,.89,.76]))
    for i in [3,6]:
        stitches(mesh,p[:,i],n[:,i],THREAD,3.65)
    # Coarse grains caught at the edge of the vamp. Varied planar chips, not dots.
    rng = np.random.default_rng(413)
    a = rng.uniform(-1.31,1.31,138)
    x = rng.uniform(137,201,len(a))
    p,n = fabric(x,a,.36+1.0*((x>152)&(x<172)))
    b = unit(np.cross(n,[1,0,0]))
    h = np.cross(n,b)
    rad = rng.uniform(.22,.91,len(a))**1.18
    off = rng.uniform(0,2*pi,len(a))[:,None]
    angle = off+np.arange(5)*pi*.5
    rim = p[:,None]+rad[:,None,None]*(cos(angle)[...,None]*b[:,None]
                                     +.68*sin(angle)[...,None]*h[:,None])
    q = np.concatenate([rim,(p+.57*rad[:,None]*n)[:,None]], axis=1)
    t = np.arange(len(a))[:,None]*6+[0,1,5,1,2,5,2,3,5,3,4,5]
    c = tint(dye('c79f67',.72),rng.uniform(.52,1.35,len(a)))
    mesh.add(q,t,np.repeat(c,6,axis=0),np.tile(np.vstack([xyz(cos(angle[0]),sin(angle[0])),[0,0]])/20,(len(a),1)))



LACE = dye('f6efdb',.895)


def lacing(mesh):
    # Flat cotton braid; one diagonal rides over the other. Pull the tips
    # down and crimp them to the barrel at the twelve punched holes.
    def crossing(start, end, side, layer):
        u = np.linspace(0,1,18)
        x = start*(1-u)+end*u
        a = eye_a(start,side)*(1-u)+eye_a(end,-side)*u
        bow = sin(pi*u)
        x = x+.86*sin(u*pi*2)*side+.79*layer*bow+.85*bow*sin(start*.31)
        tension = smooth(bow/.51)
        p,n = fabric(x,a,3.05+1.68*smooth(bow/.16)+layer*2.35*tension-.55*bow)
        braid(mesh,p,n,1.98+1.47*tension,.84,LACE,10,
              .11*sin(2*pi*u+start)+side*(1-tension)*.37,.59)
    crossing(123,123,-1,0)
    for i,x in enumerate(EYES[:-1]):
        for side in (-1,1):
            crossing(x,x+15,side,int(side==1))
    up = np.array([0.,0.,1.])

    def ribbon(points, count, twist, width=3.53, normal=up):
        p = sample(points,count)
        roll = np.interp(np.linspace(0,1,count),np.linspace(0,1,len(twist)),twist)
        braid(mesh,p,normal,width,.96,LACE,10,roll,.58)
        return p

    ribbon([(48,-21,91),(48,-16,98),(50,-8,104),(52,5,107),(50,15,104),
            (48,22,100),(48,28,92.7)],22,[.18,.51,-.42,-.22],3.54)
    # Flattened loops with different drape and torsion, trailing under the knot.
    ribbon([(53,3,109),(55,14,108),(54,29,101),(57,43,94),
            (63,47,91),(70,44,89),(72,37,87),(69,24,94),
            (65,13,103),(57,5,109)],43,[.1,-.28,-.6,-1.24,-1.64,-2.36,-2.94])
    ribbon([(56,2,109),(60,-14,105),(63,-29,98),(59,-40,92),
            (53,-44,90),(49,-41,89),(47,-32,92),(48,-20,98),
            (51,-10,104),(55,4,109)],39,[-.14,.36,1.15,1.65,2.28,2.91,3.42])
    # Tucked crossover and the cinch; rounded side facets, not a sphere.
    ribbon([(48,9,103),(51,3,107),(57,2,109),(59,4,112),(53,6,114),
            (49,6,112),(47,5,109),(53,3,104),(59,0,105)],24,
           [1.42,1.71,1.51,1.78,1.45],3.64,np.array([0,1.,.04]))
    ribbon([(54,-7,105),(56,-5,110),(55,-4,113),(51,-2,114),
            (48,0,111),(50,2,107),(55,7,109)],18,[.2,-.12,.28],3.7,np.array([0,1.,.1]))
    tails = [[(58,5,106),(69,12,100),(80,20,91),(94,29,77),
              (99,36.5,65),(99,43,53)],
             [(52,1,105),(60,-6,104),(74,-14,95),(85,-21,84),
              (94,-28.3,67),(101,-35.8,53)]]
    for side,points in zip((1,-1),tails):
        path = ribbon(points,28,side*np.array([0,.31,-.36,-.94,-1.27]),
                      3.57-1.87*smooth((np.linspace(0,1,28)-.88)/.12))
        direction = unit(path[-1]-path[-2])
        aglet = path[-1]+direction*np.array([-1,0,1,8.5,9.2,9.6,10])[:,None]
        radius = np.array([1.51,1.88,1.75,1.74,1.81,1.52,.19])
        braid(mesh,aglet,[1,0,0],radius,radius*.81,dye('b8aa8d',.51),8)



# Stonewashed cotton/linen. Front at a=0, outseam at +pi/2.
KHAKI = dye('89876b',.865)
FELL = dye('b8ad89',.88)
GORE = np.linspace(-pi,pi,65)
SEAMS = [-pi/2, pi/2]
CUT = np.sort(np.r_[GORE, [a+d for a in SEAMS for d in (-.054,-.02,.024,.069)]])


def pleats(a,z,folds):
    # Each tuple describes one oblique crease in developed pattern space:
    # centre, angular position, vertical bias, half-width, extent, depth, bow.
    dent = np.zeros(np.broadcast(a,z).shape)
    for height,centre,bias,width,span,depth,curve in folds:
        d = a-centre
        q = (z-height-bias*sin(d)-curve*(1-cos(d)))/width
        arch = .48*exp(-((q+1.57)/1.52)**2) + .28*exp(-((q-1.42)/1.03)**2)
        dent += depth*(arch-exp(-q*q))*exp(-((2*sin(.5*d)/span)**2))
    return dent


CALF = [(164,.5,-10,5.6,.65,3,7), (183,-.31,23,9,.96,6.1,-15),
        (211,.98,-44,7.4,.74,5.5,26), (217,-1.7,-37,9,.68,4.7,36),
        (264,-.48,60,8.2,.51,3.8,28), (182,2.95,21,8.6,.93,6.7,30),
        (228,-2.61,-33,12,.87,5.6,-21), (296,1.98,-72,14,.82,4.4,64),
        (341,-1.8,82,11,.59,3.9,22), (392,.59,44,12,.74,4.3,28),
        (429,-.89,-32,7.7,.67,5.2,50), (445,1.93,-33,8,.95,6,-14),
        (454,3,17,8,.85,6.4,25), (419,-2.43,-42,10,.89,6,-42),
        (477,-2.33,26,6,.83,5.4,55), (465,.41,20,7.4,.64,3.8,-12)]


def trousers(mesh, sections, z, folds, stitching):
    a = CUT
    z = z[:,None]
    h, front, lateral, offset = np.array(sections).T
    rx, ry, center = [PchipInterpolator(h,v)(z) for v in (front,lateral,offset)]
    # Long folds fall under gravity but twist around the outer seam.
    twist = .073*sin(z*.014+.7)+.031*sin(z*.023)
    theta = a+twist
    fall = (2.3*cos(5*theta+z*.008)+1.2*sin(8*a+z*.016)
            +1.16*sin(3*theta-z*.019)+.64*cos(12*a-z*.023))
    dart = pleats(theta,z,folds)
    shade = .035*sin(8*a+z*.024)*cos(3*a-z*.019)+.027*sin(15*a-.052*z)
    d = abs(cos(a))
    seam = 1.65*exp(-((d-.05)/.036)**2)-1.0*exp(-(d/.025)**2)
    ease = smooth((ry-14)/41)*(.55+.45*smooth((abs(z-490)-7)/35))
    radius = ease*(fall+.88*dart+seam)
    p = xyz(center+(rx+radius)*cos(theta),(ry+radius)*sin(theta),z)
    v = (1+shade+.035*fall+.042*dart+.087*seam)
    v *= (.89+.11*smooth(abs(z-488)/11))
    v *= (1-.52*smooth((z-833)/96))
    v *= (.68+.32*smooth((z-149)/19))
    v *= (.73+.27*smooth((ry-31)/25))
    v += np.random.default_rng(42).normal(size=v.shape)*.018
    v[:,-1]=v[:,0]
    uv = xyz((a+pi)*68/133, -z/133)
    mesh.cut(p,tint(KHAKI,v),wrap=True,uv=uv)
    for side in SEAMS:
        # Single needle lockstitch alongside the felled seam.
        j = np.argmin(abs(a-side-.069))
        rows = (z[:,0]>stitching[0]) & (z[:,0]<stitching[1])
        path = p[rows,j]
        normal = unit(path*[1,1,0])
        stitches(mesh,path+.12*normal,normal,FELL,4.25,.34)
    return p


def close_ring(mesh, ring, top, color=KHAKI):
    q = np.vstack([ring[:-1],ring[:-1].mean(axis=0)])
    i = np.arange(len(q)-1)
    t = xyz(i,(i+1)%len(i),len(i))
    mesh.add(q,t if top else t[:,::-1],np.tile(tint(color,.25 if ring[0,2]>900 else .73),(len(q),1)),q[:,:2]/133)


def cuff(mesh):
    # Rolled twice. Traverse inside downwards, turn the soft lower radius,
    # then fold the fabric back into the opening just under the upper welt.
    a = CUT
    rim = np.array([(159,-6,.43),(131,-6,.55),(123,-5.7,.58),(120,-4.8,.66),
                    (118,-3.1,.71),(117.6,-.4,.78),(118.4,1.4,.91),
                    (120.1,2.2,1.07),(122.8,2.5,1.02),(128,2,1),
                    (142,2.4,.98),(149,2,.91),(151,1.6,.78),
                    (152.4,2.3,.94),(154.4,2.5,1.09),(156,1.5,1.07),
                    (156.45,.23,.88),(156.1,-1.3,.68),(154.2,-2.23,.54),
                    (147,-3.8,.43)])
    h,r,v = rim.T[:,:,None]
    def band(a,h,r):
        u = a+.014+.04*sin(a+h*.045)
        z = h+2.7*sin(a+.7)+1.65*sin(3*a+1.9)+1.2*cos(a*5+h*.07)
        rumple = 1.7*sin(4*a+.24+h*.019)+1.24*sin(6*a-h*.028)+.8*cos(9*a+.07*h)
        rumple += .75*cos(2*a)*sin(.25*h+sin(a*4))
        return xyz(-3+(52+r+rumple)*cos(u),(48.6+r+rumple)*sin(u),z)
    q = band(a,h,r)
    mesh.cut(q,tint(dye('a39b7d',.87),v*(1+.04*cos(9*a+h*.03))),wrap=True,scale=133)
    for k in (8,11):
        stitches(mesh,q[k]+unit(q[k]*[1,1,0])*.13,unit(q[k]*[1,1,0]),FELL,4.1,.32)
    # Exposed interior binding with subtle woven tracer and bartacks.
    for side in SEAMS:
        b = side + np.array([-.145,-.127,-.101,-.086,-.063,-.045,0,.06,.113,.139])
        p = band(b,h[6:17],r[6:17]+[0,.62,.7,.84,.83,.88,1.37,1.11,.82,.02])
        palette = ['756e57','b4ab8d','d1c5a5','875d43','875d43','cfc4a1',
                   'bab08a','c8c0a3','b7ac8e','716850']
        mesh.cut(p,tint(np.array([dye(k) for k in palette]),v[6:17]))
        for k in (2,7):
            stitches(mesh,p[:,k],unit(p[:,k]*[1,1,0]),THREAD,3.15,.42)


def shin(out):
    mesh = Pattern()
    cuff(mesh)
    sections = [(124,45,43,-3),(156,49,46,-3),(187,54,47,-4),
                (242,55,49,-6),(295,65,56,-10),(354,73,62,-10),
                (407,70,62,-4),(445,68,61,-1),(473,71,64,1),
                (486,70,63,2),(499,65,58,1),(517,56,52,0),
                (533,44,42,0),(544,31,29,0),(552,14,13,0),(554,4,4,0)]
    z = np.r_[124,138,np.arange(149,528,5),533,539,544,549,552,554]
    calf = trousers(mesh,sections,z,CALF,(156,488))
    close_ring(mesh,calf[-1],True)
    mesh.save(out/'SM_ShinStride.npz')



THIGH = [(500,-1.2,38,7.3,.8,4.8,29), (513,.77,-17,9,.71,5.6,-44),
         (523,2.4,29,8,.95,6.7,30), (540,-2.61,-26,9,.95,5.9,-46),
         (552,-.78,37,8,.59,4.7,33), (575,1.44,49,11,.83,5.7,38),
         (613,-1.27,-89,11,.67,5.9,42), (634,3.04,-36,12,.87,5.6,-17),
         (664,1.41,52,15,.74,4.7,-23), (724,-.17,-74,12,.56,4.4,52),
         (758,-2.13,-38,11,.79,7,-24), (791,1.67,-65,11,.62,5.3,-17),
         (804,.91,61,12,.75,4.9,39), (825,-.87,-58,11,.86,6,42),
         (860,-1.05,-31,10,.78,8,-53), (881,.18,43,9,.9,6.7,48)]


def thigh(out):
    mesh = Pattern()
    sections = [(427,4,4,0),(431,22,22,0),(442,41,40,0),
                (458,54,51,1),(474,65,58,2),(486,69,62,2),
                (497,71,64,2),(531,73,65,1),(583,77,68,0),
                (659,82,71,-1),(726,90,77,-3),(811,99,83,-6),
                (860,104,89,-10),(883,102,90,-13),(897,95,88,-18),
                (911,81,76,-27),(922,61,62,-41),(928,40,44,-56),
                (930,22,25,-67)]
    z = np.r_[427,428,431,436,442,np.arange(448,581,5),np.arange(584,903,7),
              909,914,918,923,927,930]
    leg = trousers(mesh,sections,z,THIGH,(491,896))
    close_ring(mesh,leg[0],False)
    close_ring(mesh,leg[-1],True)
    # Slanted hip-pocket lip follows the host folds. Rotate the jamb a few
    # degrees away from the seam as it rises; hide the inner bag at the join.
    rows = np.where((z >= 757)&(z<=896))[0]
    u = np.linspace(0,1,len(rows))
    a = 1.50-.65*u-.06*sin(u*pi)
    delta = np.array([-.112,-.082,-.043,-.021,0,.015,.037,.053,.069])
    q = np.array([CubicSpline(CUT,leg[j])(k+delta) for k,j in zip(a,rows)])
    norm = unit(np.cross(np.gradient(q,axis=1),np.gradient(q,axis=0)))
    depth = np.array([-.6,.54,1.6,2.3,2.8,2.45,.8,.45,-.58])
    q += norm*(depth[None,:]*smooth(sin(u*pi)/.45)[:,None])[...,None]
    mesh.cut(q,tint(KHAKI,[.92,.96,1.07,1.06,1.03,.82,.39,.45,.69]),scale=133)
    stitches(mesh,q[:,2],norm[:,2],FELL,4,.37)
    mesh.save(out/'SM_ThighStride.npz')



def weave(out):
    """Plain weave in warp/weft coordinates. No source pixels or external files."""
    from scipy.ndimage import map_coordinates
    from PIL import Image

    rng = np.random.default_rng(2027)
    y,x = np.indices((1024,1024),dtype=np.float32)/1024

    def noise(h,w):
        a = rng.standard_normal((h,w),dtype=np.float32)
        q = map_coordinates(a,[y*h,x*w],mode='grid-wrap',order=3)
        return q/q.std()

    def save(name,image):
        Image.fromarray(np.uint8(np.rint(255*image.clip(0,1)))).save(out/f'T_Stride{name}.png')

    # Thread paths wander slightly. Even counts ensure the over/under pattern joins.
    u = 108*x+.121*noise(13,17)+.031*noise(65,118)
    v = 124*y+.138*noise(19,15)+.04*noise(120,51)
    warp,weft = cos(pi*u),cos(pi*v)
    crossing = warp*weft
    wu = warp**2+.48*crossing
    wv = weft**2-.48*crossing
    slub = .53*noise(17,301)+.47*noise(320,22)
    fuzz = rng.standard_normal(x.shape,dtype=np.float32)
    twist = .5*(sin(2*pi*(3*u+v))+cos(2*pi*(3*v-u)))
    grain = np.maximum(wu,wv)+.09*slub+.061*twist+.056*fuzz
    h = grain*.83+.104*slub
    dx,dy = [(np.roll(h,1,k)-np.roll(h,-1,k))*.55 for k in (1,0)]
    save('Normal',unit(xyz(dx,dy,1))*.5+.5)
    # Broad salt bloom, clouding, linear slubs, small natural seed flecks.
    clouds = .041*noise(6,7)+.035*noise(16,21)+.051*noise(61,74)
    speckle = np.maximum(noise(201,210)-1.85,0)
    fleck = np.maximum(noise(390,404)-2.15,0)
    gray = .5+.14*(grain-grain.mean())+.042*slub+.042*fuzz+.5*clouds
    mark = .15*speckle+.24*fleck
    linear = xyz(gray-mark*.78,gray-mark,gray-mark*1.16+.13*clouds)
    save('Weave',1.055*linear.clip(.024,1)**(1/2.4)-.055)



def toe_guard(mesh):
    # The lower foxing gets a thin moulded, cross-hatched rand around the toe.
    s = np.linspace(-66,82,181)
    x,y = EDGE(s).T
    nx,ny = unit(EDGE(s,1)).T
    z = np.r_[4.9,5.5,np.linspace(6,13,9),13.5,14.2][:,None]
    hatch = cos(2*pi*s/3.29)*cos(pi*(z-6)/1.75)
    end = smooth((s+66)/4)*smooth((82-s)/4)
    fade = smooth((z-4.9)/.89)*smooth((14.2-z)/.9)*end
    depth = (.87+.245*hatch)*fade-.47
    p = xyz(x+ny*depth,y-nx*depth,z+lift(x))
    scuff = exp(-((s+26)/12)**2-((z-9+.085*(s+26))/2.1)**2)
    scuff += .72*exp(-((s-56)/24)**2-((z-6.2)/2.5)**2)
    f = .96+.057*hatch-.21*scuff-.10*(1-fade)
    f += np.random.default_rng(59).normal(size=f.shape)*.035
    mesh.cut(p,tint(dye('dfd7c6',.59),f),scale=16)


def weather(mesh):
    """Finite-range ambient occlusion from triangle solid angles, not sun lighting."""
    from scipy.spatial import cKDTree

    p,t,n,uv,c = [np.concatenate(a) for a in zip(*mesh.parts)]
    a,b,d = p[t].transpose(1,0,2)
    area = np.cross(b-a,d-a)*.5
    centers = (a+b+d)/3
    tree = cKDTree(centers)
    dark = np.zeros(len(p))
    for start in range(0,len(p),640):
        samples = p[start:start+640]
        links = cKDTree(samples).sparse_distance_matrix(tree,9,output_type='coo_matrix')
        i,j = links.row+start, links.col
        ray = centers[j]-p[i]
        r2 = links.data**2+.03
        cosine = np.maximum(0,(n[i]*ray).sum(axis=1)/np.sqrt(r2))
        projected = np.maximum(0,-(area[j]*ray).sum(axis=1)/np.sqrt(r2))
        gather = (1-1/np.sqrt(1+projected/(pi*r2)))*2*cosine*(1-r2/82)
        dark[start:start+len(samples)] = np.bincount(links.row,weights=gather,minlength=len(samples))
    # Suppress per-triangle stipple but retain the close cast under the knot.
    dark = 1-exp(-2.8*dark)
    smooth_dark = np.bincount(t.ravel(),np.repeat(dark[t].mean(axis=1),3))/np.bincount(t.ravel())
    c[:,:3] *= (1-.32*(.57*dark+.43*smooth_dark))[:,None]
    x,y,z = p.T
    # Subtle warm staining in the lower quarter, under the vamp flex line
    # and towards the outside shoulder of the right toe.
    f = x + .004*y*y + .13*y
    salt = .1*exp(-((f-145)/6.7)**2)*smooth((z-31)/12)
    salt += .19*exp(-((x-181)/18)**2-((y-28)/15)**2-((z-37)/10)**2)
    salt += .16*exp(-((x-188)/13)**2-((y+29)/11)**2-((z-46)/7)**2)
    salt += .18*exp(-((z-lift(x)-5)/5.5)**2)*(.51+.47*sin(x*.13+y*.28))
    salt *= .85+.15*sin(y*.97+x*.56)
    c[:,:3] *= 1-salt[:,None]*[.69,1,1.31]
    mesh.parts = [(p,t,n,uv,c)]


def build(out):
    shoe = Pattern()
    sole(shoe)
    upper(shoe)
    sock(shoe)
    tailoring(shoe)
    lacing(shoe)
    toe_guard(shoe)
    weather(shoe)
    shoe.save(out / 'SM_ShoeStride.npz')
    shin(out)
    thigh(out)
    weave(out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    build(parser.parse_args().out)