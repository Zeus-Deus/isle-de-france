"""Leader → scaffold → laterals → articulated switches → pendent shoot fans."""
from math import atan2, tau, sin
from functools import partial
import numpy as np
from scipy.spatial import cKDTree
from wood import Tree, A, B, C, D, Z, WEST, polar, unit, faces, at


class Crown:
    def __init__(self, tree, native=False):
        self.tree = tree
        self.native = native and not tree.far
        self.rng = tree.rng
        self.far = tree.far
        self.sprays = []

    def grow(self, origin, aim, size, radius, segments, sides, arch, bend):
        u = self.rng.uniform
        t = np.linspace(0,1,segments+1)[:,None]
        v = unit(aim)
        arc = arch*Z + polar(u(0,tau))*bend
        path = t*v+np.sin(t*np.pi)*arc
        # Piecewise deviations plus two-scale bowing avoid spline-perfect limbs.
        for k in range(1,len(path)):
            path[k] += np.array([u(-1,1) for _ in range(3)])*min(.048,.22/segments)
        # Dampen isolated right-angle elbows while keeping broad directional kinks.
        path[1:-1] += .182*(path[:-2]+path[2:]-2*path[1:-1])
        line = np.empty((len(path),4))
        line[:,:3] = origin[:3]+path*size
        line[:,3] = radius*((1.-.85*t[:,0])**.8)
        line[:,3] = np.maximum(line[:,3],.00145 if not self.far else .004)
        line[0,3] *= 1.24
        return self.tree.limb(line,sides)

    def fan(self, path, count, azimuth, tint, scale=1.):
        u = self.rng.uniform
        # Spin successive pendants through a loose spiral; some new terminal shoots lift.
        ph = u(0,tau)
        for j in range(count):
            at_t = (j+u(.35,1.))/count if j+1<count else 1.
            q = at(path,.16+.84*at_t)
            ab = ph + j*2.39+u(-.35,.35)
            dry = self.rng.random()<.052
            d = polar(azimuth)*u(.21,.91) + polar(ab)*u(.42,1.0) + WEST*u(.07,.53)
            d += Z*(u(-.12,.28) if j+1==count and u(0,1)<.47 else u(-1.61,-.57))
            l = scale*u(.53,1.02)
            l = min(l,(q[2]-2.13)*.89)
            if l < .26: continue
            self.sprays.append((q[:3],unit(d),l,u(.32,.54),u(0,tau),u(-.76,.76),u(-.095,.095),
                                self.rng.randrange(8),tint+u(-.16,.16),u(.63,1.) if dry else u(0,.35)))

    def cards(self):
        pos,dirs,l,w,rotation,twist,ripple,cell,hue,dry = map(np.array,zip(*self.sprays))
        count = len(l)
        # Exposure from neighbourhood density, smoothed across nearby tufts.
        crowd = cKDTree(pos).query_ball_point(pos,1.12,return_length=True)
        # Keep sun shafts between boughs and expose woody silhouettes in the interior.
        if not self.far:
            retain = np.random.default_rng(16).random(len(pos)) < np.clip(.95-.0047*crowd,.43,.93)
            pos,dirs,l,w,rotation,twist,ripple,cell,hue,dry,crowd = [x[retain] for x in
                (pos,dirs,l,w,rotation,twist,ripple,cell,hue,dry,crowd)]
            count = len(l)
        ao = .98-.38*np.minimum(crowd/96.,1.)
        rows = 7 if self.native else (3 if self.far else 4)
        cols = 5 if self.native else 3
        progress = np.linspace(0,1,rows)[None,:,None,None]
        across = np.linspace(-1,1,cols)[None,None,:,None]
        def block(v): return v.reshape(count,1,1,-1)
        # Twisted ruled surface with an off-plane midrib. Top centre is pegged to wood.
        t = progress*(1.008 if self.native else 1.)-(.008 if self.native else .004)
        axis = block(unit(dirs - (.381 if self.native else .26)*Z + .036*WEST))
        sag = -1.35*Z+.43*WEST
        scale = np.maximum(1.,np.linalg.norm(axis[:,0,0]+sag*.54,axis=-1))
        centre = block(pos)+block(l/scale)*(t*axis + t*t*.55*sag)
        along = unit(axis+1.1*t*sag)
        right = unit(np.cross(axis,np.where(abs(axis[:,:,:,2:3])<.9,Z,WEST)))
        side = unit(right - (right*along).sum(axis=-1,keepdims=True)*along)
        angle = block(rotation)+progress*block(twist)
        cross = side*np.cos(angle)+np.cross(along,side)*np.sin(angle)
        fan_n = np.cross(cross,along)
        halfwidth = block(l*w*.5)
        if self.native:
            # Narrow the lacy surfaces, especially in the inner crown. Keep
            # the full pendant length and attach each one to the original peg.
            halfwidth *= block(.745+.106*ao)
            halfwidth = halfwidth*(.924+.115*np.sin(progress*3.4)-.144*progress)
            # A curved spray folds out of plane and narrows at its tip. A
            # single common axis anchors it; leave open space between fans.
            tip = progress*progress*across
            centre = centre + fan_n*halfwidth*tip*block(.28*np.sin(rotation))
            centre -= Z*halfwidth*(across**2)*(.16+.27*progress)
        p = centre + halfwidth*(across*cross + fan_n*(across**2*block(ripple)*3.25
                                    +across*np.sin(progress*6.4+block(hue)*8)*.16))
        n = unit(np.cross(np.gradient(p,axis=2),np.gradient(p,axis=1)))
        # Feather normals; keep card creases, soften their discontinuity in transmitted light.
        n = unit(n*.57+fan_n*.43+along*(progress-.52)*.36)
        uv = np.empty((*p.shape[:3],2))
        uv[:,:,:,0] = ((cell[:,None,None]%4) + .5 + across[:,:,:,0]*.497)/4
        uv[:,:,:,1] = (cell[:,None,None]//4+.005+progress[:,:,:,0]*.992)/2
        c = np.ones((*p.shape[:3],4))
        c[:,:,:,0] = hue[:,None,None]+.19*progress[:,:,:,0]
        c[:,:,:,1] = ao[:,None,None]*(.77+.23*progress[:,:,:,0])
        c[:,:,:,2] = dry[:,None,None]
        c[:,:,:,3] = (.19+.022*p[:,:,:,2])+.51*progress[:,:,:,0]
        if self.native:
            # Static branches and their first spray sample must agree in a
            # gust. Faster travel only belongs to the free, outer half.
            c[:,:,:,3] = (progress**1.25*block(.77+.21*ao))[:,:,:,0]
        triangles = faces(rows,cols)[None]+(rows*cols)*np.arange(count)[:,None,None]
        self.tree.leaf.add(p,uv,c,triangles,n)
        if not self.far:
            self.filaments(pos,dirs,ao)

    def filaments(self, pos, dirs, ao):
        # Loose, millimetre-wide strands extend beyond the hanging sprays.
        # Concentrate on the underside but feather higher boughs against the sky.
        rng = np.random.default_rng(4138)
        order = np.argsort(pos[:,2]+rng.uniform(0,1.22,len(pos)))
        if self.native:
            exposed = (pos[order[320:],1]-.51*pos[order[320:],2]
                       -2.35*ao[order[320:]]+rng.normal(0.,2.8,len(order)-320))
            edge = order[320:][np.argsort(exposed)[:484]]
            # Physical switches extend in front of and through the painted
            # tips, with exposed light gaps rather than a second full card.
            idx = np.repeat(np.r_[order[:320],edge],rng.integers(10,16,804))
        else:
            idx = np.repeat(order[:96],5)
        count = len(idx)
        t = np.linspace(0.,1.,6)[None,:,None,None]
        def rand(a,b): return rng.uniform(a,b,(count,1,1,1))
        direction = dirs[idx,None,None,:]
        side = rand(-1.,1.)*np.array([1.,0.,0.])+rand(-1.,1.)*WEST
        axis = unit(.72*direction+.44*side+.22*WEST+Z*rand(.12,.76))
        length = rand(.27,.58)
        if self.native:
            length = np.minimum(rand(.18,.62),(pos[idx,2]-2.13)[:,None,None,None]*.81)
        fall = -Z + WEST*.39 + side*.18
        if self.native:
            # Individual long tips hang beneath the twig, bending downwind.
            fall = -Z*rand(1.02,1.33)+WEST*rand(.12,.68)+side*.23
        x = pos[idx,None,None,:]+length*(axis*(t-.48*t*t)+fall*.65*t*t)
        twist = rand(0,tau)+t*rand(-.7,.7)
        width = np.cos(twist)*np.array([1.,0.,0.])+np.sin(twist)*WEST
        diameter = rand(.00096,.00191) if self.native else rand(.0012,.0027)
        p = x+width*np.array([-.5,.5])[None,None,:,None]*diameter*(1-.65*t**2)
        n = unit(np.cross(np.gradient(p,axis=2),np.gradient(p,axis=1)))
        # Dense patches within the strand atlas; avoid sampling empty space or the twig.
        # One contiguous 6 × 14 texel patch per cell includes space around
        # the 2 × 8 strip for bilinear filtering. Check the exported UVs
        # against the actual atlas whenever its branching pattern changes.
        patches = np.array([(522,1352),(1424,1305),(2569,1283),(3581,924),
                            (577,2946),(1539,3260),(2544,3304),(3526,3214)])
        uv = np.broadcast_to(patches[rng.integers(0,8,count),None,None,:],(count,6,2,2)).astype(float).copy()
        uv[:,:,:,0] += [-1,1]
        uv[:,:,:,1] += t[:,:,:,0]*8-4
        c = np.ones((*p.shape[:3],4))
        c[:,:,:,0] = (rand(.21,.64)+.24*t)[:,:,:,0]
        c[:,:,:,1] = ao[idx,None,None]
        c[:,:,:,2] = rand(0.,.3)[:,:,:,0]
        c[:,:,:,3] = .19+.022*p[:,:,:,2]+.51*t[:,:,:,0]
        if self.native:
            c[:,:,:,3] = (t**1.17*rand(.76,1.))[:,:,:,0]
        tri = faces(6,2)[None]+12*np.arange(count)[:,None,None]
        self.tree.leaf.add(p,uv/4096.,c,tri,n)

    def lateral(self, path, az, tint):
        u = self.rng.uniform
        count = 4 if self.far else self.rng.randint(5,8)
        for j in range(count):
            frac = .18+.82*(j+u(.2,1.))/count if j<count-1 else 1.
            base = at(path,frac)
            angle = az+u(.49,1.48)*(-1)**j
            d = polar(angle) + Z*u(-.56,1.12) + WEST*u(-.11,.48)
            l = u(.58,1.48)*(1.12-.33*frac)
            twig = self.grow(base,d,l,min(base[3],l*.016),4 if self.far else 6,
                             3 if self.far else 4,u(.028,.22),u(.05,.21))
            if self.rng.random()<.075: continue
            colour = tint+u(-.14,.14)
            if self.far:
                self.fan(twig,8,angle,colour,1.40)
                continue
            self.fan(twig,3,angle,colour)
            for k in range(self.rng.randint(3,5)):
                root = at(twig, u(.28,.99))
                b = angle + u(.51,1.74)*(-1)**k
                v = polar(b)+WEST*.36+Z*u(-.94,1.07)
                sz = u(.29,.83)
                end = self.grow(root,v,sz,min(root[3]*.71,.008),3,3,u(.04,.22),u(.05,.14))
                if self.rng.random()>.06:
                    self.fan(end,self.rng.randint(3,6),b,colour,u(.81,1.12))

    def populate(self, axes):
        u = self.rng.uniform
        for i,axis in enumerate(axes):
            start = .46 if i==0 else .19
            stem = axis[-1,:3]-axis[0,:3]
            length = np.linalg.norm(stem)*(1-start)
            count = max(6,round(length*1.72)) if not self.far else max(5,round(length*1.26))
            ph = u(0,tau)
            for j in range(count):
                t = start+(1-start)*((j+u(.05,.9))/count if j<count-1 else 1.)
                base = at(axis,t)
                angle = ph+j*2.4+u(-.49,.49)
                bias = (unit(stem)*[1.,1.,0.])*.87
                # Wind shear holds leeward limbs out over sand, not in symmetric tiers.
                aim = polar(angle)+WEST*u(.06,.61)+bias+Z*u(-.11,1.14)
                if t>.79: aim += Z*.64
                az = atan2(aim[1],aim[0])
                l = u(1.43,3.10)*(1.03-.42*t**4)
                radius = min(base[3]*.79,l*.029)
                path = self.grow(base,aim,l,radius,6 if self.far else 9,5 if self.far else 8,
                                 u(-.05,.12),u(.06,.17))
                self.lateral(path,az,u(.23,.66))
        self.cards()


def build(name, seed, design, far, out, native=False):
    tree = Tree(seed,far)
    tree.native = native and not far
    axes = tree.scaffold(design)
    if not far:
        from join import integrate
        integrate(tree,.0235 if native else .046)
    Crown(tree,native).populate(axes)
    tree.bark.save(out,name+'Bark')
    tree.leaf.save(out,name+'Leaf')


variants = {key:partial(build,key,seed,design,key=='Far')
            for key,seed,design in [('A',2937,A),('B',5471,B),('C',4809,C),('D',8915,D),('Far',14283,B)]}