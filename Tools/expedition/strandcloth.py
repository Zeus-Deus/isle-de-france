"""An unloaded double-skin wing and released flying lines on the strand.

Local metres. Mount both parts at (38.60, 6.12, .30) with yaw +90 degrees.
The upper surface of the flying wing has rolled down against the beach.
"""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from assets import Assets, block, mesh
from hardware import Kit, srgb
import sail
import terrain
import geology
import collars


class Strand:
    """Evaluate the triangulated shore, not a tangent plane or water chart."""
    def __init__(self):
        x = geology.axis([28., (62., .125)])
        y = geology.axis([1.2, (6.9, .036), (13., .077)])
        p, _, _, aux = terrain.shore_mesh(x, y, tracks=False)
        off = aux[:, 0]
        p[:, 2] += geology.dune(*p[:, :2].T)*terrain.smooth(.6, 3., off)*(1.-terrain.smooth(7., 13., off))
        collars.lee_sculpt(p)
        grid = p.reshape(len(x), len(y), 3)
        self.x, self.y, self.z = x, y, grid[:, :, 2]
        self.coast = grid[:, 0, 1]-y[0]

    def __call__(self, inland, along):
        x, y = 38.6-along, 6.12+inland
        i = np.searchsorted(self.x, x)-1
        u = (x-self.x[i])/(self.x[i+1]-self.x[i])
        off = y-(self.coast[i]*(1.-u)+self.coast[i+1]*u)
        j = np.searchsorted(self.y, off)-1
        v = (off-self.y[j])/(self.y[j+1]-self.y[j])
        z = self.z
        return ((1.-np.maximum(u, v))*z[i, j]+np.minimum(u, v)*z[i+1, j+1]
                + np.maximum(0., u-v)*z[i+1, j]+np.maximum(0., v-u)*z[i, j+1]-.30)


def pleats(s, t, f):
    """An oblique rack of crushed cells. Keep both layers on the same bias."""
    chord = sail.frame(s)[-1]
    y = 3.49*s - .19*s**5 + .087*np.sin(7*s+.66) + .053*np.sin(14*s-1.)
    a = (t-.465)*chord
    # The loose end curls inland. A gathering pull around the port brake
    # skews the rake of the other half. Neither edge follows a straight line.
    x = (.49*a + .23*s + .28*s**4 + .147*np.sin(4.44*y+.816)
         + .216*np.cos(1.73*y+.94) + .043*np.cos(10.47*y-.82)
         + a*(.083*np.sin(2.85*y)+.037*np.cos(6.78*y)))
    r = y + .083*np.sin(2.2*a+1.6*y) + .067*np.sin(4.2*a-2.7*y)
    cells = np.sin(np.pi*f)**1.4
    x -= (.011+.007*np.cos(5.1*y))*cells*(np.exp(-t*18)+.58*np.exp((t-1)*23))
    # The long folds merge and split, unlike the crossing fine creases.
    p = a + .161*np.sin(2.13*y+.36*a)+.057*np.sin(5.1*y+2.67*a)
    b = y + .14*np.sin(3.43*a-1.6*y)+.04*np.sin(6.1*a+3.26*y)
    h = (np.sin(8.35*p+.73*np.cos(2.2*b))+.61*np.cos(5.24*b+2.41*p)
         + .47*np.sin(14.51*b-4.9*p) + .36*np.cos(14.5*p+3.8*b))
    wrinkle = (np.sin(22.7*b+9.21*a)+.66*np.cos(28.1*a-13.2*b)
               - 1.42*np.exp(-4.9*np.sin(15.1*b-9.74*a)**2)
               + .42*np.sin(38.1*b-17.24*p+.74*np.sin(10.3*a)))
    bound = np.minimum(1., (1.-abs(s))*12.)**.62
    # Air stays in two soft rolls; most of the other cells have fallen flat.
    puff = np.exp(-((y-1.42)/.76)**2) + .71*np.exp(-((y+1.17)/.54)**2)
    fullness = (.058+.054*puff+.021*np.cos(3.8*y)+.018*np.sin(4.25*a))*(.39+.61*bound)
    ridge = fullness*(1.+np.tanh(.98*h-.12))
    ridge += .018*(1.+np.cos(8.2*b+3.1*p))*(.76+.24*np.sin(12*a))
    # A bias crease rises almost vertically on its seaward face and rolls
    # away on the lee side. Break it where the neighbouring seams pull tight.
    shift = a+.22*np.cos(2.6*y)+.068*np.sin(4.4*y+1.2*a)
    roll = (.039+.025*np.cos(4.5*y))*np.exp(-3.1*np.sin(5.17*shift+.43*y)**2)
    x += .017*np.sin(10.34*shift+.86*y)*np.cos(2.7*y)
    pinch = .012*np.exp(-8.1*np.cos(10.91*p+3.11*b)**2)
    ridges = ridge + roll - pinch + .014*cells*(1.+.71*np.sin(6.*a+5.1*y)) + .012*wrinkle
    # Taper the hems without losing every rumple under the doubled edge.
    height = .004+np.maximum(0., ridges)*(.46+.54*bound)*(.12+.88*terrain.smooth(1., .82, t))
    height *= .51+.49*terrain.smooth(0.,.16,t)+.34*puff*np.exp(-t*9.)
    mouth = (.014+.037*cells)*(.54+.46*np.sin(4.12*y+.6))*bound
    height += mouth*np.exp(-t*12.)
    # Pinch groups of neighbouring intakes flat; let only a few ribs stand
    # proud of the lip. The same pressure loss breaks up the next roll.
    pinch = terrain.smooth(-.21,.57,np.cos(6.7*y+.41)+.55*np.sin(13.*y))
    height *= 1.-.83*pinch*np.exp(-7.*t)
    height *= .68+.32*terrain.smooth(-.69,.06,np.sin(6.65*b-3.68*p))
    x += .017*np.sin(15.9*b-5.67*p)+.013*np.sin(12.*a+10.*y)
    r += .022*np.sin(8.7*a+4.9*y)+.013*np.cos(17.2*b-4.*a)
    # Sparse underside tucks ease into the compressed skin at the trailing edge.
    foot = .002 + np.minimum(.63*height, .095*ridge+.003)*terrain.smooth(.11, .0, t)
    foot += np.minimum(.72*height, .078*ridge+.007)*terrain.smooth(.84, 1., t)
    return x, r, foot, height, wrinkle, cells


def cloth(kit, floor):
    seats, surface = {}, []
    # Chart is shared by the plies. Preserve the graded ribs, double pinstripe,
    # asymmetric port witnesses, tip bars and dye order of the flying cloth.
    for i in range(-sail.HALF, sail.HALF):
        f = np.array([0., .057, .146, .25, .374, .5, .626, .75, .854, .943, 1.])[:, None]
        s = (i+f)/sail.HALF
        s += .075*(s-s**5)+.028*(s-s**13)
        cut = .181+.177*s**2+.325*s**6
        stops = [0., cut-.046, cut-.027, cut-.010, cut, .84, .977, .994, 1.]
        counts = (11, 1, 1, 1, 43, 9, 1, 1)
        idx = np.r_[0, np.cumsum(counts)]
        t = np.hstack([a+(b-a)*np.arange(n)[None,:]/n+0*s for a,b,n in
                       zip(stops, stops[1:], counts)]+[1.+s*0])
        dyes = sail.membrane(i, False)[-1]
        x, y, foot, height, crease, cells = pleats(s, t, f)
        sand = floor(x, y)
        top = np.stack((x, y, sand+foot+height), -1)
        bottom = np.stack((x, y, sand+foot), -1)
        surface.append(top[:-1]); seats[i] = top[0]
        chart = np.stack((5.56*s+0*t, t*sail.frame(s)[-1]), -1)
        seam = np.exp(-19.*np.minimum(f, 1.-f))
        tone = ((1.-.31*seam+.03*crease)*(.967+.031*np.cos(3.9*i))
                *(.69+.31*terrain.smooth(0., .115, height)))
        tone[:, [0, -1]] *= .72
        transmission = .54-.22*seam-.08*(t<.13)
        for p, up in ((top, True), (bottom, False)):
            # Increasing span then increasing chord points down in this pose.
            sail.skin(kit, (p, chart, tone if up else tone*.77, transmission, idx, dyes), not up)
        # Fold the gold lips inward into irregular, shallow shadowed throats.
        for j in (0, -1):
            a, b = top[:,j], bottom[:,j]
            rim = np.stack((a, b), 1)
            if j or abs(i+.5)>19:
                kit.add(rim, mesh.grid(len(f), 2), (sail.RUST, .22, 0., 0.), rim[:,:,[1,2]])
            else:
                inside = rim*.63 + np.stack((top[:,2], bottom[:,2]), 1)*.37
                open_half = .37*cells[...,None]
                inside = inside.mean(1,keepdims=True)+(inside-inside.mean(1,keepdims=True))*(.21+2.*open_half)
                throat = np.concatenate((rim[:,:1], inside, rim[:,1:]), 1)
                for j, dye in enumerate(('d88a39','674127','e19a40')):
                    strip = throat[:,j:j+2]
                    kit.add(strip, mesh.grid(len(f),2), (dye,.19,0.,0.), strip[:,:,[1,2]])
        if abs(i+.5)>21:
            k = 0 if i<0 else -1
            hem = np.stack((top[k], bottom[k]), 1)
            kit.add(hem, mesh.grid(len(t[0]), 2), (sail.RUST, .24, 0., 0.), hem[:,:,[0,2]])
    surface.append(top[-1:])
    return seats, np.concatenate(surface)


def loose_ends(kit, floor, side):
    """Two brake loops and a quarter twist where the three tapes separate."""
    theta = .34 if side>0 else -.54
    axis = np.array([np.sin(theta), np.cos(theta)])
    cross = np.array([axis[1], -axis[0]])
    seat = np.array([-.455+.169*side, -4.175+.079*side])

    def point(dx, dy, z):
        x,y = seat+dx*cross+dy*axis
        return np.array([x, y, floor(x, y)+z])

    up = np.array([0.,0.,1.])
    loop = [point(x, y, h) for x,y,h in
            [(0., .123,.007), (-.043,.071,.013), (-.063,.009,.009), (-.044,0.,.011),
             (0.,0.,.011), (.044,0.,.011), (.063,.009,.009), (.044,.068,.011), (0.,.123,.007)]]
    sail.tape(kit, loop, .013, .0039, up, sail.GOLD, '96532c', 46)
    center = point(0.,0.,.0126)
    width = np.r_[cross, 0.]
    kit.cord([center-.053*width, center+.053*width], .0119, sail.INK, n=14,s=2)
    for sign in (-1,1):
        for start,r,dye in ((.043,.0125,sail.TURMERIC),(.05,.013,sail.RUBBER)):
            kit.shaft(center+sign*width*start, center+sign*width*(start+.004), r, dye, n=10)
    # Smoothly roll the tape about its tangent; extra bar tacks at the keeper.
    fork = point(-.067,.168,.017)
    sail.tape(kit,[point(-.048,0.,.009),point(-.083,.076,.008),fork],.024,.0056,
              up,'263338','547172',20,'d9b469')
    kit.box(fork,(.039,.028,.011),.003,sail.INK,turn=(0.,0.,-np.degrees(theta)),N=2)
    kit.shaft(fork+.004*up,fork+.008*up,.005,sail.OXIDE,n=10)
    heads = []
    for j in range(3):
        dye = sail.BINDINGS[j]
        u = np.linspace(0.,1.,30)[:,None]
        offset = (j-1)*(.009+.03*u)-.067 + .017*np.sin(4.4*u)*side
        run = .168+(.222-.018*j)*u
        xy = seat+offset*cross+run*axis
        z = floor(*xy.T)+.005+.012*(1.-u[:,0])+.016*np.sin(np.pi*u[:,0])**2
        path = np.c_[xy,z]
        tangent = mesh.unit(np.gradient(path,axis=0))
        span = mesh.unit(np.cross(tangent, up))
        roll = side*(.35+.59*j)*np.sin(np.pi*u)**2
        span = span*np.cos(roll)+np.cross(span,tangent)*np.sin(roll)
        n = np.cross(span, tangent)
        ring = np.array([[-1,-1],[-.72,-1],[.72,-1],[1,-1],[1,1],[.72,1],[-.72,1],[-1,1],[-1,-1]])
        tape = path[:,None]+.00825*span[:,None]*ring[None,:,0:1]+.0022*n[:,None]*ring[None,:,1:2]
        pigment = np.where((abs(ring[:,0])>.8)[:,None],srgb(dye),srgb('222f33'))
        c = np.c_[np.tile(pigment,(len(path),1)), np.full(tape.size//3,.716)]
        kit.add(tape,mesh.grid(*tape.shape[:2]),(c,np.tile([0.,.963],(len(c),1))),tape[:,:,:2]*8.)
        kit.cord(tape[6:-2,5]+.0002*n[6:-2],.00047,sail.braid('dcc993'),n=4,s=1)
        tip = path[-1]+.011*tangent[-1]
        a = np.linspace(0.,2*np.pi,19)[:,None]
        kit.cord(tip+.015*np.cos(a)*tangent[-1]+.0095*np.sin(a)*span[-1],.0021,sail.ALLOY,n=7,s=1)
        heads.append(tip+.015*tangent[-1])
    heads.append(point(0.,.123,.007))
    return heads


def relief(skin, floor):
    # Intersect local verticals with the indexed face grid before laying line.
    faces = skin.reshape(-1,3)[mesh.grid(*skin.shape[:2])]
    tree = cKDTree(faces[:,:,:2].mean(1))

    def sample(xy):
        d, ids = tree.query(xy,k=40)
        a,b,c = np.moveaxis(faces[ids],2,0)
        b,c = b-a,c-a
        e = xy[:,None,:]-a[:,:,:2]
        def det(r,s):
            return r[:,:,0]*s[:,:,1]-r[:,:,1]*s[:,:,0]
        den = det(b,c)
        u,v = det(e,c)/den,det(b,e)/den
        hit = (u>=-1.e-6)&(v>=-1.e-6)&(u+v<=1.000001)
        h = a[:,:,2]+b[:,:,2]*u+c[:,:,2]*v
        return np.maximum(floor(*xy.T), np.where(hit,h,-1.).max(1))
    return sample


def rig(kit, seats, skin, floor):
    height = relief(skin, floor)
    for side in (-1,1):
        heads = loose_ends(kit, floor, side)
        for j,start in enumerate(heads):
            # Part of the cascade is tucked under the cloth. The exposed
            # lengths turn once at the pile before splaying to the seams.
            k = j+2*side
            edge = -1.02+.047*k
            guide = [start[:2], start[:2]+[.026*k,.147],
                     [edge+.12*np.sin(k),-3.23+.085*j], [edge+.03,-2.89+.027*k]]
            if j in (0,3):
                direction = 1. if side<0 else -1.
                guide[2:2] = [np.array([edge+.19*direction,-3.56]),
                              [edge-.08*direction,-3.47],[edge-.133*direction,-3.645],
                              [edge+.024*direction,-3.68]]
            if side>0:
                guide.extend([[edge-.17,-2.46],[edge+.15,-1.84],[edge-.272,-1.10],
                              [edge-.284,-.59],[edge-.201,-.16]])
            dye = sail.BINDINGS[j]
            junction = np.asarray(guide[-1])

            def lay(knots, radius, colour, first=None, last=None):
                knots = np.asarray(knots)
                d = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(knots,axis=0),axis=1))]
                u = np.linspace(0.,d[-1],max(22, int(d[-1]/.028)))
                xy = CubicSpline(d,knots,bc_type='natural')(u)
                z = height(xy)+radius+.0007
                # Span tiny hollows rather than trace every grain or pleat.
                z = np.maximum(z, gaussian_filter1d(z,2.1,mode='nearest'))
                if first is not None:
                    z += (first[2]-z[0])*np.exp(-u/.06)
                if last is not None:
                    z += (last[2]-z[-1])*np.exp((u-d[-1])/.04)
                points = np.c_[xy,z]
                kit.cord(points, radius, sail.braid(colour), n=5,s=1)
                return points[-1]

            end = lay(guide,.00213,dye,start)
            for i,rib in enumerate((5,11,17,21)):
                target = seats[rib*side][[8,24,38,61][j]]
                mid = .48*junction+.52*target[:2]+[.13*np.sin(2.62*i+2.7*j),.11*np.cos(k+1.6*i)]
                lay([junction,mid,target[:2]],.00155,'594d41' if j!=3 else 'a36a33',end,target)
                # Short doubled eye in the rib colour, not a floating knot.
                kit.shaft(target, target+[0.,0.,.009], .0065, sail.braid(dye), end=.0025, n=7)


def build(lib):
    floor = Strand()
    hull, harness = Kit(), Kit()
    seats, skin = cloth(hull, floor)
    rig(harness, seats, skin, floor)
    hull.write(lib,'SM_SailSpent','M_SailLawn')
    harness.write(lib,'SM_SailCords')


if __name__ == '__main__':
    import sys
    if len(sys.argv)!=2:
        raise SystemExit('usage: strandcloth.py OUTPUT')
    library = Assets(sys.argv[1])
    build(library)
    library.commit()
