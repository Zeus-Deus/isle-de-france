"""Wind-pruned dry woodland. Metre-space root stools, scaffolds and leafy sprays."""
import sys
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import map_coordinates, gaussian_filter, distance_transform_edt
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
from assets import Assets, block, mesh
from library import shader
from hand import union, segment
from skimage.measure import marching_cubes
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

UP = np.array([0., 0., 1.])
LEE = np.array([1., 0., 0.])
TAU = np.pi * 2

# Main growing axes: x, y, height, radius. Major elbows are placed individually;
# the finer hierarchy grows out of their nodes, not from a crown volume.
SCAFFOLDS = (
    (  # old fig, gap under a hooked windward bough
        [(0,0,-.34,.42),(-.03,.01,.15,.37),(.03,.07,.63,.29),(.18,.09,1.17,.27),
         (.12,.13,1.6,.229),(.16,.19,2.1,.207),(.4,.14,2.52,.194),(.46,.22,2.86,.159),
         (.35,.41,3.24,.146),(.47,.67,3.65,.118),(.8,.71,3.94,.075)],
        [(-.12,-.17,-.28,.205),(-.2,-.18,.34,.147),(-.11,-.23,1,.154),(-.2,-.2,1.38,.149),
         (-.36,-.16,1.7,.139),(-.76,-.22,1.85,.118),(-1.04,-.18,2.11,.105),
         (-1.12,-.1,2.56,.087),(-.98,-.25,2.86,.075),(-1.08,-.57,3.18,.053)],
        [(.24,-.05,-.28,.23),(.25,-.11,.39,.163),(.27,-.11,.94,.156),(.38,-.16,1.44,.134),
         (.32,-.24,2.05,.129),(.61,-.41,2.47,.125),(1.2,-.56,2.61,.083),
         (1.45,-.49,2.82,.066),(1.85,-.54,3.07,.049)],
        [(.01,.19,.46,.165),(-.14,.36,1.13,.14),(-.4,.51,1.69,.122),
         (-.44,.74,2.25,.114),(-.71,1.21,2.57,.084),(-.66,1.58,2.83,.051)],
        [(.4,.14,2.52,.126),(.19,-.18,2.87,.092),(.22,-.58,3.1,.082),
         (.01,-.76,3.45,.059),(.06,-1.03,3.6,.043)],
    ),
    (  # wind-drawn, two long reaching arms
        [(0,0,-.35,.258),(.04,.04,.16,.218),(.24,.09,.63,.182),(.3,.18,1.17,.148),
         (.26,.27,1.62,.153),(.52,.3,1.99,.148),(.98,.34,2.3,.12),
         (1.54,.48,2.58,.096),(1.83,.71,2.95,.087),(2.3,.81,3.06,.051)],
        [(-.1,-.09,-.26,.196),(-.12,-.13,.34,.161),(.05,-.24,.96,.134),(.41,-.26,1.48,.118),
         (.59,-.49,2.13,.097),(.93,-.7,2.62,.082),(1.15,-1.06,2.77,.066),
         (1.65,-1.39,2.89,.042)],
        [(.26,.26,1.54,.131),(.06,.52,1.94,.096),(.14,.65,2.31,.089),
         (-.16,.93,2.72,.085),(-.04,1.15,3.11,.059),(.23,1.28,3.38,.044)],
        [(-.15,.06,.02,.128),(-.32,.08,.56,.11),(-.31,-.07,1.24,.088),(-.19,-.29,1.52,.084),
         (-.32,-.41,1.96,.07),(-.24,-.48,2.32,.066),(-.42,-.8,2.73,.043)],
        [(.98,.34,2.3,.092),(1.04,.02,2.75,.084),(1.,-.08,3.05,.075),
         (1.32,-.08,3.4,.067),(1.72,-.16,3.68,.041)],
    ),
    (  # clustered slender coppice with a tall leader
        [(0,0,-.29,.257),(-.07,0,.24,.197),(-.18,-.07,.9,.155),(-.1,.03,1.36,.138),
         (-.15,-.04,1.97,.121),(-.06,.13,2.45,.112),(.24,.33,2.93,.105),
         (.4,.13,3.43,.088),(.39,.21,3.94,.065),(.52,.47,4.23,.045)],
        [(.09,.04,-.27,.185),(.17,.14,.18,.123),(.24,.31,.71,.105),(.22,.62,1.16,.09),
         (.16,.69,1.6,.088),(.21,.98,2.2,.087),(.04,1.2,2.52,.061),(.03,1.59,2.99,.046)],
        [(.03,-.11,-.29,.157),(.14,-.27,.31,.108),(.14,-.42,.83,.082),
         (.32,-.45,1.49,.075),(.52,-.65,1.95,.071),(.5,-.88,2.29,.058),(.78,-1.04,2.56,.041)],
        [(-.22,.04,-.27,.125),(-.34,.1,.16,.094),(-.49,.07,.49,.088),
         (-.74,.22,1.1,.08),(-.72,.38,1.79,.075),(-.92,.56,2.21,.061),
         (-1.29,.77,2.54,.053),(-1.57,.88,2.96,.039)],
        [(-.06,.13,2.45,.084),(-.45,-.06,2.69,.072),(-.61,-.56,3.04,.058),
         (-.93,-.82,3.23,.039)],
        [(.16,.15,.23,.102),(.42,.12,.58,.087),(.57,.05,1.3,.071),
         (.9,.03,1.88,.066),(1.14,.19,2.47,.053),(1.57,.23,2.74,.035)],
    ),
    (  # split crown, low fork and an arched opening
        [(0,0,-.37,.337),(.03,-.05,.17,.285),(.17,-.03,.62,.243),(.23,-.17,1.16,.201),
         (.03,-.24,1.63,.18),(-.42,-.19,1.96,.141),(-.81,-.19,2.48,.109),
         (-1.12,-.46,2.71,.096),(-1.58,-.54,2.81,.062)],
        [(.23,-.17,1.16,.19),(.5,-.12,1.52,.154),(.75,-.21,1.97,.144),
         (1.11,-.14,2.25,.115),(1.58,-.04,2.38,.104),(1.89,.03,2.61,.08),
         (2.18,.26,2.64,.047)],
        [(-.09,.1,-.23,.224),(-.23,.18,.36,.158),(-.13,.39,.8,.133),(-.15,.74,1.22,.115),
         (-.07,.88,1.71,.107),(-.1,1.16,2.11,.099),(.05,1.34,2.55,.09),
         (.5,1.37,2.79,.068),(.76,1.59,3.04,.054)],
        [(.76,-.19,1.99,.124),(.84,-.46,2.41,.108),(.7,-.82,2.76,.083),
         (.72,-1.11,3.18,.07),(.94,-1.51,3.33,.047)],
        [(-.42,-.19,1.96,.106),(-.49,.2,2.26,.087),(-.57,.5,2.79,.082),
         (-.43,.63,3.06,.071),(-.39,.51,3.47,.047)],
    ),
)


def norm(x):
    return x / max(np.linalg.norm(x), 1.e-10)


def horizon(a):
    return np.array([np.cos(a), np.sin(a), 0.])


def ramp(x):
    return np.clip(x, 0., 1.)


class Surface:
    def __init__(self):
        self.parts = []
        self.size = 0

    def add(self, p, f, uv, c, extra, n):
        self.parts.append((p.reshape(-1,3), f+self.size, uv.reshape(-1,2),
                           c.reshape(-1,4), extra.reshape(-1,2), n.reshape(-1,3)))
        self.size += p.size//3

    def timber(self,p,tri,c,n):
        # Local triplanar coordinates stay fixed as instances rotate. Store
        # the third projected coordinate and the two independent weights.
        n = n.reshape(-1,3)
        q = n**4
        q /= q.sum(axis=1,keepdims=True)
        p = p.reshape(-1,3)
        self.add(p,tri,p[:,[0,2]],np.c_[c.reshape(-1,3),q[:,2]],np.c_[p[:,1],q[:,0]],n)

    def save(self, lib, part, index):
        p,t,uv,c,aux,n = [np.vstack(a) for a in zip(*self.parts)]
        lib.add(f'SM_Copse{index}{part}', 'M_Copse'+part, p, t, uv=uv, c=c, uv1=aux, n=n)


def curve(points, count):
    s = np.r_[0., np.linalg.norm(np.diff(points[:,:3],axis=0),axis=1).cumsum()]
    return CubicSpline(s, points, bc_type='natural')(np.linspace(0.,s[-1],count))



def fuse(wood, chains, index):
    """Coalesce the root plate, aerial props and torsion ridges into one skin."""
    coords = np.vstack(chains)
    pitch = (.0355,.031,.032,.032)[index]
    margin = coords[:,3:]+.14
    corner = (coords[:,:3]-margin).min(0)
    far = (coords[:,:3]+margin).max(0)
    axes = [np.arange(a,b,pitch,dtype='f') for a,b in zip(corner,far)]
    field = np.full(tuple(map(len,axes)), 2., 'f')
    for path in chains:
        radius = path[:,3].max()
        blend = np.clip(radius*.51,.026,.098)
        # Evaluate a swept union on its local box. Every sub-branch contributes
        # once, so extra samples along a curve never thicken its junctions.
        pad = path[:,3:]+blend+.07
        low = np.maximum(0,np.floor(((path[:,:3]-pad).min(0)-corner)/pitch).astype(int))
        high = np.ceil(((path[:,:3]+pad).max(0)-corner)/pitch).astype(int)+1
        box = tuple(map(slice,low,high))
        slab = field[box]
        sdf = np.full_like(slab,1.)
        for a,b in zip(path,path[1:]):
            bound = max(a[3],b[3])+blend+.058
            begin = np.maximum(low,((np.minimum(a,b)[:3]-bound-corner)/pitch).astype(int))
            end = np.minimum(high,((np.maximum(a,b)[:3]+bound-corner)/pitch).astype(int)+2)
            window = tuple(map(slice,begin-low,end-low))
            pts = np.meshgrid(*(ax[i:j] for ax,i,j in zip(axes,begin,end)),indexing='ij',sparse=True)
            diff = segment(a[:3],b[:3],a[3],b[3],pts)
            sdf[window] = np.minimum(sdf[window],diff)
        slab[:] = union(slab,sdf,blend)
    # Trim excess buried volume; permit irregular folds at the ground line.
    field = np.maximum(field,-axes[2][None,None,:]-.246)
    field = gaussian_filter(field,.485)
    pos, tri, _, _ = marching_cubes(field,level=0.,spacing=(pitch,)*3,
                                    allow_degenerate=False,gradient_direction='ascent')
    p = pos.astype(float)+corner
    tri = tri.astype(np.int32)
    edges = np.concatenate((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]))
    adj = coo_matrix((np.ones(len(edges)),edges.T),shape=(len(p),len(p))).tocsr()
    count,labels = connected_components(adj,directed=False)
    if count>1:
        # Suppress enclosed voids and sub-voxel fragments, not detached limbs.
        keep = labels==np.bincount(labels).argmax()
        if (~keep).sum()>96:
            raise ValueError('Separated scaffold')
        p = p[keep]
        tri = (keep.cumsum()-1)[tri[keep[tri[:,0]]]].astype(np.int32)
        adj = adj[keep][:,keep]
    mass = adj.sum(axis=1).A
    for k in (.54,-.48,.57,-.44,.41):
        p += k*(adj@p/mass-p)
    def face_vectors():
        return np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]])
    if np.sum(p[tri[:,0]]*face_vectors())<0.:
        tri = tri[:,[0,2,1]]
    n = mesh.unit(mesh.accum(len(p),tri,face_vectors()))
    x,y,z = p.T
    fibre = np.cos(41*x+8*z+2.*np.sin(y*12+z*2))*np.cos(38*y-6*z+np.sin(x*11))
    knurl = np.sin(16*y+3*z)*np.cos(24*x-5*z+1.6*np.cos(5*y+z))
    # Wavering split lines, compression ridges and occluded old branch scars.
    a = 38*x+22*y+3.*np.sin(2.31*z+7*y)+1.2*np.sin(8*z+3*x)
    b = 16*x-29*y+1.6*np.cos(4*z+12*y)
    splits = np.exp(-3.2*(1.-np.cos(a)))*ramp(.42+.75*np.sin(b+3*z))
    relief = .0038*fibre+.0072*knurl-.0128*splits
    scar = np.zeros(len(p))
    for i,stem in enumerate(SCAFFOLDS[index][:3]):
        for j in range(2 if i==0 else 1):
            h = (.87,1.81)[j]+.17*i
            q = np.array(stem)
            if q[0,2]>h:
                continue
            center = np.array([np.interp(h,q[:,2],s) for s in q.T])
            out = horizon(-1.28+i*2.35+j*3.48+index*.47)
            pick = np.linalg.norm(p-center[:3]-out*center[3]*1.24,axis=1)-.059*(n@out)
            k = np.argmin(pick)
            d = p-p[k]
            width = norm(np.cross(UP,n[k]))
            rise = np.cross(n[k],width)
            rad = np.clip(center[3]*.4,.046,.09)
            rho = np.sqrt(((d@rise)/1.44)**2+(d@width)**2+(d@n[k])**2)/rad
            core = np.exp(-2.2*rho*rho)
            relief += rad*(.31*np.exp(-((rho-.91)*2.75)**2)-.33*core)
            scar += core
    # Do not push both faces of a narrow cleft through each other. In regions
    # with rapidly turning normals, relax the envelope instead of raising it.
    ease = ramp((np.linalg.norm(adj@n/mass,axis=1)-.68)*4.)*ramp((z+.16)*6.)
    p += n*(relief*ease)[:,None]
    for _ in range(7):
        fn = mesh.unit(face_vectors())
        n = mesh.unit(mesh.accum(len(p),tri,fn))
        opposed = np.sum(fn*n[tri].mean(axis=1),axis=1)<.06
        if not opposed.any():
            break
        fix = np.unique(tri[opposed])
        p[fix] += .49*((adj[fix]@p)/mass[fix]-p[fix])
    n = mesh.unit(mesh.accum(len(p),tri,mesh.unit(face_vectors())))
    # Short ambient probes darken the tight seams where several ropes join.
    exposure = np.zeros(len(p))
    for length in (.045,.105,.23):
        for axis in (LEE,-LEE,UP,-UP,np.array([0,1,0]),np.array([0,-1,0])):
            ray = mesh.unit(n+axis*.93)
            q = ((p+ray*length-corner)/pitch).T
            distance = map_coordinates(field,q,order=1,mode='constant',cval=length)
            exposure += ramp(distance/length*1.41)/18.
    root = ramp(.89-1.6*z)
    age = .51+.24*np.sin(7*x+1.74*z)+.20*np.cos(6*y+z)+.05*fibre
    tint = [.141,.124,.104]+age[:,None]*[.066,.084,.093]
    tint *= ((.35+.69*exposure)*(1.-.39*root)*(1.-.21*splits-.58*scar))[:,None]
    tint *= np.array([[.97,.985,1.04],[1.05,1.,.945],[.88,.925,.94],[1.,1.,.974]])[index]
    wood.timber(p,tri,tint,n)


class Grove:
    def __init__(self, index):
        self.index = index
        self.mid = index >= 4
        self.r = np.random.default_rng(4130+267*index)
        self.wood, self.leaf = Surface(), Surface()
        self.buds = []
        self.chains = [] if not self.mid else None
        self.drift = (.14, .43, .22, .09, .27, .33)[index]
        self.ochre = (.13, .32, .03, .19, .29, .08)[index]

    def tube(self, path, radii, sides, fluting=0., dead=0., close=False):
        """Rotation-minimising rings, with wandering deep furrows and longitudinal grain."""
        u = self.r.uniform
        count = len(path)
        flow = mesh.unit(np.gradient(path, axis=0))
        # Smooth the frame at short bends but retain the angled centreline.
        if count>6:
            flow[1:-1] = mesh.unit(.5*flow[1:-1]+.25*(flow[:-2]+flow[2:]))
        x = np.empty_like(flow)
        axis = np.eye(3)[np.argmin(abs(flow[0]))]
        for k,d in enumerate(flow):
            axis = axis-d*axis.dot(d)
            x[k] = axis = norm(axis)
        y = np.cross(flow,x)
        s = np.r_[0., np.linalg.norm(np.diff(path,axis=0),axis=1).cumsum()][:,None]
        t = s/s[-1]
        theta = np.linspace(0., TAU, sides+1)[None,:]
        a,b,h,g = u(0, TAU, 4)
        phi = theta + .26*np.sin(3*t+a) + t*u(-.49,.49)
        radial = np.cos(phi)[:,:,None]*x[:,None,:]+np.sin(phi)[:,:,None]*y[:,None,:]
        rel = 1.+.054*np.cos(2*phi+g)+.043*np.sin(12*t+b)
        if fluting:
            warp = phi + .19*np.sin(phi*2+2*t+h) + .13*np.sin(7*t+phi+b) + .18*np.cos(4*t+g)
            ridges = .16*np.cos(warp*3+b+t*1.6)+.102*np.sin(warp*5+a-t*2.)
            ridges += .062*np.sin(7*warp+g+5*t)+.04*np.cos(9*warp+8*t+a)
            folds = (.5+.5*np.cos(6*warp+1.67*np.sin(3*warp+5*t)+h))**4
            rel += fluting*(ridges-.21*folds+.032*np.sin(23*t+phi*3+g))*(1.-.56*t*t)
        if self.chains is not None:
            main = sides>=16
            core = .91 if main else 1.
            self.chains.append(np.c_[path,np.maximum(.036,core*radii*(1.+.037*np.cos(15*t[:,0]+a)))])
            if main:
                # Raised bundles wind down from the fork. Vary their width, throw
                # and run independently to create linked and disappearing folds.
                num = 10 if sides>=36 else 7
                for idx in range(num):
                    beta = TAU*idx/num+a
                    angle = beta+.27*np.sin(t*5+g)+.12*np.cos(t*9+beta)+.55*t*np.sin(h)
                    vec = x*np.cos(angle)+y*np.sin(angle)
                    wave = np.cos(t*6+idx*.86+b)
                    lift = .86+.12*wave+.105*np.sin(beta*3.1+g)
                    line = path+vec*(radii[:,None]*lift*(1.-t**4))
                    radius = radii*(.321+.092*np.sin(3*t[:,0]+idx*1.62))
                    self.chains.append(np.c_[line,radius])
            return radial
        p = path[:,None,:] + (radii[:,None]*rel)[:,:,None]*radial
        if dead and close:
            # Uneven torn ends; fibres break across the old shoot on a bias.
            nick = (.51*np.cos(theta+a)+.23*np.sin(3.*theta+b)+.12*np.cos(5.*theta+g))
            p[-1] += (nick.T*radii[-1])*flow[-1]
        index = mesh.grid(count,sides+1)[:,::-1]
        tri = (index//(sides+1))*sides+index%(sides+1)%sides
        across = np.roll(p[:,:-1],-1,axis=1)-np.roll(p[:,:-1],1,axis=1)
        deriv = np.cross(across,np.gradient(p[:,:-1],axis=0))
        n = mesh.unit(deriv.reshape(-1,3)).reshape(deriv.shape)
        exposure = ramp(.8+(rel-1.)*1.1+.05*np.sin(phi*2+t*10+h))
        root = ramp((.56-p[:,:,2])*1.9)
        level = u(.79,1.04)*(.74+.26*exposure)*(1.-root*.34)
        silvery = np.array([.193,.185,.166])
        umber = np.array([.128,.104,.081])
        tint = umber+(silvery-umber)*u(.27,1.1)
        tint = tint*(1.-dead)+np.array([.31,.298,.26])*dead
        self.wood.timber(p[:,:-1],tri,level[:,:-1,None]*tint,n)
        if close:
            tip = np.vstack((p[-1,:-1],path[-1]+flow[-1]*radii[-1]*.19))
            j = np.arange(sides)
            face = np.stack((j, (j+1)%sides, np.full(sides,sides)),axis=1)
            shade = np.tile([.195,.145,.093],(sides+1,1))
            if dead:
                shade[:-1] *= (1.14+.24*nick[0,:-1,None])
            shade[-1]*=.32
            self.wood.timber(tip,face,shade,np.tile(flow[-1],(sides+1,1)))
        return radial

    def roots(self, stems):
        u = self.r.uniform
        count = 6 if self.mid else 10
        for i in range(count):
            bearing = (i+u(-.35,.35))*TAU/count
            d, side = horizon(bearing), horizon(bearing+TAU/4)
            # Run a raised rib partway up the best aligned parent stem, then peel off.
            near = [a[a[:,2]<.7] for a in stems if a[0,2]<.05]
            parent = max(near,key=lambda q:q[-1,:3]@d)
            joint = parent[-1,:3]
            rad = parent[-1,3]*u(.42,.82)
            foot = parent[np.argmin(abs(parent[:,2])),:3].copy();foot[2]=0.
            run = u(.56,1.19)
            ring = [joint+d*rad*.64, (foot+joint)*.5+d*rad*1.51,
                    foot+d*run*.34+UP*.088+side*u(-.06,.06),
                    foot+d*run*.63+UP*u(-.025,.072)+side*u(-.09,.09),
                    foot+d*run*.86-UP*u(.01,.079)+side*u(-.14,.14),
                    foot+d*run-UP*.24+side*u(-.12,.12)]
            line = curve(np.array(ring), 6 if self.mid else 17)
            rad0 = np.interp(np.linspace(0.,1.,len(line)),[0.,.26,.45,.74,1.],[.96,1.22,.85,.39,.16])*rad
            self.tube(line,rad0,6 if self.mid else 12,.48)
            if not self.mid:
                spur = line[8]+d*u(.14,.32)+side*u(-.32,.32)
                spur[2] = .014
                end = spur+side*u(-.17,.17)+.29*d-.25*UP
                tap = curve(np.array([line[7],spur,end]),8)
                self.tube(tap,np.linspace(rad*.41,.012,8),7,.28)

    def ribs(self, stem, radial, count):
        # Aerial roots follow, part from and re-enter a parent; let some bridge a split.
        u = self.r.uniform
        for i in range(count):
            bottom = self.r.integers(1,max(2,len(stem)//4))
            top = self.r.integers(len(stem)//2, len(stem)-1)
            s = np.linspace(0.,1.,top-bottom)
            a = (i+u(-.25,.25))*TAU/count+s*u(-1.35,1.35)+.17*np.sin(s*9+i)
            piece = stem[bottom:top]
            q = radial[bottom:top]
            vec = q[:,0]*np.cos(a)[:,None]+q[:,(q.shape[1]-1)//4]*np.sin(a)[:,None]
            lift = .54+.71*np.sin(np.pi*s)**.57+u(.14,.55)*np.sin(5.3*s+i)*np.sin(np.pi*s)
            line = piece[:,:3]+vec*(piece[:,3]*lift)[:,None]
            thick = piece[:,3]*u(.172,.372)*(.74+.3*np.sin(s*np.pi)+.112*np.sin(s*12+i))
            self.tube(line,thick,9,.21)

    def structure(self):
        stems = []
        for i,coords in enumerate(SCAFFOLDS[self.index%4]):
            skeleton = np.array(coords)
            count = len(coords)*(1 if self.mid else 4)
            stem = curve(skeleton,count)
            stems.append(stem)
            sides = 7 if self.mid else (36 if i==0 else 24 if i<3 else 16)
            radial = self.tube(stem[:,:3],stem[:,3],sides, .24 if self.mid else (1. if i==0 else .7),close=True)
            if not self.mid and i<3:
                self.ribs(stem,radial,(7 if self.index==0 else 4) if not i else 2)
        self.roots(stems)
        if self.index==0:
            # Root prop beneath the elbow, with a second strut tying it to the old bole.
            for path,r in [([[-.89,-.2,1.94],[-.99,-.21,1.78],[-.987,-.19,1.41],
                         [-1.04,-.136,1.03],[-1.01,-.15,.84],[-.966,-.18,.59],
                         [-.965,-.25,.25],[-1.06,-.31,-.21]],.066),
                        ([[-.2,-.2,1.36],[-.39,-.25,.96],[-.61,-.19,.67],
                          [-.84,-.13,.55],[-.96,-.18,.33]],.051),
                        ([[-.82,-.26,1.92],[-.889,-.18,1.78],[-.91,-.16,1.43],
                          [-1.03,-.12,.94]],.038),
                        ([[.32,-.24,2.05],[.16,-.37,1.72],[-.16,-.35,1.19],[-.11,-.23,.84]],.058)]:
                cord=curve(np.array(path),22)
                self.tube(cord,r*(1.07+.35*np.cos(np.linspace(0,TAU,22))),14,.49)
        if not self.mid:
            fuse(self.wood,self.chains,self.index)
            self.chains = None
        for i,stem in enumerate(stems):
            self.scaffold(stem,i)

    def shoot(self, anchor, direction, length, radius, end, order, age=0.):
        u = self.r.uniform
        steps = ((5,4,3,2) if self.mid else (9,6,4,3))[order]
        sides = ((6,4,3,3) if self.mid else (9,6,4,3))[order]
        d = norm(direction)
        q = np.linspace(0.,1.,steps+1)
        # Two doglegs in different planes, interrupted by small knuckles.
        turn = u(-.45,.31)*UP + horizon(u(0,TAU))*u(.18,.53)
        jog = horizon(u(0,TAU))*.27 + UP*u(-.31,.31)
        f = q[:-1,None]
        heading = d+np.cos(f*np.pi)*turn+np.sin(2*np.pi*f+u(0,TAU))*jog
        heading += self.r.normal(0.,.17,(steps,3))
        # Avoid reversals where two short internodes meet at the thick collar.
        heading += np.maximum(.38-heading@d,0.)[:,None]*d
        if age<.5:
            heading[:,2] += np.clip((2.72-anchor[2])*.86,0.,.62)
        stride = u(.67,1.35,steps)
        step = mesh.unit(heading)*(length*stride/stride.sum())[:,None]
        line = np.vstack((anchor,anchor+np.cumsum(step,axis=0)))
        radii = end+(radius-end)*(1.-q)**.86
        radii *= 1.+.21*np.exp(-q*13)+.074*np.sin(q*15+u(0,TAU))
        self.tube(line,radii,sides,(.42,.19,0.,0.)[order],age,close=True)
        return line

    def dry(self, pivot, d, length, radius):
        u = self.r.uniform
        snag = self.shoot(pivot,d,length,radius,radius*u(.11,.38),1,.83)
        if self.mid:
            return
        for i in range(self.r.integers(2,5)):
            k = self.r.integers(2,len(snag))
            v = norm(snag[k]-snag[k-1])
            v += horizon(u(0,TAU))*u(.59,1.6)+UP*u(-.72,1.12)
            spur = self.shoot(snag[k],v,length*u(.19,.62),radius*.29,.0018,2,.95)
            for j in range(self.r.integers(1,4)):
                origin = spur[self.r.integers(2,len(spur))]
                self.shoot(origin,norm(v)+horizon(u(0,TAU))*1.36+UP*u(-.6,.72),
                           length*u(.11,.29),radius*.115,.0012,3,.94)

    def scaffold(self, stem, index):
        u = self.r.uniform
        # First take a continuation of each stem, then high side shoots.
        highest = len(stem)-1
        low = min(highest-1,max(2,int(np.searchsorted(stem[:,2],2.08)),highest//4))
        sites = (highest,(highest+low)//2,low)
        angle = np.arctan2(stem[-1,1],stem[-1,0])
        parity = self.r.choice([-1,1])
        for j,k in enumerate(sites):
            node = stem[k,:3]
            forward = norm(node-stem[k-1,:3])
            side = horizon(angle+parity*(0.,1.24,-1.47)[j]+u(-.46,.46))
            d = forward*(.96 if not j else .28)+side*.84+LEE*self.drift+UP*u(.18,.85)
            length = u(.97,1.54) if not j else u(.66,1.34)
            radius = min(stem[k,3]*(.98 if not j else .59),.075)
            line = self.shoot(node,d,length,radius,.022,0)
            self.crown(line, angle, parity, j)
        for j in range(1 if self.mid else 3):
            k = self.r.integers(max(1,low-2),highest+1)
            d = horizon(angle+u(-2.2,2.2))+UP*u(-.14,1.15)
            self.dry(stem[k,:3],d,u(.3,1.03),min(.036,stem[k,3]*.27))
        if not self.mid:
            for j in range(2):
                k = self.r.integers(max(2,low//2),low+1)
                radius = stem[k,3]*u(.13,.31)
                d = horizon(u(0,TAU))+UP*u(-.28,1.33)
                self.shoot(stem[k,:3],d,stem[k,3]*u(1.48,2.61),radius,radius*u(.19,.69),1,.42)

    def crown(self, line, angle, parity, tier):
        u = self.r.uniform
        count = 4 if self.mid else self.r.integers(3,6)
        weather = u(-.105,.14)+self.ochre
        for i,k in enumerate(np.linspace(len(line)-1,2,count).round().astype(int)):
            forward = norm(line[k]-line[k-1])
            fan = angle+parity*i*2.39+u(-.66,.66)
            v = forward*(1.12 if not i else .45)+horizon(fan)+LEE*self.drift
            v += UP*u(-.52,.83)
            length = u(.44,.94)*(1.-.041*i)
            limb = self.shoot(line[k],v,length,.023+i*.002,.007,1)
            if not self.mid and self.r.random()<.54:
                self.dry(limb[2],v-UP*.39,u(.17,.48),.009)
            count2 = 3 if self.mid else self.r.integers(3,6)
            for b,n in enumerate(np.linspace(len(limb)-1,2,count2).round().astype(int)):
                az = fan + (-1)**b*u(.5,1.84)
                outward = norm(limb[n]-limb[n-1])*(1.09 if not b else .46)
                outward += horizon(az)+UP*u(-.58,.85)+LEE*self.drift
                if limb[n,2]<2.62:
                    outward[2]=max(outward[2],.28)
                leader = self.shoot(limb[n],outward,u(.27,.65),.010,.0038,2)
                # Some entire terminals have died back, even inside active whorls.
                if self.r.random()<.138+tier*.038:
                    continue
                if self.mid:
                    for idx in (1,2,3):
                        self.buds.append((leader[idx],norm(leader[idx]-leader[idx-1]),weather,3))
                else:
                    for j in range(self.r.integers(2,5)):
                        at = len(leader)-1-j
                        d = norm(leader[at]-leader[at-1])*(1.12 if not j else .49)
                        d += horizon(az+2.42*j+u(-.75,.75))+LEE*self.drift+UP*u(-.43,1.02)
                        twig = self.shoot(leader[at],d,u(.17,.395),.0042,.0014,3)
                        self.buds.append((twig[-1],norm(twig[-1]-twig[-2]),weather,self.r.integers(2,5)))
                        if self.r.random()>.3:
                            self.buds.append((twig[1],norm(twig[1]-twig[0]),weather,1))

    def dieback(self):
        # Salt-burnt leaders project out of the living pads. Pairs of asymmetric
        # side shoots run out into grey, hair-fine terminals rather than a fan.
        if self.mid:
            return
        tips = np.array([p for p,d,w,count in self.buds if count>1])
        u = self.r.uniform
        for i in range(8):
            az = (i+u(-.46,.46))*TAU/8
            sweep = norm(horizon(az)+UP*u(.13,1.42))
            k = np.argmax(tips@sweep+self.r.normal(0.,.094,len(tips)))
            ray = self.shoot(tips[k],sweep+LEE*self.drift,u(.39,.73),.0063,.0017,2,.95)
            sign = (-1)**i
            for j in (1,2,3,4):
                d = horizon(az+sign*(-1)**j*u(.68,1.57))+UP*u(-.51,1.03)
                node = self.shoot(ray[j],d+sweep*.32,u(.12,.33),.0033,.001,3,.92)
                if j<4:
                    self.shoot(node[1],norm(d)+UP*u(-1.4,1.4)+sweep,u(.075,.21),.0017,.00081,3,.88)

    def sprays(self):
        """Curved shoots with a common, pinned midrib and non-planar side leaflets."""
        u = self.r.uniform
        anchors, vectors, ages = [], [], []
        for p,d,weather,num in self.buds:
            if p[2]<2.15:
                continue
            phi = np.arctan2(d[1],d[0])+u(-.43,.43)
            for j in range(num):
                a = phi + j*2.4+u(-.64,.64)
                direction = d*(.85 if not j else .21)+horizon(a)+LEE*self.drift*.56
                direction[2] += u(-.88,.96)
                if p[2]<2.71:
                    direction[2] = max(direction[2],.29)
                anchors.append(p);vectors.append(norm(direction));ages.append(weather)
        count = len(anchors)
        origin = np.array(anchors)
        d = np.array(vectors)
        twist = u(-1.22,1.22,(count,1))
        flat = mesh.unit(np.cross(UP,d))
        axes = flat*np.cos(twist)+np.cross(d,flat)*np.sin(twist)
        vert = np.cross(d,axes)
        length = u(.283,.476,(count,1))*(1.41 if self.mid else 1.)
        width = length*u(.34,.48,(count,1))
        if self.mid:
            s,l = np.meshgrid([0.,.52,1.],[-1.,1.],indexing='ij')
        else:
            stations = [0.,.34,.69,1.] if self.index==2 else [0.,.29,.58,.82,1.]
            s,l = np.meshgrid(stations,[-1.,0.,1.],indexing='ij')
        S,L = s.ravel(),l.ravel()
        cross = width*L*(.84+.16*np.sin(np.pi*S))
        curl = length*(u(.046,.18,(count,1))*np.sin(S*np.pi)-u(.015,.254,(count,1))*S**2)
        curl += abs(cross)*u(-.32,.49,(count,1))+cross*(S-.5)*u(-.81,.81,(count,1))
        # No centre vertex on the cheap shoots: the two base corners must
        # straddle the bud exactly, even for an extreme transverse curl.
        if self.mid:
            curl[:,S==0.] = 0.
        def along(x,vec):
            return x[:,:,None]*vec[:,None,:]
        pos = origin[:,None,:]+along(length*S,d)+along(cross,axes)+along(curl,vert)
        pos[:,:,2] -= length*S**2*u(.01,.173,(count,1))
        pos[:,:,2] = np.maximum(2.01, pos[:,:,2])
        # Dense shoots get softer normals, while retaining the actual transverse fold.
        face = mesh.grid(*s.shape)
        px = pos.reshape(count,*s.shape,3)
        n = np.cross(np.gradient(px,axis=1),np.gradient(px,axis=2))
        n = mesh.unit(n.reshape(-1,3)).reshape(pos.shape)
        n += .29*UP+.16*d[:,None,:]
        tile = self.r.integers(0,16,(count,1))
        uv = np.stack(((.5+.49*L+tile%4)*.25,(.989-.979*S+tile//4)*.25),axis=2)
        # Neighbours, not just absolute height, determine exposure in the crown.
        shade = cKDTree(origin).query_ball_point(origin,.47,return_length=True)
        exposure = .49+.51*np.exp(-shade/56.)
        age = ramp(np.array(ages)+self.r.normal(0.,.13,count))
        light = u(.6,.95,(count,1))*(.77+.23*S)
        c = np.stack((light,exposure[:,None]+.07*S,age[:,None]+.03*S,S**1.49+tile*0.),axis=2)
        aux = np.stack((S+0*tile,L+0*tile),axis=2)
        # Whole wave fronts have lost their last flush: remove contiguous groups
        # of shoots on the windward face, keeping their supporting twig fans.
        x,y,z = origin.T
        salt = (.43*np.sin(2.72*x+1.12*z+1.72*self.index)+.35*np.cos(2.61*y-1.6*x+z*2.35)
                +.3*np.sin(4.3*z+3.1*y+1.81*self.index)-.074*x)
        limit = (.445,.443,.59,.35,.68,.432)[self.index]
        burn = ramp((salt-limit+.37)*2.65)
        c[:,:,2] += .35*burn[:,None]
        c[:,:,0] *= 1.+.081*burn[:,None]
        keep = salt<limit
        tri = (face[None,:,:]+np.arange(keep.sum())[:,None,None]*s.size).reshape(-1,3)
        self.leaf.add(pos[keep],tri,uv[keep],c[keep],aux[keep],n[keep])

    def emit(self, lib):
        self.structure()
        self.sprays()
        self.dieback()
        self.wood.save(lib,'Wood',self.index)
        self.leaf.save(lib,'Leaf',self.index)

def noise(r, n):
    """Periodic bicubic lattice with independent grain length and width."""
    y,x = np.mgrid[:n,:n].astype('f')/n
    def band(w,h=None):
        h = h or w
        dots = r.standard_normal((h,w),dtype='f')
        return map_coordinates(dots,[y*h,x*w],order=3,mode='grid-wrap')
    return band


def save(d,name,data):
    Image.fromarray((255*ramp(data)+.5).astype('uint8')).save(d/(name+'.png'),compress_level=4)


def cortex(lib):
    # RG tangent-space relief, B value, A pale islands of scale lichen.
    r = np.random.default_rng(4118)
    n = 1024
    band = noise(r,n)
    y,x = np.mgrid[:n,:n].astype('f')
    growth = band(6,4)+.44*band(14,7)+.21*band(41,23)
    cloud = band(7)+.62*band(18)+.42*band(41)+.31*band(89)
    granule = band(221,173)*.67+band(537)*.51+.27*band(907)
    patina = cloud*.65+band(45)*.38+.24*granule
    lichen = ramp(3.2*(patina-.92))
    edge = np.exp(-((patina-.97)*7.4)**2)
    wander = growth*6.3+cloud*1.41+band(141)*.48+.31*granule
    def streaks(w,h):
        return map_coordinates(band(w,h),[y,x+wander],order=1,mode='grid-wrap')
    fibre = streaks(93,18)+.47*streaks(267,58)+.31*streaks(521,86)
    splits = ramp(-streaks(72,10)-.65)**2
    fissure = ramp(-streaks(210,24)-.88)*ramp(.64-.51*cloud)
    # Rare long cracks have raised lips, almost black cores, and hairline forks.
    plane = streaks(21,5)+.154*streaks(63,19)+.054*granule
    split = np.exp(-(plane*6.4)**2)*ramp(.46-cloud*.89)
    lip = np.exp(-((abs(plane)-.26)*7.1)**2)*ramp(.51-cloud)
    scale = band(114,156)+.53*band(244)
    flake = ramp(scale*1.8-1.6)
    scar = ramp(2.15*band(32,144)-3.55)
    relief = .87*growth+.32*cloud+.36*fibre+.18*granule+.29*lichen
    relief += .37*flake-1.26*splits-.6*fissure+.29*scar-1.1*split+.46*lip
    dy = (np.roll(relief,-1,0)-np.roll(relief,1,0))*.5
    dx = (np.roll(relief,-1,1)-np.roll(relief,1,1))*.5
    value = .493+.062*cloud+.036*fibre+.049*granule-.23*splits-.165*fissure
    value += .054*growth+.132*flake-.118*edge+.097*scar-.317*split+.097*lip
    save(lib.d,'T_CopseRind',np.stack((.5-dx*.46,.5-dy*.48,value,lichen),axis=2))
    lib.texture('T_CopseRind','data')


def sprig(r,n,style):
    """One short woody panicle. Stems and laminae share exact petiole positions."""
    u = r.uniform
    twig = Image.new('L',(n,n))
    draw = ImageDraw.Draw(twig)
    def rod(p,q,width):
        draw.line(tuple(np.rint(np.r_[p,q]*n).astype(int)),fill=255,width=width)
    leaves = []
    nodes = np.linspace(.996,.215,9)
    path = np.column_stack((.5+np.sin(np.linspace(0.,np.pi*1.21,9))*u(-.109,.112),nodes))
    for i,(p,q) in enumerate(zip(path,path[1:])):
        rod(p,q,round(6-i*.48))
    broad = u(.172,.321)
    def bud(p,side,angle,size):
        vec = np.array([side*np.cos(angle),-np.sin(angle)])
        # Shorten the whole petiole-blade unit near the border rather than clipping.
        perp = np.array([-vec[1],vec[0]])
        hull = np.array([vec*1.02,vec*.55+perp*broad*1.18,vec*.55-perp*broad*1.18])
        allowed = np.where(hull>0,.96-p,p-.04)/np.maximum(abs(hull),.001)
        size = min(size,allowed.min())
        if size<.075:
            return
        foot = p+vec*(size*.098)
        rod(p,foot+vec*.019,3)
        leaves.append((foot,vec,size*.89,broad*u(.79,1.15)))
    sign = r.choice([-1,1])
    for i,p in enumerate(path[1:-1]):
        side = sign*(-1)**i
        if i in (0,1,3,4) and r.random()>.12:
            extent = u(.174,.283)
            q = p+np.array([side*extent,-u(.106,.219)])
            knee = p*.44+q*.56+u(-.03,.03,2)
            rod(p,knee,4); rod(knee,q,3)
            bud(knee,side,u(-.58,.04),u(.186,.28))
            bud(knee,side,u(1.05,1.73),u(.15,.256))
            bud(q,side,u(.16,1.02),u(.201,.31))
            if r.random()>.3:
                bud(q,side,u(1.22,1.97),u(.146,.246))
        else:
            bud(p,side,u(-.07,1.09),u(.215,.36))
        if r.random()<.54:
            bud(p,-side,u(-.29,1.13),u(.158,.265))
    bud(path[-1],1,u(1.12,2.1),.213)
    bud(path[-1],-1,u(.38,.93),.245)
    alpha = np.asarray(twig).copy()>0
    rgb = np.zeros((n,n,3),'f')
    rgb[alpha] = [.379,.319,.208]
    nm = np.zeros((n,n,3),'f'); nm[:]=[.5,.5,.5]
    band = noise(r,n)
    pore = band(67)*.79+band(207)*.52+band(419)*.43
    pool = band(21)+.52*pore
    r.shuffle(leaves)
    for i,(base,vec,size,w) in enumerate(leaves):
        v = np.array([-vec[1],vec[0]])
        low = np.maximum(0,np.floor((base+np.minimum(vec*size,0)-size*w*1.61)*n).astype(int))
        high = np.minimum(n,np.ceil((base+np.maximum(vec*size,0)+size*w*1.61)*n).astype(int))
        rect = np.s_[low[1]:high[1],low[0]:high[0]]
        y,x = np.mgrid[rect].astype('f')
        x = (x/n-base[0])/size; y = (y/n-base[1])/size
        s = x*vec[0]+y*vec[1]
        bend = u(-.129,.129)
        q = (x*v[0]+y*v[1]-bend*np.sin(np.pi*s))/w
        grit = pore[rect]; water = pool[rect]
        edge = np.sin(np.pi*ramp(s))**u(.49,1.02)*(1.+u(-.66,.47)*(s-.51))
        edge *= 1.+.016*grit+.035*np.sin(s*22+q*7.)+.083*np.sin(7*s+q*2.+i)
        edge -= u(0.,.23)*np.exp(-((s-u(.17,.85))*18)**2)*ramp(q*4.)
        visible = (abs(q)<edge)&(s>0.)&(s<1.)
        tip = np.abs(q)
        main = np.exp(-(q*27)**2)*(1.-s*.47)
        side = (s-.212*tip-.051*tip**2+.005*grit+.023*np.sign(q))*u(6.,9.)*np.pi
        vein = np.exp(-(np.sin(side)*5.1)**2)*ramp(1.-tip)
        lip = np.exp(-((tip-edge)*31.)**2)
        spot = ramp((water-1.67)*2.71)*ramp(tip+.31)
        light = .81+.143*s+.042*grit+.046*water+.109*vein+.237*main+.132*lip
        light += q*u(-.21,.21)+.054*np.cos(side*2)-.154*spot
        colour = np.array([.31,.45,.194])*u(.79,1.17)
        colour *= [u(.78,1.15),u(.91,1.08),u(.78,1.19)]
        if r.random()<(.185 if style==3 else .047):
            colour = np.array([.54,.386,.168])*u(.68,1.17)
        colour_field = light[:,:,None]*colour+[.132,.092,.008]*(main+.42*vein+.47*spot)[:,:,None]
        rgb[rect][visible]=colour_field[visible]
        ridge = (main+.62*vein+.53*lip+.13*grit+.36*water)*.157
        dy,dx = np.gradient(ridge)
        slope = .197*np.tanh(q*19.)-.146*q+u(-.13,.13)
        longitudinal = .33*(s-.37)+u(-.09,.09)
        nm[rect][visible] = np.stack((.5+.5*(v[0]*slope+vec[0]*longitudinal-dx),
                                     .5+.5*(v[1]*slope+vec[1]*longitudinal-dy),
                                     .74+.21*main-.36*spot),axis=2)[visible]
        alpha[rect] |= visible
    # Extend pigment into transparent texels to avoid a dark fringe at distance.
    iy,ix = distance_transform_edt(~alpha,return_distances=False,return_indices=True)
    return np.dstack((rgb[iy,ix],alpha)), nm[iy,ix]


def foliage(lib):
    r = np.random.default_rng(7275)
    n = 512
    color = np.empty((n*4,n*4,4),'f')
    relief = np.empty((n*4,n*4,3),'f')
    for i in range(16):
        x = i%4*n; y = i//4*n
        tile = np.s_[y:y+n,x:x+n]
        color[tile],relief[tile] = sprig(r,n,i%4)
    save(lib.d,'T_CopseSpray',color)
    save(lib.d,'T_CopseFold',relief)
    lib.texture('T_CopseSpray','leaves')
    lib.texture('T_CopseFold','data')


RIND = """
float3 w=float3(Groove.y,1.-Groove.y-Top,Top);
float4 grain=Texture2DSample(Rind,RindSampler,float2(Groove.x*1.58,TUV.y*1.13))*w.x;
grain+=Texture2DSample(Rind,RindSampler,TUV*float2(1.47,1.14)+float2(.26,.65))*w.y;
grain+=Texture2DSample(Rind,RindSampler,float2(TUV.x,Groove.x)*1.51)*w.z;
float root=saturate(.91-TUV.y*1.81);
float4 wash=Texture2DSample(Rind,RindSampler,P.xy*.00061+P.z*.0019);
float3 stain=lerp(float3(.293,.228,.201),float3(.91,.892,.838),smoothstep(.26,.69,wash.b+.17*cos(.00172*P.x-.0036*P.y)));
float3 pigment=Tint*(.19+1.26*grain.b)*stain;
pigment=lerp(pigment,float3(.214,.201,.154)*(.41+grain.b),grain.a*.52);
pigment*=lerp(float3(1.,1.,1.),float3(.61,.53,.42),root);
Nrm=normalize(float3((grain.rg-.5)*1.76,1.));
Rough=.812+.088*grain.a;
Spec=.203;
Cavity=clamp(.52+.70*grain.b,.19,1.);
return pigment;
"""

SPRAY = """
float4 sprig=Texture2DSample(Spray,SpraySampler,TUV);
float3 blade=Texture2DSample(Folds,FoldsSampler,TUV).rgb;
float sun=.5+.24*sin(P.x*.019+P.y*.016)+.22*sin(P.z*.012-P.y*.018);
float3 tone=lerp(float3(.82,.93,.91),float3(1.64,.82,.59),Tint.b);
float3 c=sprig.rgb*tone*(.42+.85*Tint.r)*(.49+.59*Tint.g)*(.86+.29*sun);
Cover=sprig.a;
Nrm=normalize(float3((blade.rg-.5)*1.94,1.));
LightThrough=c*float3(.68,.84,.42)*(.55+.55*blade.b);
Cavity=.43+.53*Tint.g;
Rough=.66-.183*blade.b+.096*Tint.b;
Spec=.237;
return c;
"""


def materials(lib):
    rind = block('Fig / folded cortex and lichen',RIND,'Albedo Nrm Rough Spec Cavity',
                 TUV='UV', Groove='UV1', Tint='Vertex', Top='Alpha', Rind='T_CopseRind', P='Original')
    lib.material('M_CopseWood',rind,instance=True)
    leaf = block('Dry woodland / flush and leaf turn',SPRAY,'Albedo Nrm LightThrough Cavity Rough Spec Cover',
                 TUV='UV', Tint='Vertex', Spray='T_CopseSpray', Folds='T_CopseFold', P='Original')
    wind = block('Flex from the petiole',shader('gust'),'Bend',P='Original',Windage='Alpha',
                 TimeSec='Time',Flex='S:2.33')
    lib.material('M_CopseLeaf',leaf,wind,kind='leaves',mask=True,double=True,instance=True)


def build(lib):
    cortex(lib)
    foliage(lib)
    materials(lib)
    for index in range(6):
        Grove(index).emit(lib)


if __name__=='__main__':
    library = Assets(sys.argv[1])
    build(library)
    library.commit()
