"""Plant patch reefs on the indexed outer bank. Positions and depths in metres."""
from collections import defaultdict
from math import atan, asin, cos, sin, radians, degrees, hypot, sqrt, floor
from pathlib import Path
from random import Random
import struct
import sys

import numpy as np
from scipy.spatial import ConvexHull

if __name__ == '__main__':
    sys.path.append(str(Path.cwd() / 'Tools/expedition'))
from assets import load


# East and north of the anchorage. Each strand describes an undulating
# spine, width of its broken shoulders, and local successional stage.
ANCHOR = (-422., -580.)
ROUTE = ((-321., -514.), ANCHOR, (-454., -627.))
STRANDS = (
    (3.3, 'crest', [(4,-3),(6,-3.15),(7,-5),(6,-8),(9,-11),(10,-16)]),
    (1.8, 'bush', [(9,-6),(12,-4),(14,-1),(15,2)]),
    (2.1, 'old', [(4,-7),(1,-10),(.1,-14),(-3,-15)]),
    (3.8, 'bush', [(-4,3),(-7,1),(-9,2),(-12,6),(-12,12),(-16,17)]),
    (2.1, 'crest', [(-7,.5),(-8,-3),(-10,-5),(-14,-4)]),
    (2.4, 'bush', [(-4,5),(-.7,9),(3,10),(6,13),(10,13)]),
    (2.9, 'plate', [(-15,8),(-20,10),(-23,14),(-24,17)]),
    (2.5, 'old', [(-16,0),(-19,2),(-24,1),(-27,-3),(-26,-6)]),
    (2.6, 'crest', [(-12,-10),(-16,-11),(-18,-14),(-21,-14),(-24,-12)]),
    (4.2, 'bush', [(-18,-16),(-20,-19),(-24,-21),(-29,-20),(-32,-22)]),
    (2.4, 'old', [(-26,-15),(-30,-10),(-34,-10),(-38,-5)]),
    (2.8, 'plate', [(-33,-21),(-36,-20),(-40,-22),(-45,-21)]),
    (2.8, 'plate', [(-8,-19),(-6,-23),(-3,-24),(-2,-27),(-5,-30)]),
    (3.7, 'bush', [(11,-17),(6,-20),(5,-24),(7,-28),(12,-29)]),
    (2.1, 'old', [(2,-30),(1,-35),(-4,-38),(-8,-38),(-11,-36)]),
    (3.4, 'crest', [(9,-32),(7,-38),(4,-41),(4,-45),(6,-49)]),
    (1.8, 'plate', [(2,-40),(-1,-41),(-3,-45),(-6,-46)]),
    (2.7, 'old', [(10,-44),(14,-48),(13,-53),(9,-56)]),
    (2.1, 'bush', [(12,15),(15,18),(14,22),(17,26),(21,28)]),
    (3.3, 'crest', [(21,21),(23,19),(25,22),(29,25),(29,29)]),
    (2.5, 'plate', [(-6,18),(-10,22),(-12,26),(-10,30)]),
    (2.3, 'bush', [(1,18),(5,22),(10,23),(11,27),(10,31)]),
    (3.2, 'old', [(3,34),(8,36),(12,42),(17,43),(20,41)]),
    (2.1, 'crest', [(-30,9),(-34,6),(-39,7),(-45,11)]),
    (3.0, 'old', [(-41,1),(-44,-4),(-44,-9),(-48,-14)]),
)
HABITS = {'crest': (2,2,2,2,0,0,1,3,4), 'bush': (0,0,0,0,1,1,1,2,4,3),
          'old': (4,4,4,0,1,1,2,3), 'plate': (3,3,3,1,1,4,2,0)}
ANGLES = np.arange(16) * np.pi/16
AXES = np.array([np.cos(ANGLES), np.sin(ANGLES)])


def chart(path):
    nx, ny = 2753, 2913
    header = struct.pack('<4sIIffffI', b'SHO2', nx, ny, .375, -789., -1044., .004, nx*ny)
    with path.open('rb') as f:
        if f.read(32) != header or path.stat().st_size != 32 + nx*ny*2:
            raise ValueError('Expected SHO2 soundings')
        data = np.fromfile(f, '<u2').reshape(ny, nx)

    def depth(x, y):
        u, v = (x+789.)/.375, (y+1044.)/.375
        i, j = int(u), int(v)
        a, b = u-i, v-j
        top, bottom = data[j:j+2,i:i+2].astype(float) @ [1-a, a]
        return (top+(bottom-top)*b)*.004-16.
    return depth


class Bank:
    """Use the facets, not the smoothed normals or resampled chart."""
    def __init__(self, path):
        v, t = load(path)
        self.x, self.y = (np.unique(v[:,i]).astype(float) for i in (0,1))
        nx, ny = len(self.x), len(self.y)
        p = v[:,:3].reshape(nx,ny,3)
        a = np.arange(nx*ny, dtype=np.uint32).reshape(nx,ny)[:-1,:-1].ravel()
        if not (np.all(p[:,:,0] == self.x[:,None]) and np.all(p[:,:,1] == self.y) and
                np.array_equal(t[::2], np.stack([a,a+ny,a+ny+1],axis=1)) and
                np.array_equal(t[1::2], np.stack([a,a+ny+1,a+1],axis=1))):
            raise ValueError('Unexpected bank topology')
        self.z = p[:,:,2].astype(float)

    def cell(self, x, y):
        return self.x.searchsorted(x)-1, self.y.searchsorted(y)-1

    def plane(self, x, y):
        i,j = self.cell(x,y)
        dx,dy = self.x[i+1]-self.x[i], self.y[j+1]-self.y[j]
        u,v = (x-self.x[i])/dx, (y-self.y[j])/dy
        z = self.z
        a,b = (i,j+1) if u < v else (i+1,j)
        gx = (z[i+1,b]-z[i,b])/dx
        gy = (z[a,j+1]-z[a,j])/dy
        return float(z[i,j]+gx*u*dx+gy*v*dy), float(gx), float(gy)

    def fits(self, x, y, plane, r, tolerance):
        # The difference from the tangent plane is piecewise affine. On
        # each grid cell clipped to this box its extrema are at the four
        # corners or the intersections of the diagonal with the box.
        z,gx,gy = plane
        i0,j0 = self.cell(x-r,y-r)
        i1,j1 = self.cell(x+r,y+r)
        for i in range(i0,i1+1):
            for j in range(j0,j1+1):
                x0,y0 = self.x[i],self.y[j]
                dx,dy = self.x[i+1]-x0,self.y[j+1]-y0
                u,U = max(0.,(x-r-x0)/dx),min(1.,(x+r-x0)/dx)
                v,V = max(0.,(y-r-y0)/dy),min(1.,(y+r-y0)/dy)
                lo,hi = max(u,v), min(U,V)
                points = [(u,v),(u,V),(U,v),(U,V)]
                if lo <= hi:
                    points.extend([(lo,lo),(hi,hi)])
                a = self.z[i,j]
                b,c = self.z[i+1,j]-a,self.z[i,j+1]-a
                fold = self.z[i+1,j+1]-a-b-c
                base = a-z-gx*(x0-x)-gy*(y0-y)
                for s,t in points:
                    if abs(base+(b-gx*dx)*s+(c-gy*dy)*t+fold*min(s,t)) > tolerance:
                        return False
        return True


def frame(gx, gy, yaw):
    # Row vectors: UE forward, right, up. Project forward on the actual
    # face, then roll until local Z is its normal.
    c,s = cos(radians(yaw)),sin(radians(yaw))
    pitch = atan(gx*c+gy*s)
    roll = asin((gx*s-gy*c)/sqrt(1.+gx*gx+gy*gy))
    cp,sp,cr,sr = cos(pitch),sin(pitch),cos(roll),sin(roll)
    basis = np.array([[cp*c,cp*s,sp], [sr*sp*c-cr*s,sr*sp*s+cr*c,-sr*cp],
                      [-cr*sp*c-sr*s,-cr*sp*s+sr*c,cr*cp]])
    return degrees(pitch),degrees(roll),basis


def channel(x, y):
    def distance(a,b):
        dx,dy = b[0]-a[0], b[1]-a[1]
        t = min(1.,max(0.,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
        return hypot(x-a[0]-t*dx,y-a[1]-t*dy)
    return min(distance(a,b) for a,b in zip(ROUTE,ROUTE[1:]))


def hull(path):
    v,_ = load(path)
    p = v[:,:3].astype(float)
    return p[ConvexHull(p).vertices]


class Garden:
    def __init__(self, slip, bank, nursery):
        self.depth, self.bank = chart(slip), Bank(bank)
        self.shells = [hull(nursery / f'SM_Garden{k}.bin') for k in range(6)]
        self.cells = defaultdict(list)
        self.rows = []

    def plant(self, k, east, north, yaw, scale, gap):
        x,y,yaw,scale = map(float, np.float32((east+ANCHOR[0],north+ANCHOR[1],yaw,scale)))
        if not 5. <= hypot(east,north) <= 64. or channel(x,y) < 3.2:
            return False
        plane = self.bank.plane(x,y)
        z,gx,gy = plane
        if not -18.9 <= z <= -2.72 or hypot(gx,gy) > (.46 if k in (3,5) else .71):
            return False
        i,j = floor(x/1.6),floor(y/1.6)
        nearby = [item for u in range(i-1,i+2) for v in range(j-1,j+2)
                  for item in self.cells.get((u,v),()) if hypot(x-item[0],y-item[1]) < 1.57]
        if any(hypot(x-a,y-b)<.32 for a,b,*_ in nearby):
            return False
        pitch,roll,basis = frame(gx,gy,yaw)
        shell = (self.shells[k] @ basis)*scale
        low,high = shell.min(0),shell.max(0)
        radius = max(*high[:2],*(-low[:2]))+.0005
        if z+high[2] > -1.68 or channel(x,y) < 3.03 + np.hypot(*shell[:,:2].T).max():
            return False
        # A separating direction of the projected convex envelopes proves
        # the entire colonies clear, including all overhangs and spine tips.
        projection = shell[:,:2] @ AXES
        centre = np.array([x,y]) @ AXES
        lo,hi = centre+projection.min(0),centre+projection.max(0)
        sheltered = False
        for a,b,other_lo,other_hi,other in nearby:
            if max(np.max(lo-other_hi),np.max(other_lo-hi)) < gap:
                return False
            if k == 5:
                d = hypot(x-a,y-b)
                if other == 5:
                    return False
                sheltered |= d < .81 and other in (2,3,4)
        if k == 5 and not sheltered:
            return False
        # Bound terrain folds under the whole silhouette, more strictly
        # under the attachment. Only the designed basal skirt may enter.
        seat = (.20,.20,.38,.14,.20,.27)[k]*scale
        if not self.bank.fits(x,y,plane,radius,(.00003 if k==5 else .017)*scale):
            return False
        if k != 5 and not self.bank.fits(x,y,plane,seat,.003*scale):
            return False
        if abs(self.depth(x,y)+z) > .095:
            raise ValueError('Sounding disagrees with bank')
        self.cells[i,j].append((x,y,lo,hi,k))
        self.rows.append((k,x,y,z,pitch,yaw,roll,scale))
        return True


def scatter(garden):
    rng = Random(23157)
    erosion = Random(4073)
    # A saddle of old heads above the sand, flanked by younger forks.
    # Echo this profile at the second shoulder and the edge of the drop.
    for k,x,y,yaw,size in ((2,5.77,-3.04,127,1.14),(3,4.52,-3.96,168,1.08),
                           (5,4.66,-3.27,51,.93),(0,4.44,-2.62,-14,1.1),
                           (1,5.24,-3.98,-135,.92),(4,5.83,-2.22,72,.84),
                           (0,6.54,-3.97,88,1.12),(3,6.53,-2.48,24,1.02),
                           (1,6.69,-3.09,15,.88),
                           (2,-19.2,-17.89,41,1.11),(0,-18.22,-19.13,147,1.14),
                           (0,-19.96,-18.96,-72,1.10),(0,-18.36,-17.19,88,1.01),
                           (2,-3.05,-37.97,-161,1.03),(0,-2.22,-38.,33,1.14),
                           (0,-3.98,-36.98,69,1.09),(0,-1.94,-37.34,-92,1.03)):
        if not garden.plant(k,x,y,yaw,size,.025):
            raise ValueError('Unseated cleaning station')
    # Discontinuous growth along curved strands. Keep distinct cohorts
    # within each knot, with sparse satellites outside its main footprint.
    knots = []
    for width,habit,path in STRANDS:
        for (x,y),(xx,yy) in zip(path,path[1:]):
            length = hypot(xx-x,yy-y)
            c,s = (xx-x)/length,(yy-y)/length
            count = max(1,round(length*rng.uniform(.36,.88)))
            for i in range(count):
                t = (i+rng.random())/count
                offset = rng.uniform(-.62,.62)*width
                a,b = x+t*(xx-x)-s*offset,y+t*(yy-y)+c*offset
                w = width*rng.uniform(.31,.77)
                # Break up the outer runs with hollows and broad spurs;
                # the central cleaning saddle remains densely colonised.
                if hypot(a,b) > 15.:
                    w *= erosion.choice((.28,.51,.78,.88,1.,1.16,1.29,1.44))
                palette = HABITS[habit]
                knots.append((a,b,c,s,w,palette,rng.choice(palette),rng.uniform(.82,1.09)))
    for _ in range(83):
        rng.shuffle(knots)
        for a,b,c,s,w,palette,dominant,size in knots:
            u,v = rng.gauss(0,w*.84),rng.gauss(0,w*.45)
            if abs(u)>2.24*w or abs(v)>1.43*w:
                continue
            x,y = a+c*u-s*v,b+s*u+c*v
            k = dominant if rng.random()<.42 else rng.choice(palette)
            scale = min(1.15,max(.80,size+rng.uniform(-.15,.16)))
            yaw = rng.uniform(-180.,180.)
            gap = rng.uniform(.020,.104)
            # Keep the lead head legible from the sand. The upper pocket
            # gives way to short mauve fans, the lower one to ivory tips.
            if hypot(x-5.77,y+3.04) < 4.2:
                if 3.8 < x < 5.1 and -3.72 < y < -2.95:
                    continue
                if k in (2,4):
                    k = 1 if y > -2.1 else 0
            if garden.plant(k,x,y,yaw,scale,gap) and len(garden.rows)>=1940:
                break
        if len(garden.rows)>=1940:
            break
    # A few longspines only, tucked beside a skirt, never in the lane.
    shelters = [row for row in garden.rows if row[0] in (2,3,4)]
    rng.shuffle(shelters)
    grazers = [(row[1],row[2]) for row in garden.rows if row[0]==5]
    for _,x,y,*_ in shelters:
        if len(grazers)>=14:
            break
        angle = rng.uniform(-3.14,3.14)
        a,b = x+.65*cos(angle),y+.65*sin(angle)
        if any(hypot(a-u,b-v)<4.1 for u,v in grazers):
            continue
        if garden.plant(5,a-ANCHOR[0],b-ANCHOR[1],rng.uniform(-180,180),rng.uniform(.85,1.),.031):
            grazers.append((a,b))


def bake(slip, bank, nursery, output):
    garden = Garden(slip,bank,nursery)
    scatter(garden)
    n = len(garden.rows)
    if not 1800 <= n <= 4200:
        raise ValueError(f'Unexpected population: {n}')
    with output.open('xb') as f:
        f.write(struct.pack('<4sI', b'RF01', n))
        for row in garden.rows:
            f.write(struct.pack('<I7f', *row))
    print('RF01',n,'instances')


if __name__ == '__main__':
    bake(*map(Path,sys.argv[1:]))
