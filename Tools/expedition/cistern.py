"""Tide court: fractured vault, landing, air elbows and the liner bench. Metres."""
from math import cos, sin, pi
import sys
import numpy as np
from assets import Assets, mesh


# Linear reflectances. A family's code is carried by every corner of a face.
ROCK = (.067, .071, .064, .1)
STONE = (.154, .138, .111, .3)
CUT = (.196, .178, .142, .3)
CLAY = (.294, .105, .052, .5)
SLIP = (.45, .343, .214, .7)
SAND = (.29, .226, .152, .9)
BRASS = (.138, .082, .041, .3)
OXIDE = (.043, .076, .067, .3)


def tint(mat, value):
    return (*[c * value for c in mat[:3]], mat[3])


def fan(n, hub, offset=0):
    a = np.arange(n) + offset
    return np.column_stack((a, np.roll(a, -1), np.full(n, hub)))


def wrap(m, n):
    i = np.arange((m-1)*n)
    j = i + 1 - n*((i+1) % n == 0)
    return np.stack((i, j, j+n, i, j+n, i+n), 1).reshape(-1, 3)


class Yard:
    def __init__(self, seed):
        self.r = np.random.default_rng(seed)
        self.parts = []
        self.count = 0

    def add(self, pts, tris, mat, shade=1., soft=.75):
        p = np.asarray(pts, float).reshape(-1, 3)
        t = np.asarray(tris, int).reshape(-1, 3)
        s = np.broadcast_to(np.asarray(shade).reshape(-1), (len(p),))
        col = np.tile(mat, (len(p), 1))
        col[:, :3] *= s[:, None]
        self.parts.append((p, t+self.count, col, np.full(len(p), soft)))
        self.count += len(p)

    def skin(self, rings, mat, shade, *, soft=.75, loop=False, hubs=None):
        """CCW rings travel from the sole up outside, then down into a hollow."""
        p = np.asarray(rings)
        m, n = p.shape[:2]
        s = np.broadcast_to(shade, (m,n)).copy()
        if loop:
            self.add(p, wrap(m+1, n) % (m*n), mat, s, soft)
        else:
            centres = p[[0,-1]].mean(1) if hubs is None else hubs
            pts = np.vstack((p.reshape(-1,3), centres))
            tri = np.vstack((wrap(m,n), fan(n,m*n)[:,::-1], fan(n,m*n+1,(m-1)*n)))
            self.add(pts, tri, mat, np.r_[s.ravel(), s[[0,-1]].mean(1)], soft)

    def emit(self, lib, name, material='M_Spillway'):
        p, t, c, softness = map(np.concatenate, zip(*self.parts))
        self.parts.clear()
        p = p.astype(np.float32)
        x,y,z = p.T
        # Mineral curtains follow the drip joints. Keep the low-water fringe broken.
        joint = np.sin(4.7*y + .21*z + 1.8*x) + .4*np.sin(y*17+x*3+z*.63)
        wave = np.sin(x*3+y*4.8-z*.87) + .43*np.sin(z*12+x*9-y*8)
        ash = (c[:,3] < .4) & (x < 89.9)
        margin = np.exp(-((z-.187+.035*wave)/.063)**2)*ash
        wash = np.maximum(0, joint-.69)**2*(c[:,3] < .4)
        c[:,:3] *= (1-.4*margin-.29*wash+.045*wave)[:,None]
        c[:,0] += .016*wash
        c[:,1] += .009*margin
        # Ochre weeps and a thin ferric crust on the fractures, with broad
        # cooler ash bands underneath. Ceramic pieces keep their own slip.
        rock = c[:,3]<.2
        iron = (.5+.5*np.cos(5.3*x-3.1*y+.86*z+wave*.72))**7
        iron *= (.5+.5*np.sin(x*.78+y*3+z*.87))*rock
        c[:,:3] += iron[:,None]*[.058,.013,-.009]
        low = np.exp(-((y-.94+.018*np.sin(23*z))/.145)**2)*np.exp(-((x-79.44)/.28)**2)
        c[:,:3] += (low*np.clip(1.16-z,0,1.1))[:,None]*[.036,-.018,-.024]
        # Stains on worked stone follow the two runoff paths; shelter the
        # back foot of the bench and the elbow pocket rather than a blanket AO.
        pocket = np.clip((x-90.57)*1.51,0,1)*np.clip((91.71-x)*6,0,1)
        pocket *= ((z<2.15)&(y>-3.51)&(y<2.52))
        c[:,:3] *= (1-.43*pocket)[:,None]
        c[:,:3] = np.clip(c[:,:3], .005, .72)
        # Split by signed major projection; UVs are in metres relative to each
        # chart. Smooth corners only if the local fan and face agree.
        a,b,d = p[t].transpose(1,0,2)
        f = mesh.unit(np.cross(b-a,d-a))
        # Corner-angle weighting keeps a fan on a flat face from pulling a
        # neighboring rounded lip into a starburst.
        avg = np.zeros_like(p)
        for k in range(3):
            v = p[t[:,k]]
            d1 = mesh.unit(p[t[:,(k+1)%3]]-v)
            d2 = mesh.unit(p[t[:,(k+2)%3]]-v)
            weight = np.arccos(np.clip(np.sum(d1*d2,axis=1),-1,1))
            np.add.at(avg,t[:,k],f*weight[:,None])
        avg = mesh.unit(avg)
        axis = np.argmax(abs(f),axis=1)
        sign = f[np.arange(len(f)),axis] < 0
        key = 6*t + (axis+3*sign)[:,None]
        keys, inv = np.unique(key.ravel(), return_inverse=True)
        idx, orient = divmod(keys, 6)
        local = p[idx]-np.floor(p.min(0))
        uv = np.take_along_axis(local, (orient[:,None]+[1,2])%3,axis=1)
        uv[:,0] *= np.where(orient>=3,-1,1)
        u = inv.reshape(-1,3)
        face = mesh.unit(mesh.accum(len(keys),u,f))
        amount = softness[idx]*np.clip((np.sum(avg[idx]*face,1)-.63)*4,0,1)
        normals = mesh.unit(face+(avg[idx]-face)*amount[:,None])
        # Split an exceptional folded corner rather than flipping a triangle.
        bad = np.sum(normals[u]*f[:,None],2)<.24
        keep = np.ones(len(idx),bool)
        if bad.any():
            extra = u[bad]
            u[bad] = len(idx)+np.arange(len(extra))
            keep = np.bincount(u.ravel(),minlength=len(idx)+len(extra))>0
            idx = np.r_[idx,idx[extra]]
            normals = np.vstack((normals,f[np.nonzero(bad)[0]]))
            uv = np.vstack((uv,uv[extra]))
            u = (np.cumsum(keep)-1)[u]
        lib.add(name,material,p[idx[keep]],u,n=normals[keep],uv=uv[keep],
                c=c[idx[keep]],nanite=False,collision=False)


def rim(a, b, radius, sides=2, nx=1, ny=1):
    """Four arcs with independently sampled long faces; half spans a and b."""
    points = []
    for i,(dx,dy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for k in range(sides+1):
            t = (i+k/sides)*pi/2
            points.append((dx*(a-radius)+radius*cos(t),dy*(b-radius)+radius*sin(t)))
        if i%2:
            points.extend([(dx*a,dy*(b-radius)*(1-2*j/ny)) for j in range(1,ny)])
        else:
            points.extend([(dx*(a-radius)*(1-2*j/nx),dy*b) for j in range(1,nx)])
    return np.array(points)


def stone(g, x,X,y,Y,z,Z, mat=STONE, r=.048, *, detail=1, level=False, tilt=0., wear=.85):
    """An ashlar's joints stay square at bed depth. Exposed arris loses flakes."""
    a,b,h = (X-x)/2,(Y-y)/2,Z-z
    r = min(a*.46,b*.46,h*.36,r)
    assert r>0
    k = (1,1,1) if not detail else (2,max(1,round(a*detail*1.7)),max(1,round(b*detail*1.7)))
    outline = rim(a,b,1.75*r,*k)
    n = len(outline)
    flag = level and abs(Z-.32)<.007
    # No two beds have quite the same laid angle. Keep the top sill level.
    skew = .002*sin(3.2*x-5.8*y) if flag else 0.
    rough = g.r.uniform(.04,.31,n)*wear
    chips = g.r.uniform(0,1,n)**8*wear
    # Unequal cutoff at individual corners; follow straight edges on the bed.
    shade, rings = [], []
    levels = [(0,.46,.54),(.43,.05,.74),(-1.07,0,.91),(-.32,.19,1.09),(0,.86,1.)]
    if detail==0:
        levels.pop(3)
    elif h>.44 and not level:
        # Washout is strongest at the base of repaired wall stones.
        levels[2:2] = [(-.71*h/r,0,.76),(-.38*h/r,.013,.89)]
    for i,(rise, inset, value) in enumerate(levels):
        top = i==len(levels)-1
        p = rim(a-r*inset,b-r*inset,(1.75-inset)*r,*k)
        normal = p-np.clip(p,[-a+1.75*r,-b+1.75*r],[a-1.75*r,b-1.75*r])
        normal /= np.linalg.norm(normal,axis=1)[:,None]
        loss = .13*rough if i<2 else rough + chips*(.55 if top else .24)
        if len(levels)>5 and i in (2,3):
            loss += (.036+.52*rough+.21*chips)*(.9+.74*np.sin(4*outline[:,1]+i+z))
        if flag and top:
            loss *= .46
        p -= normal*(loss*r)[:,None]
        height = np.full(n, (z if i<2 else Z)+rise*r)
        if flag and top:
            # Thin chips fail across the arris rather than rounding every
            # corner off by the same amount.
            height -= np.maximum(chips-.22,0)*r*.33
        if i>=2 and not (level and top):
            height -= r*(.1*rough+chips*(.23 if top else .47))
        p[:,0] += (x+X)/2+tilt*(height-z)+skew*p[:,1]/b
        p[:,1] += (y+Y)/2
        if x<72 and i>=2:
            p[:,0] += .10*(X-p[:,0])/(X-x)
        rings.append(np.c_[p,height])
        shade.append(value*(1-.23*chips+g.r.uniform(-.082,.082,n)))
    if flag:
        # Worn sole pad gives way to a dark crumbling edge. Keep chipped
        # joints shallow, and leave the middle free of raised inclusions.
        centre = [(x+X)/2,(y+Y)/2]
        outer = rings[-1][:,:2]
        for fraction in (.87,.54):
            xy = centre+(outer-centre)*fraction
            px,py = xy.T
            path = np.minimum(abs(px-88.68)+np.maximum(py-5.6,0),
                              abs(py-5.54)+np.maximum(88.8-px,0))
            polish = np.exp(-(path/.78)**2)
            height = Z-.0027*polish+.0013*np.sin(12*px-10*py)
            rings.append(np.c_[xy,height])
            shade.append(.93+.19*polish+.09*np.sin(px*6+py*3)+.09*np.cos(px*11-py*13))
        shade[-3] *= .79
    scale = g.r.uniform(.86,1.08)
    g.skin(rings,tint(mat,scale),shade,soft=.24 if flag else .37)


def courses(g, bounds, levels, width, axis=1, mat=STONE, r=.054, detail=1):
    for i,(z,Z) in enumerate(zip(levels,levels[1:])):
        a,b = bounds[2*axis:2*axis+2]
        n = max(1,round((b-a)/width))
        seams = np.linspace(a,b,n+1)
        seams[1:-1] += g.r.uniform(-.21,.21,n-1)*(b-a)/n
        for j,(s,e) in enumerate(zip(seams,seams[1:])):
            v = list(bounds)
            v[axis*2:axis*2+2] = s+.002,e-.002
            setback = g.r.uniform(.001,.047)
            v[2-2*axis] += setback
            stone(g,*v,z-.004,Z,mat,r*g.r.uniform(.39,1.27),detail=detail)


def geology(g, base, U, V, nu, nv, depth, form):
    """A closed, fractured basalt bed. U cross V points into the void."""
    U,V = np.array(U),np.array(V)
    normal = np.cross(U,V); normal /= np.linalg.norm(normal)
    a,b = np.meshgrid(np.linspace(0,1,nu), np.linspace(0,1,nv),indexing='ij')
    a[1:-1] += g.r.uniform(-.23,.23,a[1:-1].shape)/nu
    b[:,1:-1] += g.r.uniform(-.23,.23,b[:,1:-1].shape)/nv
    flat = np.array(base)+U*a[...,None]+V*b[...,None]
    x,y,z = flat.transpose(2,0,1)
    H = x+.33*y+.23*z+.072*np.sin(.9*y+1.2*z+.48*x)
    L = -.17*x-.71*y+z+.055*np.sin(2*H)
    # Intersect two joint systems: long prismatic cooling fractures in the
    # parent flow, and differential erosion along thin inclined beds.
    s,t = .79*H,.32*L
    d0 = np.full_like(s,100.)
    d1 = np.full_like(s,100.)
    plate = np.zeros_like(s)
    for i in (-1,0,1):
        for j in (-1,0,1):
            X,Y = np.floor(s)+i,np.floor(t)+j
            phase = np.sin(15.33*X+46.87*Y)
            u = s-X-.5+.34*phase
            v = t-Y-.5+.35*np.sin(14.1*X-3.77*Y)
            dist = u*u+v*v
            plate = np.where(dist<d0,.27*phase+.21*u-.14*v,plate)
            d1 = np.minimum(d1,np.maximum(d0,dist))
            d0 = np.minimum(d0,dist)
    seam = np.clip((np.sqrt(d1)-np.sqrt(d0))*4.2,0,1)
    grain = g.r.uniform(-1,1,a.shape)
    fault = np.sin(2.34*L+.48*np.sin(H*.71))
    lip = np.tanh(5*fault)
    h = plate+.124*seam-.071*np.exp(-12*abs(fault))+.143*lip+.025*grain
    h += .31*np.tanh(4*np.sin(H*.73+.44*L))+.31*np.sin(.97*L-.63*H)
    h -= .42*np.exp(-((z-.47-.19*np.cos(H*1.1))/.53)**2)
    if form=='roof':
        h = .58+.64*h+.67*np.sin(.27*x-.39*y)+.52*(abs(y)/9)**2
        h = .073+(h-.073)*np.clip((x-72)/1.14,0,1)
    elif form=='end':
        h = .37+.31*h
    else:
        h = .44+h*.71+.31*np.sin(.51*x+.37*z)+.61*np.exp(-((z-6)/1.8)**2)
        h *= np.clip((x-72)/1.45,0,1)
        if form=='east':h *= 1-.86*np.clip((x-87)/2,0,1)
    p = flat+normal*h[...,None]
    shade = (.51+.39*np.sqrt(seam)+.086*grain+.23*h+.079*lip)
    # The unworked back shares the rim but not the displaced face.
    grid = np.arange(nu*nv).reshape(nu,nv)
    edge = np.r_[grid[:-1,0],grid[-1,:-1],grid[:0:-1,-1],grid[0,:0:-1]]
    count = nu*nv
    back = flat.reshape(-1,3)[edge]-normal*depth
    side = np.r_[count+np.arange(len(edge)),edge]
    t = np.vstack((mesh.grid(nu,nv),side[wrap(2,len(edge))],fan(len(edge),count+len(edge),count)[:,::-1]))
    g.add(np.vstack((p.reshape(-1,3),back,back.mean(0))),t,ROCK,
          np.r_[shade.ravel(),np.full(len(edge)+1,.52)],soft=.72)


def spall(g, centre, spans, slope, mat=ROCK, n=8):
    """Joint-bound, tabular outcrop or a fragment of one."""
    a,b,c = spans
    angles = (np.arange(n)+g.r.uniform(-.32,.32,n))*2*pi/n
    p = np.stack((np.cos(angles),np.sin(angles)),1)
    p *= g.r.uniform(.73,1.18,(n,1))
    rings, shade = [], []
    for z,scale,value in ((-.95,.59,.65),(-.6,.96,.78),(.64,1,.94),(.93,.68,1.14)):
        x,y = (p*[a,b]*scale*g.r.uniform(.9,1.13,(n,1))).T
        dz = c*(z+g.r.uniform(-.115,.115,n))
        rings.append(np.c_[x+dz*slope[0],y+dz*slope[1],dz+x*slope[2]]+centre)
        shade.append(g.r.uniform(.67,1.21,n)*value)
    g.skin(rings,mat,shade,soft=.23)


def vault(g):
    geology(g,(71.9,9.85,7.8),(31.06,0.,0.),(0.,-19.7,0.),148,91,1.55,'roof')
    geology(g,(72.,9.,-3.41),(30.9,0.,0.),(0.,0.,11.79),142,65,1.35,'east')
    geology(g,(72.,-9.,-3.41),(0.,0.,11.79),(30.9,0.,0.),65,132,1.35,'west')
    # Tectonic shelves span several courses, with teeth off a receding fissure.
    u = g.r.uniform
    for side in (-1,1):
        for j in range(35):
            x = u(74.15,89.2)
            z = u(-2.51,6.69)
            spall(g,(x,side*u(8.27,8.93),z),(u(.53,1.16),u(.53,1.02),u(.49,1.45)),
                  (-.25,-.08*side,.17),tint(ROCK,u(.72,1.28)))
    for j in range(58):
        x = u(74.4,89.3); y = u(-8,8)
        spall(g,(x,y,7.36),(u(.62,1.72),u(.65,1.55),u(.84,1.72)),(.22,.25,-.21))
    # Bed and two silt shoulders. The centre is scoured to datum.
    stone(g,71.9,79.48,-9.6,9.6,-3.69,-3.2,tint(ROCK,1.31),.064,level=True)
    for side in (-1,1):
        for j in range(52):
            x = u(72.5,79);y = u(1.6,8.6) if side==1 else u(-8.6,-4.93)
            h = u(.033,.32)
            spall(g,(x,y,-3.22),(h*2.7,h*1.9,h),(.12,.06,.02),SAND if j%3 else ROCK)


def treads(g):
    # The upper two arrises and the meniscus have separate beds. Each stone
    # spans the whole passage so a foot never meets a longitudinal joint.
    for i in range(22):
        x = 79+.36*i
        z = -3.2+.16*(i+1)
        n = 55
        y = np.linspace(-3.6,-.6,n)
        wear = np.exp(-((y+2.1-.12*sin(i*.68))/.68)**2)
        soft = g.r.uniform(0,1,n)
        nick = (.36+.21*sin(1.74*i))*(-1 if i%2 else 1)
        flake = np.exp(-((y+2.10-nick*2.36)/.106)**2)
        chip = (soft**10)*(.011+.024*(1-wear))+.034*flake
        curve = .004*soft+.004*wear
        # Profile travels up the riser and over a worn bullnose. The last
        # half of the going is deliberately plain, rubbed to one level.
        rows = [(.007,-.204,.44),(.006,-.145,.56),(.004,-.074,.89),
                (.0,-.042,1.01),(.004,-.021,1.17),(.014,-.008,1.23),
                (.032,-.002,1.14),(.067,0,1.02),(.172,0,.98),(.312,0,.86),
                (.357,-.003,.64),(.366,-.018,.55),(.366,-.204,.44)]
        rings, shade = [], []
        for j,(dx,dz,val) in enumerate(rows):
            X = np.full(n,x+dx);Z = np.full(n,z+dz)
            if 2<=j<=6:
                X += curve+chip*(.4,.78,1,1,.75)[j-2]
                Z -= chip*(.14,.42,.55,.49,.25)[j-2]
            if 5<=j<=9:
                Z -= wear*.0017+soft*.0008
            if j in (7,8):
                X += flake*(.055 if j==7 else .013)
                Z -= flake*(.011 if j==7 else .001)
            lee = (abs(y+2.1)/1.5)**4
            exposure = .83+.22*wear+.14*soft-chip*9
            rings.append(np.c_[X,y,Z])
            shade.append(val*exposure*(1-lee*(.41+.09*sin(i+j*.3))))
        # Profile wound clockwise as seen from -Y: profile x axis crossed
        # with +Y points up on the walking surface.
        p = np.stack(rings,1)
        g.skin(p,tint(CUT,g.r.uniform(.71,1)),np.stack(shade,1),soft=.49)
    # Concealed fill follows the rise, stopping under the top landing.
    for i in range(1,22):
        x = 79+.36*i
        stone(g,x-.004,x+.365,-3.61,-.59,-3.37,-3.2+.16*i-.013,ROCK,.014,detail=0)


def pavement(g, x,X,y,Y, rows):
    # Irregular bond, slight skew to individual joints and a worn centre.
    breaks = np.linspace(y,Y,rows+1)
    breaks[1:-1] += g.r.uniform(-.17,.17,rows-1)
    for j,(s,e) in enumerate(zip(breaks,breaks[1:])):
        count = round((X-x)/g.r.uniform(1.37,2.1))
        ends = np.linspace(x,X,count+1)
        ends[1:-1] += g.r.uniform(-.364,.364,count-1)
        for col,(a,b) in enumerate(zip(ends,ends[1:])):
            if (j*5+col*7)%11 in (3,8):
                cracked_flag(g,a+.004,b-.004,s+.004,e-.004)
                continue
            stone(g,a+.002,b-.002,s+.002,e-.002,.082,.32-g.r.uniform(0,.002),
                  tint(STONE,g.r.uniform(.86,1.15)),g.r.uniform(.007,.024),level=True,detail=2)


def quays(g):
    treads(g)
    for y,Y in [(-9.43,-3.6),(-.6,9.43)]:
        # Submerged retaining face sits in front of the earth core.
        stone(g,79.18,86.91,y+.19,Y-.19,-3.42,.254,tint(ROCK,.71),.038,detail=0)
        courses(g,[79,79.53,y,Y],[-3.34,-2.36,-1.69,-.98,-.31,.24],2.22,mat=tint(STONE,.76))
        courses(g,[78.86,79.77,y,Y],[-.17,.468],1.68,r=.078,detail=2)
        pavement(g,79.76,86.92,y,Y,round((Y-y)/1.44))
        edge = Y-.51 if y<-1 else y
        courses(g,[79,86.91,edge,edge+.51],
                [-3.365,-2.53,-1.62,-.91,-.26,.205],1.88,axis=0,mat=STONE)
    stone(g,86.88,102.61,-9.6,9.6,-3.48,.262,tint(ROCK,.78),.046,detail=0)
    pavement(g,86.92,90.88,-9.42,9.42,14)
    pavement(g,90.88,102.4,3.54,7.56,4)
    # Copings only run to the end of the water; no lip across the landing.
    for j,y in enumerate((-3.98,-.6)):
        for i in range(1,6):
            x = 79.78+1.13*i
            start = 81.245 if i==1 else x+.006
            stone(g,start,x+1.127,y,y+.38,.207,.445+.014*sin(i+j),CUT,.039,detail=3)
            if i in ((1,4) if j==0 else (0,3)):
                stone(g,x+.24,x+.83,y+.025,y+.354,.401,.68,STONE,.057,detail=2)
    # One side was trimmed out of the parent rock. The other has a patchwork
    # of broad jam stones, a missing course and an overhanging impost.
    for j,(y,Y) in enumerate([(-5.32,-3.69),(-.49,.89),(5.85,7.67)]):
        courses(g,[79.42,81.29,y-.085,Y+.061],[.25,.78,1.05],2.3,r=.075)
        if j==0:
            stone(g,80.14,81.55,y,Y,1.02,5.59,tint(ROCK,.76),.078,tilt=-.063)
        elif j==1:
            courses(g,[79.83,81.55,y,Y],[1.04,1.62,2.63,3.82,4.35,5.51],2.4,
                    mat=tint(STONE,.73),r=.062,detail=2)
        else:
            courses(g,[79.83,81.55,y,Y],[1.04,2.22,3.89,5.51],2.4,
                    mat=tint(STONE,.75),r=.085,detail=2)
        stone(g,79.52,81.95,y-.18,Y+.24,5.42,6.31,tint(ROCK,1.22),.107,detail=2)
        for k in range(7):
            spall(g,(80.56+g.r.uniform(-.38,.67),(y+Y)/2,6.73),
                  (g.r.uniform(.73,1.41),g.r.uniform(.7,1.12),1.58),(.27,.18,.17))
    buttress(g)
    # Infilled side bank with narrow sediment pockets and old supply beds.
    for i,y in enumerate([1.37,3.15,4.76]):
        stone(g,79.64,81.35+i*.33,y,y+.39,.26,.68+.085*i,STONE,.06,detail=2)
        stone(g,79.75,81.18+i*.33,y+.048,y+.33,.63+.085*i,.72+.085*i,tint(CLAY,.66),.016)
    for y in (-7.16,7.71):
        for j in range(48):
            x = g.r.uniform(81.64,90.12)
            h = g.r.uniform(.041,.48)
            spall(g,(x,y+g.r.uniform(-.93,.89),.30),(h*1.6,h*1.14,h),(.3,.07,-.09),
                  tint(ROCK,g.r.uniform(.81,1.53)) if j%5 else SAND)


def buttress(g):
    # Cooling joints on one shoulder survive down to the height at which
    # the quay masons took a horizontal cut. Bedding leans into the pool.
    for i in range(6):
        x = 80.04+.38*cos(i*1.8)
        y = -4.19-.383*i
        for k,(z,Z) in enumerate(((.86,1.68),(1.63,3.27),(3.22,4.12),(4.07,6.52))):
            shift = .13*sin(i*1.51+z)
            spall(g,(x+shift-.089*z,y-.045*z,(z+Z)/2),
                  (.64+.24*sin(k+.37*i),.364,.764*(Z-z)),(-.22,-.044,-.086),
                  tint(ROCK,g.r.uniform(.76,1.29)),n=9)
    # A scarf of smaller stones keys into the surviving right abutment.
    stone(g,79.325,81.29,.21,1.56,.252,.693,tint(STONE,.72),.068,detail=2)
    stone(g,79.391,81.13,.14,1.438,.666,.982,tint(STONE,.88),.046,detail=2)
    # Headers bind the smaller facing back into the older core. A low weep
    # socket and the seat below it collect the rusty fringe of the seep.
    for k,(h,H,front,side,tail) in enumerate(((.969,1.42,.09,1.326,81.03),
              (1.411,1.74,.34,1.291,80.62),(1.732,2.218,.16,1.21,81.04),
              (2.21,2.49,.42,1.08,80.64))):
        x = 79.504+k*.077
        courses(g,[x,tail,front,side],[h,H],.71 if k!=1 else .49,
                mat=tint(STONE,.81+.05*k),r=.027,detail=2)
    spindle(g,(79.556,.939,1.184),[(.138,0,.49),(.137,.079,.76),(.124,.105,.69),
            (.101,.12,.87),(.096,.117,.63),(.079,.093,.37),(.077,.006,.29)],
            tint(CLAY,.64),axis=(-1,0,0),n=38,loop=True)
    spindle(g,(79.542,.939,1.184),[(.085,0,.3),(.086,.042,.16)],ROCK,axis=(-1,0,0))
    for i in range(16):
        x = g.r.uniform(79.54,81.34)
        y = g.r.uniform(1.09,1.67)
        h = g.r.uniform(.064,.236)
        spall(g,(x,y,.325),(h*1.54,h,h),(-.17,.08,.23),tint(ROCK,1.25))
    # Sediment in the lee of each riser: never on the walking line.
    for side in (-1,1):
        for i in range(20):
            if g.r.random()<.36:
                continue
            for k in range(4):
                x = 79+.36*i+g.r.uniform(.178,.341)
                y = -2.1+side*g.r.uniform(1.34,1.493)
                h = g.r.uniform(.006,.023)
                spall(g,(x,y,-3.2+.16*(i+1)-.002),(h*2.7,h*1.81,h),(.12,.06,-.07),
                      tint(SAND,g.r.uniform(.59,1.11)),n=6)


def cracked_flag(g,x,X,y,Y):
    """Two bedded pieces part at a common dog-tooth break."""
    a,b = X-x,Y-y
    cut = np.array([[.39,0],[.414,.17],[.481,.29],[.507,.431],[.481,.497],
                    [.556,.608],[.604,.77],[.656,.882],[.679,1.]])
    cut[:,0] += .022*np.sin(x*.77+y*2.7+cut[:,1]*7.9)
    cut[:,0] += .072*sin(x-y*.52)
    reflect = sin(4*x-2*y)<0
    for side in (-1,1):
        if side==-1:
            edge = np.vstack((cut,[.03,1],[0,.94],[0,.014],[.037,0]))
        else:
            edge = np.vstack((cut[::-1],[.96,0],[1,.018],[1,.953],[.976,1]))
        extent = np.array([a,b])
        mid = np.array([.5+side*.26,.5])
        levels,shades = [],[]
        for inset,z,value in ((.005,.148,.37),(.002,.284,.45),(.004,.307,.81),
                              (.017,.316,.89),(.082,.318,1.04),(.37,.32,1)):
            xy = mid+(edge-mid)*(1-inset)
            xy[:len(cut),0] += side*.004
            h = z+g.r.uniform(-.002,.0004,len(xy))
            if reflect:
                xy[:,1] = 1-xy[:,1]
                xy = xy[::-1]
            levels.append(np.c_[xy*extent+[x,y],h])
            shades.append(value*g.r.uniform(.78,1.09,len(xy)))
        centre = mid*extent+[x,y]
        hubs = [(*centre,.148),(*centre,.32)]
        g.skin(levels,tint(STONE,g.r.uniform(.79,1.13)),shades,soft=.24,hubs=hubs)


def returns(g):
    # Service wall: recesses are cut through the face but not the backing.
    a,b = 90.80,93.20
    courses(g,[a,b,-9.6,4],[.16,.65,1.061],2.08)
    for y,Y in ((-9.6,-2.25),(-.95,.32),(1.62,4)):
        courses(g,[a,b,y,Y],[1.06,2.079],1.74,detail=2)
    stone(g,91.36,b,-2.43,1.78,1.02,2.12,tint(ROCK,.67),.038)
    for y,Y in ((-2.25,-.95),(.32,1.62)):
        stone(g,90.68,91.4,y-.031,Y+.031,2.057,2.23,STONE,.031,detail=3)
    courses(g,[a,b,-9.6,4],[2.075,2.85,3.88],2.8,r=.071,detail=2)
    # Deep elbows; the staggered invert arrests the sightline at the second slot.
    for y,Y in ((-9.6,-3.1),(-1.28,-.48),(1.34,4)):
        courses(g,[a,b,y,Y],[3.874,5.60],2.13,mat=tint(STONE,.73),r=.085)
    stone(g,a,b,-.48,1.34,3.748,4.53,STONE,.064,level=True,detail=2)
    courses(g,[a,b,-9.6,4],[5.60,6.53,8.29],3.64,mat=tint(STONE,.66),detail=0)
    stone(g,93.54,94.54,-4.24,2.51,3.35,6.39,tint(ROCK,.55),.122)
    stone(g,93.01,94.38,-4.16,2.45,3.29,3.73,tint(ROCK,.7),.054)
    stone(g,93.04,94.29,-4.1,2.37,5.73,6.29,tint(ROCK,.7),.044)
    for y,Y in ((-3.59,-1.37),(-1.36,.54),(.55,1.81)):
        stone(g,89.22,91.08,y,Y,3.46,3.872,STONE,.068,detail=2)
    for j in range(9):
        y = -3.58+j*.6
        if j not in (2,3,7):
            stone(g,89.18,89.4,y+.006,y+.594,3.754,3.89,tint(CLAY,.69),.021)
    for y in (-3.19,-1.58,-.38,1.06):
        stone(g,89.66,91.04,y,y+.39,3.21,3.52,STONE,.055)
        stone(g,90.13,91.02,y+.044,y+.36,2.94,3.27,tint(STONE,.84),.045,tilt=-.55)
    # Rock corbels interrupted by occasional worked bearing slabs.
    for y,Y in ((-8.79,-6.37),(-4.98,-4.03),(2.93,4.12),(7.22,8.85)):
        for x,z,Z in ((83.72,5.63,7.77),(85.78,4.56,5.64),(87.51,3.9,4.62)):
            stone(g,x,91.13,y,Y,z,Z,tint(ROCK,1.35),.105,tilt=-.22)
            for i in range(3):
                spall(g,(x+g.r.uniform(.66,2.18),(y+Y)/2,Z-.18),
                      (g.r.uniform(.88,1.57),.47*(Y-y),.55*(Z-z)),(-.36,.12,-.17))
    courses(g,[a,b,7.2,9.43],[.19,1.02,2.45,3.88,5.89,8.24],2.48,mat=tint(STONE,.82))
    courses(g,[a,b,4.,7.2],[3.88,4.68,6.31,7.89],3.6,mat=tint(STONE,.89))
    stone(g,90.34,91.32,3.76,7.39,3.892,4.29,STONE,.078)
    # Shorten the six existing blocks at the transverse joint. Keep the
    # surrounding bond, random wear and fragile receiver seat unchanged.
    # Cut the beds before projecting the stone charts, not just collision.
    wall = len(g.parts)
    for lo,hi in ((.25,1.01),(2.62,4.48),(4.48,6.71),(6.71,7.93)):
        courses(g,[93.15,101.45,3.11,4.],[lo,hi],2.49,axis=0,mat=tint(STONE,.77))
    for x,X in ((93.17,94.34),(95.52,95.89),(96.58,101.38)):
        courses(g,[x,X,3.11,4.],[.996,1.83,2.64],1.61,axis=0,mat=tint(STONE,.85))
    for p,_,_,_ in g.parts[wall:]:
        x = p[:,0]
        if p[:,2].min()>2.56 or x.max()<97.18 or x.min()>99.34:continue
        a,b = x.min(),x.max()
        left,right = (a,97.18) if a<97.18 else (99.34,b)
        assert right-left>.21
        x[:] = left+(x-a)*(right-left)/(b-a)
    stone(g,94.19,96.69,2.88,3.34,.93,2.73,tint(ROCK,.53),.046)
    for x,X,h in ((94.28,95.57,1.16),(95.84,96.64,1.48)):
        stone(g,x,X,3.21,4.14,.953,h,STONE,.057)
        stone(g,x,X,3.22,4.01,2.34,2.71,ROCK,.067)
        stone(g,x+.046,X-.045,3.62,4.17,h-.023,h+.043,tint(CLAY,.79),.011,detail=2)
        for xx in np.linspace(x+.13,X-.13,3):
            tube(g,[(xx,3.61,h-.041),(xx-.023,3.58,h+.38),
                    (xx-.021,3.556,2.13),(xx,3.567,2.46)],
                 [.031,.025,.027,.035],tint(OXIDE,.75),n=10,across=(0.,1.,0.))
    courses(g,[93.17,101.33,7.58,9.35],[.19,1.08,2.85,4.89,7.95],2.83,axis=0,mat=tint(ROCK,1.29))
    for i in range(7):
        x = 93.25+i*1.14
        stone(g,x,x+1.131,6.84,7.13,.205,.501,STONE,.042,detail=2)
        if i not in (1,5):
            stone(g,x+.006,x+1.125,7.22,7.67,.17,.354,tint(CLAY,.57),.022)
    for x in (93.67,96.34,99.67):
        stone(g,x,x+.68,3.67,7.97,3.48,4.03,tint(STONE,.75),.082)
        stone(g,x+.07,x+.59,7.06,7.75,.315,3.53,tint(STONE,.7),.075)
        stone(g,x-.21,x+.86,6.56,7.86,3.17,3.6,STONE,.057)
    # Behind the short return there is only a crack between two opposed
    # shoulders. Keep the continuation hidden even from the far kerb.
    geology(g,(102.52,8.85,-.37),(0.,-6.24,0.),(0.,0.,8.18),39,41,.47,'end')
    courses(g,[101.17,102.03,3.62,6.16],[.18,.97,2.42,3.98,5.96,7.77],2.67,mat=STONE,r=.086,detail=2)
    courses(g,[101.56,102.47,6.88,8.82],[.19,1.38,2.88,4.17,6.44,7.87],2.66,mat=tint(ROCK,1.41))
    stone(g,101.04,102.07,5.67,7.71,2.56,2.97,ROCK,.056)
    stone(g,101.17,102.1,5.87,7.12,.29,.88,tint(STONE,.61),.077)
    for y in (6.27,6.451,6.64,6.794):
        tube(g,[(101.38,y,.84),(101.44,y-.036,1.19),(101.416,y+.021,1.94),
                (101.46,y,2.7)],[.035,.024,.021,.029],OXIDE,n=12,across=(1.,0.,0.))
    # Delaminated joint, fallen facing, and powdered stone interrupt the walk
    # short of the barrier. A glimpse of the narrow air path remains.
    for i in range(9):
        z = .5+i*.396
        spall(g,(101.29+.23*sin(i*1.27),4.41-.055*i,z),(.396,.75,.543),
              (-.21,.12,.17),tint(ROCK,g.r.uniform(.73,1.42)))
    spall(g,(101.05,4.96,.513),(.31,.67,.41),(-.19,.25,.23),ROCK)
    spall(g,(101.13,5.47,.391),(.35,.52,.33),(.21,.08,-.24),tint(STONE,.71))
    for j in range(65):
        y = g.r.uniform(4.14,6.76)
        x = g.r.uniform(100.78,101.34)
        h = g.r.uniform(.027,min(.24,(x-100.62)*.58))
        spall(g,(x,y,.318),(h*1.19,h*1.35,h),(.086,-.072,-.125),
              tint(SAND,.62) if j%5==1 else tint(ROCK,1.23),n=7)
    for j in range(58):
        x = g.r.uniform(93.74,101.52)
        y = g.r.uniform(7.14,7.55)
        h = g.r.uniform(.03,.126)
        spall(g,(x,y,.343),(h*1.52,h,h),(.12,.06,-.07),SAND if j%4 else ROCK)


def spindle(g, origin, profile, mat, *, axis=(0,0,1), n=32, loop=False, fracture=0.):
    """Turned section. Heel and inner floor are distinct from the barrel."""
    normal = np.array(axis)/np.linalg.norm(axis)
    u = np.array([0.,1.,0.]) if abs(normal[1])<.9 else np.array([1.,0.,0.])
    v = np.cross(normal,u)
    u = np.cross(v,normal)/np.linalg.norm(v)
    v = np.cross(normal,u)
    theta = np.arange(n)*2*pi/n
    d = np.cos(theta[:,None])*u+np.sin(theta[:,None])*v
    skew = .0023*np.sin(3*theta+.8)+.0018*np.cos(5*theta)
    rings, shade = [], []
    flaw = np.maximum(0,(np.cos(theta-1.11)-.89)/.11)
    flaw *= .93+.12*np.sin(23*theta+.41)
    for r,h,value in profile:
        scar = flaw*max(0.,h-.24)*fracture
        rings.append(origin+d*(r*(1+skew))[:,None]+(h-scar)[:,None]*normal)
        shade.append(value*g.r.uniform(.954,1.046,n)+scar*1.6)
    g.skin(rings,mat,shade,loop=loop,soft=.89)


def tube(g, path, radii, mat, *, n=16, across=(0.,1.,0.), hollow=0.):
    """Sweep in a plane. Fold a real bore back along the inside if specified."""
    path = np.array(path)
    tangent = np.gradient(path,axis=0);tangent /= np.linalg.norm(tangent,axis=1)[:,None]
    t = np.arange(n)*2*pi/n
    circle = np.cos(t[:,None])*across+np.sin(t[:,None])*np.cross(tangent,across)[:,None,:]
    p = path[:,None,:]+circle*np.broadcast_to(radii,len(path))[:,None,None]
    shade = g.r.uniform(.9,1.08,p.shape[:2])
    if hollow:
        inside = path[:,None,:]+circle*hollow
        p = np.vstack((p,inside[::-1]));shade = np.vstack((shade,.41*shade[::-1]))
    g.skin(p,mat,shade,loop=bool(hollow),soft=.91)


def bowl(g, x,y,r,h,mat,shape, nick):
    # Flat thrown foot with a shallow underside recess, turning ridges at the
    # shoulder, a rolled bead, thin wall and a dark hollow, all one shell.
    if shape==0:
        profile = [(.37,.041,.5),(.43,.012,.76),(.46,0,.65),(.55,0,.61),
                   (.57,.041,.78),(.56,.084,.61),(.61,.122,.86),(.73,.212,.95),
                   (.836,.367,.84),(.894,.526,1),(.932,.68,.96),(.956,.753,.84),
                   (.953,.78,.62),(.96,.81,.97),(.97,.876,.87)]
    elif shape==1:
        profile = [(.39,.024,.62),(.46,0,.61),(.62,0,.65),(.66,.035,.92),
                   (.64,.073,.77),(.661,.104,.68),(.69,.13,.85),(.742,.21,1.01),
                   (.823,.53,.9),(.845,.596,.97),(.835,.62,.65),(.854,.632,1.12),
                   (.848,.654,.81),(.868,.669,.97),(.908,.808,.9),(.918,.885,.72)]
    else:
        profile = [(.42,.036,.75),(.5,0,.7),(.6,0,.63),(.62,.096,.76),(.73,.187,.99),
                   (.82,.32,1.09),(.913,.599,.86),(.964,.833,.92)]
    profile += [(.982,.91,1.04),(1,.957,1.16),(.992,.99,1.2),(.972,1,1.27),
                (.951,.985,1.13),(.939,.94,1.05)]
    if shape==0:
        profile += [(.898,.776,.92),(.865,.615,.83),(.78,.418,.73),(.682,.274,.69),
                    (.59,.207,.76),(.464,.169,.84),(.36,.163,.86),(.21,.158,.76)]
    elif shape==1:
        profile += [(.855,.851,.84),(.805,.68,.71),(.75,.45,.67),(.612,.175,.48),
                    (.52,.112,.41),(.31,.09,.38)]
    else:
        profile += [(.91,.829,1.01),(.782,.59,.87),(.615,.372,.84),(.482,.286,.91),
                    (.362,.262,.67),(.32,.276,.92),(.26,.256,.86),(.1,.23,.84)]
    # Compress only the lifted part of the lip at an impact; expose pale core.
    angles = np.arange(72)*pi/36
    warp = .004*np.sin(angles*3+shape)+.003*np.cos(angles*5)
    hit = np.maximum(0,(np.cos(angles-nick)-.984)/.016)**.57
    rings, shade = [], []
    for radius,height,v in profile:
        loss = hit*max(0.,height-.72)*(1.,.16,.037)[shape]
        R = radius*r*(1+warp-loss*.104)
        H = 1.1898+h*(height-.68*loss+height*warp)
        if shape==1:
            # A pinched lip makes this a measure rather than a second bowl.
            nose = np.maximum(0,(np.cos(angles-2.27)-.82)/.18)**1.5
            R -= .006*(1-nose)*max(0.,height-.72)*3.56*(.5+.5*np.cos(angles-2.27))
            H += .003*nose*height**2
        rings.append(np.c_[x+R*np.cos(angles),y+R*np.sin(angles),H])
        # On the abraded highest edge, the exposed core is lighter. A thin
        # manganese line sits just below that on the inside of the measure.
        turn = .85 if shape==1 and abs(height-.851)<.001 else 1.
        shade.append(turn*g.r.uniform(.965,1.035,72)*(v+loss*1.35))
    # Fit the fired envelope back to the measuring ring after pinching.
    rings = np.asarray(rings)
    xy = rings[:,:,:2]
    xy -= (xy.min((0,1))+xy.max((0,1)))/2
    xy *= 2*r/np.ptp(xy,axis=(0,1))
    xy += [x,y]
    g.skin(rings,mat,shade,soft=.96)


def basin(g):
    # The plan transitions from long obround to sloping funnel off centre.
    # The outlet is a hole through the bottom, not a dot on the surface.
    shape = [(1.189,.303,.654,.108,.54),(1.205,.327,.676,.121,.77),
             (1.286,.347,.681,.138,.93),(1.312,.342,.678,.134,1.09),
             (1.325,.33,.664,.123,1.16),(1.324,.307,.641,.118,1.14),
             (1.316,.289,.626,.116,1.02),(1.299,.282,.619,.111,.89),
             (1.254,.26,.595,.116,.82),(1.237,.246,.578,.115,.7),
             (1.231,.233,.561,.12,.89)]
    rings, shade = [], []
    for z,a,b,r,v in shape:
        xy = rim(a,b,r,7,9,17)
        n = len(xy)
        wear = np.exp(-((xy[:,1]-.123)/.21)**2)*(xy[:,0]<-.2)
        rings.append(np.c_[xy+[90.468,.733],z-.0035*wear*max(0,(z-1.265)*16)])
        tide = np.cos(22*xy[:,1]+2*np.sin(15*xy[:,0]))
        lime = .115*tide if 1.235<z<1.261 else .018*tide
        shade.append(g.r.uniform(.936,1.084,n)*(v+.115*wear+lime))
    last = rings[-1][:,:2]
    centre = [90.401,1.121]
    direction = last-centre
    # Preserve cyclic order, including the long, shallow end of the sump.
    a = np.unwrap(np.arctan2(direction[:,1],direction[:,0]))
    t = a+.18*(np.arange(n)*2*pi/n+a[0]-a)
    e = np.c_[np.cos(t),np.sin(t)]
    for w,z,r,v in ((.33,1.224,.073,.79),(.62,1.219,.068,.88),(.85,1.213,.064,.68),
                    (1,1.209,.057,.66),(1,1.204,.049,.46),(1,1.19,.049,.26)):
        xy = last*(1-w)+w*(centre+e*r)
        rings.append(np.c_[xy,np.full(n,z)])
        # A soft mineral tide mark, not radial spokes around the waste.
        shade.append(v*(1+.047*np.sin(10*xy[:,0]-6*xy[:,1])))
    g.skin(rings,CUT,shade,loop=True,soft=.88)
    spindle(g,(*centre,1.188),[(.044,0,.33),(.051,.001,.43),(.05,.016,.78),
                              (.057,.021,.93),(.055,.025,1.26),(.046,.025,1.),(.042,.023,.75)],
            OXIDE,n=40,loop=True)
    spindle(g,(*centre,1.188),[(.043,0,.33),(.043,.005,.22)],ROCK)
    for i in range(-2,3):
        half = (.045**2-(i*.016)**2)**.5
        x = centre[0]+i*.016
        tube(g,[(x,centre[1]-half,1.207),(x,centre[1],1.21),(x,centre[1]+half,1.207)],
             .0037,BRASS,n=10,across=(1,0,0))


def outlet(g):
    # An offset repair sleeve is tightened on a clay elbow with a bent key.
    y,z = .85,1.574
    spindle(g,(91.39,y,z),[(.133,0,.44),(.143,.04,.64),(.14,.077,.79),
                           (.118,.102,1.),(.102,.11,.73),(.071,.11,.53),(.068,0,.36)],
            STONE,axis=(-1,0,0),loop=True,n=42)
    path = [(x,y,z) for x in (91.38,91.16,90.88,90.66)]
    for i in range(1,11):
        a = i*pi/20
        path.append((90.66-.121*sin(a),y,z-.121*(1-cos(a))))
    path += [(90.539,y,1.438),(90.539,y,1.424),(90.539,y,1.414)]
    tube(g,path,[.069,.06,.062,.059]+[.058]*10+[.064,.065,.062],tint(CLAY,.85),n=40,hollow=.038)
    for x,w,mat in [(91.03,.095,CLAY),(90.93,.155,tint(SLIP,.73)),(90.788,.036,OXIDE)]:
        spindle(g,(x,y,z),[(.061,0,.45),(.072,.002,.83),(.081,.007,.94),
                            (.079,w-.008,.75),(.082,w-.004,1.12),(.074,w,.97),(.058,w,.54)],
                mat,axis=(-1,0,0),loop=True,n=42)
    for x in (90.904,90.803):
        spindle(g,(x,y,z),[(.076,0,.6),(.087,.004,1),(.088,.012,1.17),(.08,.017,.83)],
                BRASS,axis=(-1,0,0),loop=True)
    stone(g,90.762,90.927,y-.033,y+.028,z+.067,z+.105,OXIDE,.009)
    spindle(g,(90.842,y-.058,z+.091),[(.012,0,.58),(.014,.106,.98),(.009,.12,1)],BRASS,axis=(0,1,0),n=12)
    # A shallow cup washer under the far end of each wall grip.
    for z in (1.48,1.815):
        for yy in (1.97,2.351):
            spindle(g,(90.888,yy,z),[(.057,0,.48),(.056,.097,.87),(.046,.109,.96),
                                      (.04,.112,.63),(.032,.122,1.05)],OXIDE,axis=(-1,0,0))
        route = [(90.815,1.97,z),(90.684,1.97,z)]
        for a in np.linspace(0,pi/2,8)[1:]:
            route.append((90.684-.048*sin(a),2.018-.048*cos(a),z))
        for a in np.linspace(0,pi/2,8):
            route.append((90.684-.048*cos(a),2.303+.048*sin(a),z))
        route.append((90.815,2.351,z))
        tube(g,route,[.023,.022]+[.02]*6+[.018,.018]+[.02]*6+[.022,.023],
             BRASS,n=20,across=(0.,0.,1.))


def cap(g, y, j):
    # Clay caps are shallow L sections let into a rebate. The pale one is
    # slightly proud. The broken cap has a real, uneven diagonal end face.
    profile = [(89.994,1.133,.51),(89.982,1.139,.79),(89.98,1.178,.92),
               (89.982,1.187,1.13),(89.99,1.194,1.29),(90.011,1.198,1.21),
               (90.046,1.197,1.13),(90.092,1.195,1.02),(90.103,1.188,.74),
               (90.103,1.16,.52),(90.014,1.16,.42),(90.014,1.133,.51)]
    rings,shade = [], []
    samples = list(np.linspace(0,1,18))
    if j in (3,5,7,8):
        samples = sorted(samples+[.473,.487,.496,.509,.519,.539,.547])
    for k,t in enumerate(samples):
        pts = []
        for i,(x,z,v) in enumerate(profile):
            dy = t*(.592 if j!=2 else .247)
            if j==2:dy += t*((x-90)*1.32+.009*sin(i*2))
            if j==7:
                x -= max(0,90.09-x)*.215
                z += max(0,z-1.16)*.625
            wear = .0028*(1+sin(11*t+j*1.72)) if 2<i<8 else .0003
            if j in (3,5,7,8):
                scrape = np.exp(-((t-.496)/.008)**2)+.55*np.exp(-((t-.539)/.007)**2)
                wear += .0031*scrape*(2<=i<=6)
            pts.append((x+wear*.51,y+.004+dy,z-.61*wear))
        rings.append(pts)
        shade.append([v*g.r.uniform(.944,1.07)*(.74 if k in (0,len(samples)-1) else 1.) for x,z,v in profile])
    # The return of the L section is concave. Keep the end fans inside
    # the elbow, including on the cut end with its oblique break.
    hx,hz = (89.983,1.182) if j==7 else (90.002,1.175)
    hubs = [(hx,y+.004,hz),(hx,y+(.253 if j==2 else .596),hz)]
    g.skin(rings,SLIP if j==7 else tint(CLAY,g.r.uniform(.75,.95)),shade,soft=.84,hubs=hubs)


def patch_tools(g):
    # Scraper for dressings: asymmetric, flattened bronze tongue, turned grip,
    # two flattened, spare clay ferrules.
    origin = np.array([90.346,-1.34,1.1895])
    axis = np.array([-.31,.951,0])
    axis /= np.linalg.norm(axis)
    right = np.array([axis[1],-axis[0],0.])
    def at(x,y,z):
        return origin+axis*x+right*y+[0.,0.,z]
    spindle(g,at(-.184,0,.022),[(.014,0,.51),(.022,.009,.89),(.022,.021,1.17),
            (.017,.026,.64),(.017,.039,.91),(.02,.047,.78),(.022,.126,1.01),
            (.019,.14,.95),(.016,.148,.64),(.016,.167,.76)],tint(CLAY,.58),axis=axis,n=24)
    spindle(g,at(-.044,0,.022),[(.016,0,.47),(.021,.007,1.),(.02,.025,.89),
            (.014,.028,.76)],OXIDE,axis=axis,n=20)
    stations = [(-.038,.011,.021,.007),(.034,.009,.015,.006),(.057,.025,.009,.006),
                (.122,.041,.005,.005),(.133,.042,.002,.002)]
    rings, shade = [], []
    for x,w,h,t in stations:
        rings.append([at(x,y,h-dz) for y,dz in ((w*.84,t), (w,0), (.83*w,-t),
                      (-.78*w,-t),(-w,0),(-.83*w,t))])
        shade.append([.83,1.12,.9,.72,1.19,.61])
    # axis cross right is down, so a CCW profile in (right,down) carries
    # its outer normal on the sweep.
    g.skin(np.asarray(rings)[:,::-1],tint(BRASS,.81),shade,soft=.51)
    for j,(x,y) in enumerate(((90.626,-1.471),(90.589,-1.602))):
        spindle(g,(x,y,1.189),[(.041,0,.32),(.053,.002,.74),(.055,.014,1.),
                (.053,.022,1.17),(.043,.023,.99),(.038,.019,.7),(.037,.003,.55)],
                tint(CLAY,.82) if j else tint(SLIP,.77),n=30,loop=True)


def dresser(g):
    # Bedded cantilever, accessible pockets, removable lip and empty seat.
    for i in range(5):
        y = -3.50+i*1.20
        stone(g,89.999,90.88,y+.002,y+1.198,.964,1.164,tint(STONE,.87),.037,level=True,detail=4)
        stone(g,90.103,90.88,y+.002,y+1.198,1.139,1.19,CUT,.011,level=True,detail=5)
        stone(g,90.24,90.97,y+.16,y+.43,.734,1.015,STONE,.039,tilt=-.58,detail=2)
        stone(g,90.58,91.,y+.18,y+.41,.465,.803,tint(STONE,.83),.041,tilt=-.46)
    for j in range(10):
        y = -3.5+.6*j
        if j != 6:cap(g,y,j)
        if j in (2,6):
            for yy in ([y+.469] if j==2 else [y+.125,y+.49]):
                spindle(g,(90.055,yy,1.16),[(.018,0,.47),(.02,.005,.65),(.016,.01,.9),
                                          (.009,.011,.64),(.008,.003,.29)],OXIDE,loop=True,n=22)
    # Spares of different ages and bore diameters recessed off the bench.
    for j,y in enumerate((-2.08,-1.795,-1.516,-1.27)):
        mat = tint(CLAY,.74+.09*j) if j!=1 else tint(SLIP,.76)
        r = (.108,.114,.118,.074)[j]
        h = (.455,.405,.395,.327)[j]
        profile = [(r-.025,0,.48),(r,0,.63),(r+.004,.027,.79),(r-.004,.048,.64),
                   (r-.005,h-.066,.87),(r+.009,h-.05,1),(r+.012,h-.01,.96),
                   (r+.004,h,1.17),(r-.016,h,.91),(r-.024,h-.024,.59),(r-.026,.025,.42)]
        spindle(g,(91.089+.034*sin(j*4),y,1.056),profile,mat,loop=True,n=38,fracture=.49 if j==2 else 0.)
    patch_tools(g)
    # Loosely cemented grains below the shelf collect against the back wall.
    for j in range(28):
        y = g.r.uniform(-3.48,2.45);x = g.r.uniform(90.3,90.78)
        h = g.r.uniform(.012,.049)
        spall(g,(x,y,.318),(h*2.15,h*1.41,h),(.12,.06,-.07),CLAY if j%5==1 else SAND,n=6)
    basin(g)
    outlet(g)
    bowl(g,90.43,-.27,.151,.117,SLIP,0,3.54)
    bowl(g,90.40,-.64,.087,.17,CLAY,1,1.71)
    bowl(g,90.44,1.78,.175,.064,tint(SLIP,.74),2,2.76)


def return_wall(lib):
    g=Yard(8031)
    returns(g)
    g.emit(lib,'SM_Returns')


def build(lib):
    for name,recipe,seed in [('SM_Cistern',vault,4826),('SM_Quays',quays,1464),('SM_Dresser',dresser,373)]:
        g = Yard(seed)
        recipe(g)
        g.emit(lib,name)
    return_wall(lib)


if __name__ == '__main__':
    library = Assets(sys.argv[1])
    build(library)
    library.commit()
