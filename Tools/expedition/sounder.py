"""Running board for the open launch. MOUNTS are launch-local metres.

Install all three parts unrotated. Rotate the hand around NORMAL, the
flip slate around RIGHT. The red end rests at UP; positive turns go right.
"""
import numpy as np
from assets import Assets, block, mesh
from hardware import Kit, basis, srgb


# A little toe-in towards the helm. Row vectors, orthonormal in launch space.
_y, _p = np.deg2rad([-17., 72.])
RIGHT = np.array([-np.sin(_y), np.cos(_y), 0.])
UP = np.array([np.cos(_y)*np.cos(_p), np.sin(_y)*np.cos(_p), np.sin(_p)])
NORMAL = np.cross(UP, RIGHT)
FRAME = np.stack((UP, RIGHT, NORMAL))
CENTRE = np.array([.752, .025, 1.558])
SLATE_OFFSET = -.177*UP-.010*RIGHT
MOUNTS = {'SM_RunningBoard': tuple(CENTRE), 'SM_Telltale': tuple(CENTRE),
          'SM_LegCard': tuple(CENTRE+SLATE_OFFSET)}

# Millimetres at the bench: up the face, across it, out towards the eye.
U, R, N = np.eye(3)
O = np.zeros(3)
INK = ('141e20', .65, .015, .18)
GUM = ('2c3634', .75, .02, .44)
ENAMEL = ('346368', .46, .10, .48)
SEAM = ('1b3439', .58, .25, .48)
BRASS = ('bc9459', .44, .68, .47)
CAST = ('768180', .49, .67, .42)
RIM = ('bbc0b6', .32, .77, .31)
BONE = ('f3e7c7', .66, .01, .16)
RED = ('f33714', .44, .04, .13)
DARK_RED = ('bf260c', .52, .03, .17)
PAPER = ('dfd6b7', .78, .01, .28)
OCHRE = ('e6a535', .58, .04, .42)
TAPE = ('c89f62', .77, .02, .76)
LEAD = ('555e59', .71, .10, .25)
SALT = ('abb4a3', .54, .39, .53)


class Bench(Kit):
    def box(self, o, size, bevel, col, turn=None, N=2):
        start = len(self.parts)
        super().box(o, size, bevel, col, turn, N)
        for _, _, uv, *_ in self.parts[start:]:
            uv *= .001

    def tube(self, a, b, r, col, end=None, n=20, caps=True, grip=0.):
        """Turned stock. Roll the lip; split the normals at each cap."""
        a, b = np.asarray(a), np.asarray(b)
        z = b-a
        h = np.linalg.norm(z)
        s = r if end is None else end
        e = min(.19*h, .14*r, .14*s, 1.55)
        self.lathe(a, z, [(0, r-e), (.33*e, r-.21*e), (e, r),
                          (h-e, s), (h-.33*e, s-.21*e), (h, s-e)], col, n, grip)
        p, _, uv, *_ = self.parts[-1]
        uv[:, 1] *= .001
        if caps:
            verts = p.reshape(-1, n+1, 3)
            i = np.arange(n)
            fan = np.c_[0*i, i+1, (i+1) % n+1]
            for c, ring, t in [(a, verts[0], fan[:, ::-1]), (b, verts[-1], fan)]:
                points = np.vstack((c, ring[:-1]))
                self.add(points, t, col, (points-c) @ basis(z)[:2].T*.009)

    def band(self, a, b, col, n=112, angles=(0., 360.), o=O):
        """One conical strip, (radius,height) pairs in exterior order."""
        t = np.deg2rad(np.linspace(*angles, n+1))[:, None]
        q = np.cos(t)*U+np.sin(t)*R
        v = np.stack([o+r*q+h*N for r, h in (a,b)])
        self.add(v, mesh.grid(2,n+1)[:, ::-1], col, v[..., :2]*.008)

    def write_at(self, lib, name):
        for p, *_ in self.parts:
            p[:] = p @ FRAME*.001
        self.write(lib, name, mat='M_SurveyMetal', nanite=False, collision=False)

    def paint(self, xy, h, col):
        # Convex print patches in drawing order (horizontal, vertical).
        p = np.array([(y,x,h) for x,y in xy])
        t = np.array([(0,i,i+1) for i in range(1,len(p)-1)])
        if np.cross(p[1]-p[0], p[2]-p[0])[2] < 0:
            t = t[:, ::-1]
        self.add(p, t, col, p[:,:2]*.013)

    def line(self, xy, h, width, col):
        # Hand-stroked stripe with mitres. Widths can taper along the path.
        xy = np.array(xy, float)
        d = mesh.unit(np.diff(xy,axis=0))
        m = mesh.unit(np.vstack([d[0], d[:-1]+d[1:], d[-1]]))
        w = np.broadcast_to(width, len(xy))*.5/(m*np.vstack([d,d[-1]])).sum(1)
        shift = np.c_[-m[:,1], m[:,0]]*w[:,None]
        edge = np.stack([xy+shift, xy-shift],1)
        p = np.concatenate([edge[:,:,::-1], np.full((*edge.shape[:2],1), h)], -1)
        self.add(p, mesh.grid(len(xy),2), col, p[:,:,:2]*.012)

    def screw(self, at, radius, angle=0, col=BRASS):
        p = np.array(at)
        self.tube(p-.2*N, p+.57*N, radius*1.28, INK, n=14)
        self.tube(p+.42*N, p+1.54*N, radius, col, .89*radius, 16)
        self.box(p+1.55*N, (.22*radius,1.43*radius,.23), .084, INK, (0,0,angle))


def cradle(k):
    # Split saddles fit the 30 mm vertical port return. These parts are
    # fitted in launch coordinates first, then brought back to the bench.
    first = len(k.parts)
    for z, y in [(1382,.84), (1433,.51)]:
        o = np.array([990.,y,z])
        for side in (-1,1):
            for h1,h2,r,col in [(-14,14,17.4,GUM),(-11,11,22,CAST)]:
                # Split along the bolt line. Narrow seams expose the liner.
                arc = np.linspace(-1.54,1.54,28)+(np.pi if side<0 else 0)
                q = np.cos(arc[:,None])*U+np.sin(arc[:,None])*R
                inner = 14.56 if col==GUM else 17.
                section = [(inner,h1),(r-1,h1),(r,h1+1),(r,h2-1),(r-1,h2),(inner,h2)]
                for (a,b),(c,d) in zip(section,section[1:]):
                    v = np.stack([o+q*a+N*b,o+q*c+N*d])
                    k.add(v,mesh.grid(2,len(arc))[:,::-1],col,v[:,:,[1,2]]*.008)
            for s in (-1,1):
                k.box(o+side*5*U+s*25*R,(8.6,14,18),1.6,CAST)
            b = o+side*26*R
            k.tube(b-14*U, b+14*U, 2.45, RIM, n=10)
            k.tube(b-13*U, b-9*U, 4.65, BRASS, n=6)
            k.tube(b+9*U, b+14*U, 4.85, RIM, n=6)
    # Welded arms double as a carrying grip off the rail.
    joints = []
    for z,y,h,b in [(1382,.84,-44,16),(1433,.51,17,11)]:
        o = np.array([971.,y,z])
        end = CENTRE*1000+np.array([h,b,-68]) @ FRAME
        joints.append((o,end))
        k.tube(o+4*U,o-20*U,11,SEAM,n=24)
        k.tube(o-11*U,end,9.1,CAST,n=24)
        for t in (.09,.89):
            p = o-11*U
            k.tube(p+(end-p)*t,p+(end-p)*(t+.04),10.4,RIM,n=18)
    (a,b),(c,d) = joints
    k.tube(.66*a+.34*b-8*U,.45*c+.55*d-4*U,6,ENAMEL,n=16)
    gland = np.array([926.,108.,1362.])
    k.tube(gland-3*N,gland+5*N,13,GUM,n=26)
    k.tube(gland+4*N,gland+12*N,10,BRASS,8.4,8)
    k.tube(gland+11*N,gland+26*N,7,INK,5.6,16)
    begin = CENTRE*1000+np.array([-26,48,-83]) @ FRAME
    k.cord([begin,begin-23*NORMAL,[878,60,1490],[898,81,1470],
            [916,102,1446],[925,109,1418],gland+23*N],4.7,GUM,14,7)
    for p,*_ in k.parts[first:]:
        p[:] = (p-CENTRE*1000) @ FRAME.T
    k.box([-13,14,-66],(91,40,14),6,SEAM,N=3)
    for h,b in [(-44,16),(17,11)]:
        p = np.array([h,b,-62.])
        k.tube(p,p-18*N,15,CAST,13,22)
        k.tube(p-14*N,p-21*N,11.4,BRASS,n=20)
    p = np.array([-26,48,-58.])
    k.tube(p,p-11*N,12,CAST,n=18)
    k.tube(p-10*N,p-17*N,10.4,BRASS,n=8)
    k.tube(p-16*N,p-32*N,8,INK,5.7,16)
    for j in range(4):
        k.tube(p-(17+j*3)*N,p-(19+j*3)*N,8.8-j*.48,GUM,n=16)


def pod(k):
    # Cast cup, elastomer seal, black shadow line and turned bezel.
    k.tube(-66*N, -43*N, 65, SEAM, 89, 84)
    k.tube(-47*N, -10*N, 95, ENAMEL, 104, 112)
    k.tube(-15*N, -7*N, 105, GUM, n=112)
    k.tube(-8*N, -.3*N, 106, SEAM, n=112)
    k.tube(-1.5*N, O, 91, BONE, n=112)
    section = [(104,-6), (107,-4), (107,5), (105,8), (103,9), (95,9),
               (94,8), (93,8), (91,7), (88,1), (88,0)]
    for a,b,col in zip(section, section[1:], [CAST,ENAMEL,ENAMEL,CAST,SEAM,
                                              RIM,BRASS,INK,INK,GUM]):
        k.band(a,b,col)
    # The ivory insert has a darker wash along the rolled lip.
    for r1,r2,colour in [(87.6,85.8,INK), (69,67.8,LEAD), (53,52.4,TAPE)]:
        k.band((r1,.19), (r2,.19), colour)
    for i in range(72):
        a = i*5
        width, length = (3.4,14) if not i%6 else ((2,9) if not i%3 else (1.3,5))
        k.band((86,.34), (86-length,.34), INK, 2, (a-width/2, a+width/2))
        if not i%9:
            a = np.deg2rad(a)
            d, q = np.array([np.sin(a),np.cos(a)]), np.array([np.cos(a),-np.sin(a)])
            w, l = (7,55) if i%18==0 else (3.3,61)
            k.paint([d*68+w*q,d*l,d*68-w*q],.38,INK)
    # Paired painted dashes either side of the safe line, one split aft.
    for d in (-1,1):
        k.band((75,.46), (71,.46), ENAMEL, 8, sorted((d*3,d*22)))
        k.band((84,.51), (78,.51), INK, 5, sorted((d*86,d*94)))
        k.line([(d*13,-53),(d*7,-53),(d*3,-47)],.35,2.4,INK)
        k.line([(d*14,42),(d*14,50),(d*6,58)],.45,3.8,INK)
        k.box([99,d*7,10], (16,5.6,7), 1.8, BRASS)
        k.box([100,d*7,13.4], (10,3.6,.68), .26, BONE)
    k.box([100,0,9.12], (14,4,.78), .32, OCHRE)
    for i,a in enumerate(np.deg2rad([26,79,139,220,286,332])):
        k.screw(99*(np.cos(a)*U+np.sin(a)*R)+9*N,2.8,i*137,RIM if i==2 else BRASS)
    # Service fasteners and ribs on the exposed taper of the back casting.
    for angle in [46,135,210,312]:
        a = np.deg2rad(angle)
        p = 49*(np.cos(a)*U+np.sin(a)*R)-66*N
        k.tube(p+N,p-1.6*N,5.6,GUM,n=22)
        k.tube(p-N,p-4.1*N,4.4,BRASS,n=6)
        k.tube(p-3.8*N,p-4.8*N,2.1,CAST,n=12)
    for angle in range(0,360,20):
        t = np.deg2rad(angle)
        d = np.cos(t)*U+np.sin(t)*R
        k.tube(d*68-63*N,d*85-46*N,2.8,CAST,3.8,10)
    k.tube(-N, 2*N, 9.5, CAST)
    k.tube(1.7*N, 5*N, 3.9, BRASS)


def hand(k):
    # The long blade is a folded strip, not a second compass rose.
    k.tube(4*N, 8*N, 11.6, INK, n=40)
    k.tube([-36,0,5], [0,0,5], 2.4, SEAM, 2, 12)
    k.tube([-32,0,2.7], [-32,0,7.5], 6.6, BRASS, n=28)
    k.tube([-32,0,7.2], [-32,0,7.9], 4.1, SEAM, n=22)
    k.tube(7*N, 11*N, 8.6, BRASS, 7.7, 40)
    k.tube(10*N, 12*N, 5.2, INK, n=32)
    k.tube(11*N, 12.6*N, 2.8, RIM, n=24)
    stations = [(4,5.2), (50,7.2), (52,12), (80,.38)]
    for side, col in [(-1,RED), (1,DARK_RED)]:
        for x,y,z,w in [(side,4.,0,7.5),(0,3.2,side,4.)]:
            p = np.array([[(l, x*r, y), (l, z*r, w)] for l,r in stations])
            t = mesh.grid(len(stations),2)
            k.add(p, t if side<0 else t[:,::-1], col, p[:,:,:2]*.01)
    k.add(np.array([[80,-.38,4],[80,0,7.5],[80,.38,4],[80,0,3.2]]),
          np.array([[0,2,1],[0,3,2]]), DARK_RED)


def note(k, reverse):
    # Two sides of the same bit of taped laminate. A wax pencil approach
    # between two interrupted breakers; the reverse records the second leg.
    i = len(k.parts)
    k.box(3*N, (100,128,1), .46, PAPER)
    k.box([-32,36,3.83], (29,48,.84), .29, TAPE, (0,0,-4))
    for x in (-55,55):
        k.line([(x,42),(x-3,42)],3.81,1.3,LEAD)
        k.line([(x,41),(x,37)],3.81,1.3,LEAD)
    # Blunt, irregular brush letters. Keep both digits off the tape edges.
    k.line([(20,-27),(21,-24),(24,-22),(29,-22),(32,-25),(32,-29),
            (21,-37),(21,-41),(34,-41)],4.66,[3,4,4,4.6,4.5,4.3,4,4.4,4],INK)
    k.line([(49,-22),(45,-23),(41,-27),(39,-33),(39,-39),(42,-42),
            (48,-42),(51,-39),(51,-34),(48,-31),(44,-31),(40,-33)],4.71,
           [3.4,4,4.3,4.6,4.2,4,4.2,4.4,4,4.3,4,3.5],INK)
    for d in (-1,1):
        # Split tide notch, echoed at the heel of the scale.
        k.line([(-31+22*d,-26),(-31+11*d,-26),(-31+3*d,-35)],3.92,5.2,INK)
        k.line([(-31+23*d,-34),(-31+15*d,-34),(-31+9*d,-41)],3.84,3.4,ENAMEL)
    if reverse:
        for d in (-1,1):
            k.line([(d*50,24),(d*37,24),(d*29,12),(d*34,5),(d*49,5)],3.84,4.8,INK)
            k.line([(d*55,-2),(d*39,-2)],3.92,3.4,ENAMEL)
        k.band((25,3.90),(18.5,3.90),DARK_RED,54,o=12*U)
        k.band((15,3.79),(13,3.79),INK,42,o=12*U)
        k.line([(-5,12),(-1,7),(9,18)],4.07,4,INK)
    else:
        k.band((11.8,3.94),(6.1,3.94),DARK_RED,42,o=31*U+4*R)
        # Combs with staggered teeth. The gap, not the teeth, is the route.
        for d in (-1,1):
            for j in (0,1):
                y = 10-16*j
                x = (12+4*j)*d
                k.line([(x,y-2),(d*31,y+1),(d*55,y)],3.87,[4.3,5.4,4.2],INK)
                for t in range(4):
                    a = d*(16+4*j+t*10)
                    k.line([(a,y-2),(a+d*4,y+6.6-abs(t-2)*.7)],4.03,[4,2.5],INK)
        k.line([(-5,-28),(-4,-17),(-1,-5),(1,7),(4,16)],4.06,[1.6,3,3.3,3.2,2.2],DARK_RED)
        k.line([(-5,10),(4,17),(9,9)],4.21,3.3,DARK_RED)
        k.line([(-9,-25),(-5,-12),(-5,-4)],3.79,[.4,1,.6],LEAD)
    if reverse:
        for p,*_ in k.parts[i:]:
            p[:,::2] *= -1


def slate(k):
    k.box(O, (106,134,6), 2.4, SEAM, N=4)
    note(k, False)
    note(k, True)
    for d in (-1,1):
        k.tube(64*d*R, 79*d*R, 2.8, BRASS, n=16)


def frame(k):
    # The two rails clear the turnover envelope of the slate.
    first = len(k.parts)
    k.box([-93,0,-23], (34,161,13), 5, SEAM, N=3)
    for d in (-1,1):
        k.box([-161,75*d,-9], (152,11,26), 4, ENAMEL, N=3)
        k.screw([-95,75*d,4],3.2,d*29)
        k.screw([-226,75*d,4],3.2,d*45,CAST)
        k.tube([-177,69*d,0], [-177,82*d,0], 7, CAST)
        k.tube([-177,81*d,0], [-177,86*d,0], 6.4, BRASS, n=32, grip=.065)
        k.tube([-177,85*d,0], [-177,87*d,0], 3.2, INK, n=12)
    k.box([-239,0,-8], (13,161,22), 4, SEAM, N=3)
    # Hexagonal yellow pencil, exposed cedar, ferrule and spring loops.
    p = np.array([-239.,0.,8.])
    k.tube(p-47*R,p+46*R,4.7,OCHRE,n=6)
    k.tube(p-58*R,p-46*R,1.2,TAPE,4.54,10)
    k.tube(p-61*R,p-57*R,.2,INK,1.4,9)
    k.tube(p+45*R,p+55*R,4.8,CAST,n=18)
    for i in [46,49,53]:
        k.tube(p+i*R,p+(i+1)*R,5,RIM,n=18)
    k.tube(p+54*R,p+61*R,4.3,('b56a54',.76,0.,.48),4,16)
    for d in (-1,1):
        a = p+32*d*R
        k.box(a-5*N,(11,9,7),2,CAST)
        k.tube(a-4*R,a+4*R,6.1,BRASS,n=20)
        k.tube(a-2.5*R,a+2.5*R,6.22,GUM,n=20)
    for p,*_ in k.parts[first:]:
        p -= 10*R


def wear(k):
    # Rub through on the high lip; oxidised cuts, bright nicks and old
    # colour under the finish. Keep the two reading surfaces quiet.
    rng = np.random.default_rng(591)
    for start in [19,57,79,141,148,191,258,263,301,341]:
        for j in range(7):
            a = start+rng.uniform(-4,4)
            span = rng.uniform(.7,5) if j==0 else rng.uniform(.3,1.9)
            r = rng.uniform(95.5,102.2)
            w = rng.uniform(.15,.83)
            h = 9.18+j*.016
            t = np.deg2rad(a+span*np.array([0,.31,.78,1.]))
            v = np.stack([np.sin(t), np.cos(t)],1)
            k.line(v*(r+rng.uniform(-.03,.03,(4,1))), h, [.09,w,w*.69,.09],
                   (SALT,CAST,ENAMEL,LEAD)[j%4])
    for sign in (-1,1):
        for j in range(12):
            y = -10+75*sign+rng.uniform(-1.2,1.2)
            x = rng.choice([-209,-168,-139,-119])+rng.uniform(-7,7)
            k.line([(y,x),(y+.21,x+1),(y+.37,x+rng.uniform(2,7))],
                   4.12+.01*j,[.11,rng.uniform(.36,1.08),.09],SALT if j%3 else SEAM)
    for p,_,_,uv1,c in k.parts:
        a = np.arctan2(p[:,1],p[:,0])
        r = np.linalg.norm(p[:,:2],axis=1)
        salt = np.maximum(0,np.cos(7*a+.5)+.46*np.cos(23*a+2)+.32*np.sin(53*a))
        amount = np.clip((r-93)/14,0,1)*salt*.20*(uv1[:,1]>.28)
        c[:,:3] += (srgb('a89f89')-c[:,:3])*amount[:,None]
        c[:,3] += .2*amount


def build(lib):
    board = Bench()
    pod(board)
    frame(board)
    cradle(board)
    wear(board)
    board.write_at(lib, 'SM_RunningBoard')
    pointer = Bench()
    hand(pointer)
    pointer.write_at(lib, 'SM_Telltale')
    card = Bench()
    slate(card)
    card.write_at(lib, 'SM_LegCard')


if __name__ == '__main__':
    import sys
    library = Assets(sys.argv[1])
    build(library)
    library.commit()
