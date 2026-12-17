"""Procedural Le Morne wrack library. Model in mm; export metres, linear colour."""
import argparse
from pathlib import Path
import numpy as np
from numpy import pi, cos, sin
from scipy.ndimage import maximum_filter

Z = np.array([0.,0.,1.])
TAU = 2*pi


def unit(v):
    return v / np.maximum(1e-14,np.linalg.norm(v,axis=-1,keepdims=True))


def pigment(s):
    return (np.frombuffer(bytes.fromhex(s),np.uint8)/255.)**2.2


def mix(a,b,x):
    return a+(b-a)*np.asarray(x)[...,None]


def faces(h,w):
    i = np.arange(h*w).reshape(h,w)[:-1,:-1].ravel()
    return (i[:,None,None]+np.array([[0,1,w],[1,w+1,w]])).reshape(-1,3)


def normals(p,t):
    a,b,c = p[t].transpose(1,0,2)
    f = unit(np.cross(b-a,c-a))
    n = np.zeros_like(p)
    for i in t.T:
        np.add.at(n,i,f)
    return unit(n),f


def shade(p,n):
    # Vertex visibility, sampled over the sphere; no key-light direction baked.
    extent = np.ptp(p,axis=0).max()
    bias = max(.16,extent/142)
    total = np.zeros(len(p))
    occ = total.copy()
    for i,z in enumerate(np.linspace(-.94,.94,16)):
        a = i*2.39996323
        k = np.sqrt(1-z*z)
        axis = np.array([k*cos(a),k*sin(a),z])
        u = np.array([-sin(a),cos(a),0])
        x,y = np.rint(p@np.stack([u,np.cross(axis,u)]).T * (210/extent)).astype(int).T
        x -= x.min(); y -= y.min()
        depth = p@axis
        buf = np.full((x.max()+1,y.max()+1),-np.inf)
        np.maximum.at(buf,(x,y),depth)
        gap = maximum_filter(buf,5)[x,y]-depth
        wt = np.maximum(0,n@axis)
        total += wt
        occ += wt*np.clip((gap-1.6*bias)/(1.8*bias),0,1)
    return (1-.57*occ/total)*(1-.19*np.exp(-p[:,2]/bias))


def settle(p,t,n):
    """Rotate a rigid piece onto a supporting hull facet under its mass centre."""
    from scipy.spatial import ConvexHull
    from scipy.spatial.transform import Rotation
    a,b,e = p[t].transpose(1,0,2)
    center = np.average((a+b+e)/3,axis=0,weights=np.linalg.norm(np.cross(b-a,e-a),axis=1))
    hull = ConvexHull(p-center)
    eq = hull.equations[hull.equations[:,2]<-.75]
    # First lower hull plane intersected by a vertical from the barycentre.
    down = eq[np.argmax(-eq[:,3]/eq[:,2]),:3]
    axis = np.cross(down,-Z)
    rot = Rotation.from_rotvec(unit(axis)*np.arcsin(np.linalg.norm(axis)))
    return rot.apply(p),rot.apply(n)


class Mesh:
    def __init__(self):
        self.parts = []
        self.offset = 0

    def add(self,p,t,uv,color,rough,n=None):
        p = p.reshape(-1,3)
        if n is None:
            n = normals(p,t)[0]
        rgb = np.broadcast_to(color, (len(p),3)) if np.ndim(color)==1 else color.reshape(-1,3)
        c = np.column_stack((rgb,np.broadcast_to(rough,len(p))))
        self.parts.append((p,t+self.offset,n.reshape(-1,3),uv.reshape(-1,2),c))
        self.offset += len(p)

    def save(self,out,name):
        p,t,n,uv,c = [np.concatenate(a) for a in zip(*self.parts)]
        if not name.startswith(('Grass','Sargassum','Needles')):
            p,n = settle(p,t,n)
        p -= (p.max(0)+p.min(0))/2
        p[:,2] -= p[:,2].min()
        c[:,:3] *= shade(p,n)[:,None]
        # Folded sheets and jagged end caps can need independent flat normals.
        f = normals(p,t)[1]
        sharp = (np.einsum('ij,ikj->ik',f,n[t]) < -.06).any(1)
        if sharp.any():
            idx = t[sharp].ravel()
            t[sharp] = len(p)+np.arange(len(idx)).reshape(-1,3)
            n = np.vstack((n,np.repeat(f[sharp],3,0)))
            p,uv,c = [np.vstack((a,a[idx])) for a in (p,uv,c)]
        active,rev = np.unique(t.ravel(), return_inverse=True)
        np.savez(out/('SM_Wrack'+name+'.npz'),p=(p[active]*.001).astype('f4'),
                 t=rev.reshape(-1,3).astype('i4'), n=n[active].astype('f4'),
                 uv=uv[active].astype('f4'), c=c[active].clip(.002,.98).astype('f4'))

    def tube(self,line,radius,sides,color,rough=.8):
        tangent = unit(np.gradient(line,axis=0))
        x = unit(np.cross(Z,tangent))
        y = np.cross(tangent,x)
        a = np.linspace(0,TAU,sides+1)
        dr = x[:,None]*cos(a)[None,:,None]+y[:,None]*sin(a)[None,:,None]
        pos = line[:,None]+dr*np.asarray(radius)[:,None,None]
        dist = np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]
        uv = np.stack(np.meshgrid(a*np.mean(radius)/50,dist/50),axis=-1)
        rgb = np.broadcast_to(color[:,None],pos.shape)
        self.add(pos,faces(*pos.shape[:2]),uv,rgb,rough,dr)
        tri = np.array([[0,i,i+1] for i in range(1,sides-1)])
        for i in (0,-1):
            self.add(pos[i,:-1],tri[:,::-1] if i==0 else tri,
                     np.column_stack([sin(a[:-1]),cos(a[:-1])])*.03,
                     color[i]*1.3,rough)


def needles(out,index):
    rng = np.random.default_rng(413+index)
    mesh = Mesh()
    u = rng.uniform
    for j in range((5,11,15,21,30)[index]):
        step = 5 if index<4 else 4
        q = np.linspace(0,1,step+1)
        a = rng.normal(0,(.35,.8,.58,1.8,.93)[index])
        x = np.array([cos(a),sin(a),0])
        y = np.cross(Z,x)
        length = u(54,158) if j==0 else u(28,154)
        radius = u(.52,.814)
        origin = rng.normal(0,[12+index*8,7+index*6,0])
        bow = sin(q*pi)*u(-.14,.14)+sin(q*TAU)*u(-.038,.038)
        # A tuft of jointed branchlets rests at multiple heights. Avoid pressed
        # tangles and retain a little space under a bent tip for self-occlusion.
        lift = radius+u(.51,2.77)*np.sin(q*pi+u(0,pi))**2+u(.23,4.59)*q**4
        line = origin+length*((q-.48)[:,None]*x+bow[:,None]*y)+lift[:,None]*Z
        line[:,2] -= line[:,2].min()-radius*.75
        base = mix(pigment('63402a'),pigment('dfad68'),u(.02,.95)**2)
        colors = base*u(.68,1.15,(step+1,1))
        colors[0] *= 1.32
        mesh.tube(line,radius*(1-.38*q**2),3,colors)
        if index<=1:
            # The close tufts carry actual tiny flared nodes. Leave the loose
            # mats at a few hundred triangles even when densely instanced.
            for k in (1,2,4):
                direction = unit(line[k+1]-line[k-1])
                pos = line[k]+np.array([-.62,.01,.37])[:,None]*direction
                collar = radius*(1-.38*q[k]**2)*np.array([1.,1.43,1.15])
                tint = colors[k]*np.array([[.46],[1.21],[.61]])
                mesh.tube(pos,collar,3,tint,.89)
    mesh.save(out,'Needles'+str(index+1))


# Branch stations: XYZ + local radius. Heights refer to the unweathered
# skeleton, not a series of independent capped cylinders.
FINGERS = [
    [[(-23,0,9,10),(-6,2,8,8),(10,-1,8,8),(16,1,10,7)],
     [(-6,2,8,7),(-1,10,11,5)]],
    [[(-39,-1,12,12),(-16,2,10,11),(1,3,10,10),(17,12,11,8),(32,13,16,6)],
     [(-5,3,10,8),(7,-11,11,8),(14,-25,8,7)],
     [(14,9,10,7),(23,8,21,5)]],
    [[(-50,3,13,14),(-29,4,14,13),(-4,-5,14,11),(22,-2,11,10),(47,5,12,9)],
     [(-26,4,14,10),(-17,20,16,9),(-3,24,17,7)],
     [(-5,-5,14,9),(3,-20,12,7)],[(17,-2,11,8),(28,-7,24,6)],
     [(34,0,12,7),(42,-9,16,6)]],
    [[(-63,4,18,19),(-42,2,16,16),(-20,-8,16,14),(1,-7,19,14),(29,0,18,13),(53,14,15,12)],
     [(-39,2,16,14),(-29,22,17,11),(-15,36,23,10),(-7,42,33,8)],
     [(-31,20,17,10),(-35,35,13,9)], [(-18,-8,16,12),(-8,-28,13,11),(9,-39,12,9)],
     [(-10,-24,14,9),(-16,-35,26,8)],[(2,-7,19,12),(15,-4,40,10),(22,7,48,8)],
     [(11,-5,33,10),(8,-12,48,7)],[(26,0,18,11),(46,-19,18,10),(62,-26,24,9)],
     [(43,-17,18,9),(52,-14,32,8)],[(40,9,16,12),(47,20,31,9)],
     [(52,14,15,10),(71,18,12,8)]],
    [[(-61,-21,20,21),(-44,-19,17,17),(-17,-12,21,17),(7,-3,19,15),(24,9,16,13),(35,38,12,12)],
     [(-40,-19,18,16),(-43,2,34,13),(-37,18,52,10),(-31,21,69,9)],
     [(-42,1,33,12),(-51,16,38,10),(-56,35,39,7)],
     [(-38,17,50,9),(-24,28,54,8)], [(-17,-12,21,14),(-17,15,22,12),(-4,39,13,12)],
     [(-15,18,21,12),(-14,32,38,9)], [(-5,-7,19,13),(14,-25,22,12),(48,-34,14,11)],
     [(14,-25,22,10),(24,-23,41,10),(35,-17,48,8)],[(32,-30,18,10),(42,-48,19,8)],
     [(16,5,17,13),(40,3,26,12),(66,12,37,8)],[(39,3,26,11),(49,19,41,9)],
     [(28,16,15,12),(24,25,32,10)],[(32,31,12,10),(48,42,16,8)]]
]


def smooth_union(a,b,width):
    return np.minimum(a,b)-.25/width*np.maximum(0,width-np.abs(a-b))**2


def digit_field(stems,spacing):
    stations = np.concatenate(stems)
    lo = (stations[:,:3]-stations[:,3:]).min(0)-7
    hi = (stations[:,:3]+stations[:,3:]).max(0)+7
    xyz = np.mgrid[tuple(slice(l,h,spacing) for l,h in zip(lo,hi))].astype('f4')
    field = np.full(xyz.shape[1:],1e3,dtype='f4')
    bores = np.full_like(field,1e3)
    for i,stem in enumerate(stems):
        part = field*0+1e3
        for a,b in zip(stem,stem[1:]):
            v = np.subtract(b[:3],a[:3])
            rel = xyz-np.reshape(a[:3],(3,1,1,1)).astype('f4')
            s = (np.einsum('i...,i->...',rel,v.astype('f4'))/(v@v)).clip(0,1)
            delta = rel-s*v.astype('f4')[:,None,None,None]
            d = np.sqrt(np.einsum('i...,i...->...',delta,delta))-a[3]-(b[3]-a[3])*s
            part = smooth_union(part,d,2.4)
        # Staggered shear fractures across the forks. Preserve some complete
        # tips, with narrower axial canals exposed at the crown.
        b = stem[-1]
        local = xyz-np.reshape(b[:3],(3,1,1,1)).astype('f4')
        direction = unit(v).astype('f4')
        axis = np.einsum('i...,i->...',local,direction)
        radial = np.sqrt(np.abs(np.einsum('i...,i...->...',local,local)-axis*axis))
        if i%3!=1:
            fracture = axis+.22*local[i%3]-.24*local[(i+2)%3]-.19*b[3]
            fracture += .49*sin(local[1]*.83+local[2]*.94)+.41*cos(local[0])
            part = -smooth_union(-part,-fracture,1.3)
        bore = np.maximum(radial-.236*b[3],-axis-.309*b[3])
        bores = np.minimum(bores,np.maximum(bore,axis-1.6*b[3]))
        field = smooth_union(field,part,3.55)
    # Oblique break at the thicker end, with an eroded rim.
    x,y,z,r = stems[0][0]
    cut = x-xyz[0]+.23*(xyz[1]-y)+.34*(xyz[2]-z)-.18*r
    cut += .34*cos(xyz[2]*1.3)+.49*sin(xyz[1]*.74+xyz[0]*.63)
    field = -smooth_union(-field,-cut,1.8)
    for u,v,scale in [(0,0,.27),(.48,.38,.15),(-.39,.51,.18),(.17,-.51,.13)]:
        tube = np.hypot(xyz[1]-y-u*r,xyz[2]-z-v*r)-r*scale
        bores = np.minimum(bores,np.maximum(tube,xyz[0]-x-r*.79))
    return -smooth_union(-field,bores,.9),bores


def massive_field(index,spacing):
    size = [31,41,64,76][index]
    x,y,z = np.mgrid[tuple([slice(-1.6*size,1.6*size,spacing)]*3)].astype('f4')/size
    d = np.full_like(x,4)
    bulbs = [
        [(0,0,0,.96,.69,.56),(.52,.23,.1,.51,.38,.38)],
        [(-.28,0,0,.68,.74,.54),(.27,.18,.16,.63,.53,.65),(.47,-.28,-.04,.45,.43,.48)],
        [(0,0,0,1.03,.82,.62),(-.49,.12,.17,.56,.47,.54),(.11,.41,.13,.61,.44,.47)],
        [(-.27,-.23,-.02,.65,.55,.61),(.27,.12,0,.73,.68,.63),(-.41,.2,.08,.54,.49,.59),
         (.08,.03,.35,.38,.51,.59),(.43,-.21,.22,.59,.42,.48),(-.62,-.21,.37,.31,.3,.38)]
    ][index]
    for i,j,k,a,b,c in bulbs:
        bulb = (np.sqrt(((x-i)/a)**2+((y-j)/b)**2+((z-k)/c)**2)-1)*min(a,b,c)
        d = smooth_union(d,bulb,.16)
    # Planar basal break; a spalled-off face and a few irregular bioerosion holes.
    for cut in [-z-.31+.09*y-.08*x, x-.81+.26*y-.33*z, -.7-x-.46*y-.42*z]:
        d = -smooth_union(-d,-cut,.065)
    rng = np.random.default_rng(921+index)
    for _ in range(5+3*index):
        i,j,k = rng.uniform([-.94,-.79,-.26],[.94,.76,.69])
        r = rng.uniform(.048,.15)
        hole = np.sqrt((x-i)**2+(y-j)**2+(z-k)**2)-r
        d = -smooth_union(-d,hole,.04)
    return d*size


def relax(p,t,rate):
    center = p[t].mean(axis=1)
    mean = np.zeros_like(p)
    for i in t.T:
        np.add.at(mean,i,center)
    return p+rate*(mean/np.bincount(t.ravel())[:,None]-p)


def projection(p,t,n,scale):
    # Independent islands at the dominant-axis boundaries, not at every edge.
    # Physical texel density in mm is more important here than atlas occupancy.
    f = normals(p,t)[1]
    soft = n[t].mean(1)
    axis = np.argmax(abs(soft),axis=1)
    grazing = np.abs(f[np.arange(len(t)),axis]) < .28
    axis[grazing] = np.abs(f[grazing]).argmax(1)
    indices,rev = np.unique((t*3+axis[:,None]).ravel(),return_inverse=True)
    src = indices//3
    coords = (indices[:,None]+[1,2])%3
    uv = np.take_along_axis(p[src],coords,axis=1)/scale
    return src,rev.reshape(-1,3),uv


def coral(out,index,branch):
    from scipy.ndimage import map_coordinates
    from skimage.measure import marching_cubes
    rng = np.random.default_rng(650+index+10*branch)
    budget = ([4700,8100,16600,35000,45500] if branch else [7100,13400,25800,39700])[index]
    spacing = ([1.5,2,2,2.5,2.5] if branch else [2.4,2.6,2.5,2.5])[index]
    for _ in range(4):
        if branch:
            field,bores = digit_field(FINGERS[index],spacing)
        else:
            field = massive_field(index,spacing)
        p,t,_,_ = marching_cubes(field,level=0,allow_degenerate=False)
        if .79*budget <= len(t) <= 1.07*budget:
            break
        spacing *= np.sqrt(len(t)/budget)
    # Remove enclosed bubbles or entirely detached flecks at erosion sites.
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    adj = coo_matrix((np.ones(t.size),(t.ravel(),np.roll(t,1,1).ravel())),shape=(len(p),len(p)))
    count,labels = connected_components(adj,directed=False)
    if count>1:
        t = t[labels[t[:,0]]==np.bincount(labels).argmax()]
        active,rev = np.unique(t.ravel(),return_inverse=True)
        p,t = p[active],rev.reshape(-1,3)
    p = p.astype(float)*spacing
    a,b,e = p[t].transpose(1,0,2)
    if np.sum(np.cross(b,e)*a) < 0:
        t = t[:,::-1]
    for _ in range(4):
        p = relax(p,t,.67)
    n,_ = normals(p,t)

    def noise(period):
        shape = np.ceil(p.max(0)/period).astype(int)+4
        return map_coordinates(rng.normal(size=shape),p.T/period+1,order=3)

    wash = noise(13)
    fine = noise(spacing*1.25)
    relief = noise(6)*(.58 if branch else 1.1)+fine*.24*spacing
    p += n*relief[:,None]
    n,_ = normals(p,t)
    lap = relax(p,t,1)-p
    cavity = np.einsum('ij,ij->i',lap,n)/spacing
    patina = (.15+.24*wash-.07*fine+.72*cavity).clip(0,.92)
    chalk = pigment(['ebdfcf','f1e8da','e8dec9','eee4d4','dbd6ca'][index])
    stain = pigment(['ac8665','91765b','886c56','948364','81765e'][index])
    rgb = mix(chalk,stain,patina)*(1-.83*cavity.clip(-.13,.53)+.035*fine)[:,None]
    rough = np.full(len(p),.86)
    if branch:
        medulla = map_coordinates(bores,p.T/spacing,order=1)<.64*spacing
        rough[medulla] = .94
        rgb[medulla] *= [.55,.49,.43]
    scale = ([47,52,43,57,51] if branch else [67,82,91,74])[index]
    src,tri,uv = projection(p,t,n,scale)
    mesh = Mesh()
    mesh.add(p[src],tri,uv,rgb[src],rough[src],n[src])
    mesh.save(out,('Finger' if branch else 'Colony')+str(index+1))


def tiles(out):
    """Linear M = reflectance multiplier, occlusion, roughness multiplier.
    N = tangent-space normal encoded DirectX (UV V follows increasing image Y).
    """
    from scipy.ndimage import gaussian_filter, map_coordinates
    from scipy.spatial import cKDTree
    from PIL import Image
    rng = np.random.default_rng(1287)
    width = 512
    v,u = np.indices((width,width)).astype(float)

    def noise(s):
        a = gaussian_filter(rng.normal(size=u.shape),s,mode='wrap')
        return a/np.std(a)

    def output(name,h,tone,ao,rough):
        # Central differences, with wrap at the texel boundary on both axes.
        du,dv = [(np.roll(h,1,i)-np.roll(h,-1,i))*.5 for i in [1,0]]
        normal = unit(np.stack([du,dv,np.ones_like(u)],axis=-1))*.5+.5
        for suffix,img in [('M',np.stack([tone,ao,rough],axis=-1)),('N',normal)]:
            target = out/f'T_Wrack{name}_{suffix}.png'
            Image.fromarray(np.rint(255*img.clip(0,1)).astype('u1')).save(target)

    grit = noise(.61)
    cloud = noise(9)
    grain = noise(1.7)
    fleck = np.clip(-grain-1.11,0,1)
    output('Salt',.21*grit+.29*grain+.39*cloud-.37*fleck,
           .91+.04*cloud+.038*grain+.037*grit-.1*fleck,
           .98-.21*fleck,.93+.05*cloud-.055*grain+.018*grit)

    # Weathered strands; intermittent long fissures follow bent shorter fibres.
    warp = 3.7*noise((35,19))+.62*noise((12,4))+.16*grit
    def fibres(s):
        return map_coordinates(noise(s),[v,u+warp],mode='grid-wrap',order=1)
    fine = fibres((16,.69))
    ray = fibres((85,2.4))
    tear = (-fibres((47,1.3))-1.22).clip(0,1.6)
    # Wider salt-eroded bands survive at an arm's length. Derive their
    # direction from the same bent grain, using a separate seed so that the
    # adjacent corallite and salt charts stay byte-identical.
    exposed = np.random.default_rng(81531)
    def band(s):
        x=gaussian_filter(exposed.normal(size=u.shape),s,mode='wrap')
        return map_coordinates(x/x.std(),[v,u+.69*warp],mode='grid-wrap',order=1)
    rayWood=band((90,6.6))
    soft=band((53,3.8))
    seam=np.clip(-soft-.82+.20*ray,0,1.43)
    saltRay=(.82+.18*np.tanh(cloud))*(.44*soft+.72*rayWood)
    h=.245*fine+.59*ray-.91*tear+.135*grit+.15*grain+1.06*saltRay-1.11*seam
    output('Fibre',h,.811+.051*fine+.073*ray-.187*tear+.022*grain+.033*cloud+.111*saltRay-.067*seam,
           .97-.254*tear-.135*seam+.013*grain,.92-.034*ray+.031*fine+.075*tear+.031*seam)

    # Approximate equiareal polyp centres on a torus, each with a worn cup,
    # irregular wall, radial septa and a sand-filled central pit.
    pixels = np.column_stack([u.ravel(),v.ravel()])
    seeds = rng.uniform(0,width,(176,2))
    for _ in range(3):
        _,idx = cKDTree(seeds,boxsize=width).query(pixels)
        offsets = (pixels-seeds[idx]+width/2)%width-width/2
        for axis in (0,1):
            seeds[:,axis] += np.bincount(idx,offsets[:,axis])/np.bincount(idx)
        seeds %= width
    query = (pixels+np.stack([1.23*noise(6)+.28*grain,1.15*noise(5)+.22*grit],axis=-1).reshape(-1,2))%width
    dist,ids = cKDTree(seeds,boxsize=width).query(query,k=2)
    d1,d2 = dist.T.reshape(2,width,width)
    idx = ids[:,0].reshape(u.shape)
    dx,dy = ((query-seeds[ids[:,0]]+width/2)%width-width/2).T.reshape(2,width,width)
    ang = np.arctan2(dy,dx)
    radii = rng.uniform(14,19,len(seeds))
    radius = radii[idx]
    r = .61*d1/radius+.39*(2*d1/(d1+d2))
    tooth = rng.choice([10,12,16],len(seeds))[idx]*ang+1.6*r+.22*grain
    septa = (.5+.5*cos(tooth))**2.67
    septa *= 1-.64*(.5+.5*cos(.5*tooth))*np.exp(-((r-.32)/.27)**2)
    wear = (.85+.21*noise(24)+.09*grain).clip(.09,1)
    pit = np.exp(-(r/.41)**2)
    wall = np.exp(-((r-.76)/.148)**2)
    rays = septa*np.exp(-((r-.51)/.32)**4)
    pores = (-.69*grit-.73*grain-1.04).clip(0,1.6)
    h = wear*(2.67*wall-6.72*pit+3.35*rays)-.97*pores+.31*grain+.23*grit
    ao = .98-wear*(.58*pit+.21*(1-septa)*np.exp(-((r-.53)/.31)**2))-.25*pores
    output('Coral',h,.918+.042*cloud+.043*grain+.042*grit-.21*pores+wear*(.101*wall-.54*pit+.14*rays-.135*(1-septa)*np.exp(-((r-.55)/.27)**2)),
           ao,.93+.048*grain+.03*grit-.04*wall+.04*pit)
    return seeds,radii


def shell(out,index):
    rng = np.random.default_rng(2160+index)
    # Shell sizes, fan angles, fraction left by the fracture, and rib counts.
    length,opening,inner,ribs,depth,tip = [
        (34,1.3,.04,16,.21,1), (48,.83,.31,9,.24,-1),
        (54,.61,.49,7,.27,1), (39,1.14,.055,12,.31,-1),
        (29,1.25,.04,17,.32,1),(57,.94,.18,12,.23,1)
    ][index]
    h,w = ribs*6+1, 20
    q,s = np.meshgrid(np.linspace(0,1,w),np.linspace(-1,1,h))
    worn = index not in (0,3,4)
    base = inner+.014*sin(10*s)+.007*cos(23*s)
    edge = 1-.17*s**2-.31*s**8
    if worn:
        base += (.045*sin(7*s)+.021*cos(19*s)+.07*s+rng.uniform(-.027,.027,(h,1)))
        edge = 1-.12*s**4+.046*s
    if index in (0,1,2,5):
        for _ in range(5):
            edge -= rng.uniform(.018,.087)*np.exp(-((s-rng.uniform(-.94,.94))/rng.uniform(.019,.084))**2)
    edge += rng.uniform(-.01,.01,(h,1))
    edge = np.maximum(edge,base+.073)
    r = base+(edge-base)*q
    a = s*opening*(1+.073*s+.047*r)
    if worn:
        a += (.027*sin(13*q)+.033*sin(6*q)+rng.uniform(-.022,.022,(1,w)))*s**12
    phase = ribs*pi*(s+.033*sin(5*s)+.011*sin(6*r)+.003*cos(s*22))
    flutes = (.5+.5*cos(phase))**1.64
    ridge = [.022,.018,.036,.009,.012,.026][index]
    # Lower relief on the nacre side of the upturned valves.
    body = r+.43*ridge*r**3*flutes
    x = body*cos(a)+.11*r*s
    y = body*sin(a)*(.92 if index!=4 else .75)+.09*r*r
    waves = r*TAU*(6+.22*index)+.63*s+.94*sin(8*r)+.16*sin(5*s)
    growth = .0038*(sin(waves)+.32*sin(waves*2))
    z = depth*sin(pi*r)
    z = z*(1-.79*s**4)+.065*(1-r)**3+.035*s*r+.025*sin(4*s)*r-.058*r**4
    z += growth+ridge*flutes*r**.6*(1 if tip>0 else .44)
    top = length*np.stack([x,y,tip*z],axis=2)
    thick = np.maximum(.33,length*(.029-.021*r+.017*(1-r)**7+.0026*sin(waves)))
    under = top-thick[...,None]*Z
    pale = pigment('f2e3cc')
    peach = pigment(['d48e69','e08e6e','be7457','d8a273','ab6653','d58e77'][index])
    mottle = (.5+.27*cos(12*r+sin(7*s))+.15*sin(30*s+8*r)+.19*sin(waves*.29))
    streak = (mottle*.75+.17*(1-flutes)-.05*sin(waves)).clip(0,1)
    inner_rgb = mix(pale,peach,.16+.49*(1-r)**2+.12*cos(9*s+4*r)+.068*sin(waves)+.08*flutes)
    outer_rgb = mix(pale,peach,streak)*(1+.08*sin(waves)-.062*cos(s*17+2*r))[...,None]
    upper,lower = (outer_rgb,inner_rgb) if tip>0 else (inner_rgb,outer_rgb)
    mesh = Mesh()
    uv = np.stack([q,s],axis=2)*length/64
    tri = faces(h,w)
    mesh.add(top,tri,uv,upper,.62 if tip>0 else .41)
    mesh.add(under,tri[:,::-1],uv,lower,.52)
    order = np.arange(h*w).reshape(h,w)
    rim = np.r_[order[0,:-1],order[:-1,-1],order[-1,::-1],order[-2::-1,0]]
    layers = np.array([0,.39,.61,1])
    strips = mix(under.reshape(-1,3)[rim],top.reshape(-1,3)[rim],layers[:,None])
    coords = np.stack(np.meshgrid(np.arange(len(rim))*.016,layers*.02),axis=-1)
    # Alternating porcelain and rosy lamellae along the thin broken edge.
    layer = np.stack([pigment('efeadf'),pigment('efc39b'),pigment('cf8466'),pale])
    colors = np.broadcast_to(layer[:,None],strips.shape)
    mesh.add(strips,faces(len(layers),len(rim)),coords,colors,.68)
    mesh.save(out,'Shell'+str(index+1))


def blade(mesh,line,width,twist,rgb,rough,rng,grass=False):
    """Two cupped surfaces with a common sharp lip and a raised midrib."""
    t = unit(np.gradient(line,axis=0))
    side = unit(np.cross(Z,t))
    up = np.cross(t,side)
    side = side*cos(twist[:,None])+up*sin(twist[:,None])
    up = np.cross(t,side)
    w = width[:,None]
    h = len(line)
    a,b = rng.uniform(.92 if grass else .85,1.1,(2,h,1))
    bend = rng.uniform(-.27,.41)*w*up
    left = line-w*a*side+bend
    right = line+w*b*side+bend
    path = np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]
    uv = np.stack(np.meshgrid(np.array([-1,0,1])*w.max()/40,path/53),axis=-1)
    if grass:
        left[-1] += t[-1]*rng.uniform(-1.6,2.4)
        right[-1] += t[-1]*rng.uniform(-2.2,1.7)
    ridges = []
    for sign in [1,-1]:
        ridge = line+up*(.112*w+.027)*sign
        ridges.append(ridge)
        p = np.stack([left,ridge,right],axis=1)
        colors = rgb[:,None]*np.array([.92,1.19,.81])[None,:,None]
        mesh.add(p,faces(h,3)[:,::-sign],uv,colors,rough)
    cap = np.array([[0,1,3],[1,2,3]])
    cuv = np.array([[-.03,0],[0,.01],[.03,0],[0,-.01]])
    for k in (0,-1):
        rim = np.array([left[k],ridges[0][k],right[k],ridges[1][k]])
        mesh.add(rim,cap if k==0 else cap[:,::-1],cuv,rgb[k],rough)


def winding(length,angle,q,turn,wobble,phase):
    # Integrate headings, not y(x), to permit hairpins and loops in the strand.
    a = angle+(q-.5)*turn+wobble*sin(phase+q*7.7)
    d = np.column_stack([cos(a),sin(a),q*0])
    line = np.cumsum(d,axis=0)*length/len(q)
    return line-line[0],a


def grass(out,index):
    rng = np.random.default_rng(3491+index)
    u = rng.uniform
    mesh = Mesh()
    count = [1,3,5,8,14][index]
    base = pigment(['606320','7c7d2b','505827','936930','5d5721'][index])
    for j in range(count):
        length = u(128,251) if j==0 else u(65,216)
        q = np.linspace(0,1,int(length/5.15)+7)
        angle = rng.normal(0,.65)+pi*rng.integers(0,2)
        turn = u(-2.1,2.1) if j%3==0 else u(-5.4,5.4)
        line,a = winding(length,angle,q,turn,u(.25,.95),u(0,TAU))
        line += rng.normal(0,[6+index*3,3+index*2,0])-line[len(q)//2]
        phase = u(0,TAU)
        twist = u(-1,1)*pi/2+u(-5.4,5.4)*q+u(.44,1.26)*sin(phase+q*u(4,11))
        w = u(1.45,3.8)*(1-.18*q+.13*cos(q*8))
        if j%3==1:
            w *= 1-.91*q**7
        lift = u(1.2,7.8)*sin(phase+q*u(5,10))**4
        line[:,2] = w*abs(sin(twist))+.21+lift+q**8*u(1.1,8.2)
        tint = mix(base,pigment('d9af66'),u(0,.44)**2)
        dry = (.083+.09*cos(q*7+phase)+.27*q**3).clip(0,1)
        rgb = mix(tint,pigment('d2a15d'),dry)*u(.65,1.09,(len(q),1))
        blade(mesh,line,w,twist,rgb,u(.53,.79),rng,True)
    mesh.save(out,'Grass'+str(index+1))


def sargassum(out,index):
    import trimesh
    rng = np.random.default_rng(8900+index)
    u = rng.uniform
    mesh = Mesh()
    berry = trimesh.creation.icosphere(subdivisions=0)
    v = np.asarray(berry.vertices)
    src,t,uv = projection(v,berry.faces,v,4)
    base = pigment(['916028','ad8336','833d22','8d732d','986127'][index])
    pale = pigment(['d6a53f','e3b648','ce9133','c7ad4f','d9ad47'][index])
    stems = [1,1,2,3,4][index]
    for j in range(stems):
        length = (85 if not index else u(107,174))*(1-.09*j)
        q = np.linspace(0,1,14)
        axis = u(-1.1,1.1)+pi*(j%2)
        main,angles = winding(length,axis,q,u(-2.3,2.3),u(.32,.74),u(0,TAU))
        main -= main[7].copy()
        main += rng.normal(0,[11,7,0])
        main[:,2] = 1.07+u(2,8)*sin(q*7+u(0,pi))**2+1.15*j*sin(q*pi)
        stem_color = base*u(.43,.88,(len(q),1))
        mesh.tube(main,(1.02-.57*q),5,stem_color,.72)
        count = [4,8,7,6,6][index]
        for k,pos in enumerate(np.linspace(2,13,count).astype(int)):
            length = u(17,49) if index else u(15,26)
            q = np.linspace(0,1,6)
            angle = angles[pos]+(-1)**k*u(.42,1.57)
            stem,a = winding(length,angle,q,u(-1.9,1.9),u(.17,.61),u(0,TAU))
            stem += main[pos]
            stem[:,2] += u(-5,9)*q+u(-3,6)*sin(pi*q)
            stem[:,2] = np.maximum(.7,stem[:,2])
            mesh.tube(stem,.57-.22*q,4,base*u(.48,.9,(len(q),1)),.73)
            for i in [1,2,3,4,5]:
                direction = a[i]+(-1)**(i+k)*u(.23,1.54)
                color = mix(base,pale,u(0,.88)**2)
                if i<5 and rng.random()<.39:
                    r = u(1.5,2.84)
                    vec = unit(np.array([cos(direction),sin(direction),u(-.35,1.5)]))
                    centre = stem[i]+vec*r*.89
                    centre[2] = max(r,centre[2])
                    ball = centre+r*v*rng.uniform(.88,1.21,3)
                    color = mix(color,pale,.38+.44*(v@vec))
                    mesh.add(ball[src],t.copy(),uv,color[src],.32,v[src])
                size = u(14,29)*(.87 if i==5 else 1)
                q = np.linspace(0,1,8 if index==4 else 9)
                leaf,_ = winding(size,direction,q,u(-1.68,1.68),u(.12,.43),u(0,TAU))
                leaf += stem[i]
                leaf[:,2] += u(-8,9)*q+u(-3,5)*sin(q*pi)
                leaf[:,2] = .45+np.logaddexp(0,leaf[:,2]-.45)
                width = u(1.21,3.1)*(.28+.75*sin(pi*q)**.49)
                twist = u(-1,1)+q*u(-2.83,2.83)
                leaf[:,2] += width*abs(sin(twist))*.71
                tint = mix(base,pale,u(0,.65)**1.4)
                rgb = mix(tint,pale,.51*q**1.5)*u(.64,1.19,(len(q),1))
                blade(mesh,leaf,width,twist,rgb,u(.54,.77),rng)
    mesh.save(out,'Sargassum'+str(index+1))


def cone(out,index):
    """All woody scales modelled as opposed valves around a dark woody core."""
    from scipy.spatial import ConvexHull
    rng = np.random.default_rng(1408+index)
    u = rng.uniform
    mesh = Mesh()
    r = [7.6,9.3,8.7,10.3][index]
    length = [16,19,19,22][index]
    dark = pigment(['54301a','5a3f2a','54382a','50311d'][index])
    sun = pigment(['a38465','a79272','957662','94765d'][index])
    axis = np.array([1.,0.,0.])
    # Tapered, jointed stalks, one cone still carrying a longer peduncle.
    s = np.linspace(0,1,7)
    stalk = np.column_stack([-.32*length-s*[5,11,8,21][index],.6*sin(s*4),s*2])
    mesh.tube(stalk,1.56-.7*s,7,mix(dark,sun,s*.3),.87)
    s = np.linspace(.015,.985,16)
    line = np.column_stack([(s-.5)*length,.52*sin(s*4),.37*cos(s*3)])
    core = r*(.09+.45*sin(s*pi)**.54)
    mesh.tube(line,core,12,dark*u(.12,.28,(len(s),1)),.89)
    rows = (5,6,6,7)[index]
    for i in range(rows):
        q = (i+.5)/rows
        n = (5 if i in (0,rows-1) else [7,8,7,8][index])
        rad = r*(.12+.88*sin(q*pi)**.46)
        for k in range(n):
            if rng.random() < [.05,.02,.11,.08][index]:
                continue
            a = (k+.51*(i%2)+.052*i+u(-.061,.061))*TAU/n
            normal = np.array([0,cos(a),sin(a)])
            side = np.cross(axis,normal)
            origin = np.array([(q-.5)*length+u(-.25,.25),.52*sin(q*4),.37*cos(q*3)])
            gap = u(.49,.67)
            color = mix(dark,sun,u(.26,.65))
            for sign in (-1,1):
                # Convex pointed jaws, lemon-shaped in plan, longitudinal slit.
                width = .84*pi*rad/n
                half = .49*length/rows
                verts = []
                for j in np.linspace(-1,1,5):
                    taper = 1-j*j
                    verts += [(j*.88,.035,.43),(j*.87,1.05,.51),
                              (j,.05+gap*taper,.68+.23*taper),
                              (j,.88+.21*taper,.72+.18*taper)]
                verts.append((u(-.27,.27),gap+.26,u(.96,1.065)))
                w,b,h = np.asarray(verts).T
                shift = ((q-.46)*2.1)*(h-.55)+.13*w
                p = (origin+(w*width)[:,None]*side+((b*sign+shift)*half)[:,None]*axis+
                     (h*rad*u(.93,1.07))[:,None]*normal)
                p += rng.normal(0,.044,p.shape)
                hull = ConvexHull(p)
                tri = hull.simplices.copy()
                inward = np.einsum('ij,ij->i',normals(p,tri)[1],hull.equations[:,:3])<0
                tri[inward] = tri[inward,::-1]
                nrm = normals(p,tri)[0]
                src,t,uv = projection(p,tri,nrm,8)
                rgb = mix(dark*.145,color,((h-.56)*2.5).clip(0,1))
                rgb *= u(.67,1.31,(len(h),1))
                rgb[-1] = mix(color,sun,.49)
                mesh.add(p[src],t,uv,rgb[src],.83,nrm[src])
    mesh.save(out,'Cone'+str(index+1))


# Salt-polished sapwood, old split flotsam, forked sticks and branch collars.
WOOD = [
    [[(0,-2,10,9),(31,1,9,10),(74,0,9,8),(94,-6,9,7),(131,-9,7,7),(165,-19,6,6)],
     [(93,-6,9,5),(100,0,14,4),(109,12,16,2)]],
    [[(0,0,13,16),(55,-4,11,14),(90,-3,18,12),(140,17,17,10),(190,22,10,9),(251,13,9,6)],
     [(85,-4,16,11),(112,-20,15,8),(144,-58,10,7),(184,-77,8,4)],
     [(143,-57,10,5),(146,-73,13,4)],[(15,0,11,9),(31,16,27,6)]],
    [[(0,-22,27,24),(36,-7,23,21),(101,-4,23,24),(135,5,21,23),(197,11,23,19),
      (240,29,18,17),(275,31,20,16),(312,27,15,12)],
     [(132,4,20,15),(145,-9,36,13),(148,-26,45,11)],
     [(262,30,18,11),(278,44,21,8),(300,56,28,5)]],
    [[(0,0,36,38),(46,12,34,32),(76,6,31,33),(142,-23,34,25),(221,-20,24,21),
      (239,-9,25,24),(296,13,29,20),(374,22,21,17),(434,7,18,14)],
     [(48,12,34,22),(77,58,22,17),(114,92,16,14),(174,115,13,9)],
     [(94,76,15,10),(114,64,26,6)],[(138,-22,33,18),(157,-44,67,13),(165,-47,85,11)],
     [(236,-8,24,20),(265,-21,23,14),(302,-62,21,14),(354,-94,14,10)],
     [(303,-63,21,10),(302,-74,26,8),(317,-95,46,6)],[(382,20,22,11),(404,33,31,7)]],
    [[(0,0,28,31),(67,4,26,27),(148,-18,31,22),(202,-27,34,23),(245,-27,37,29),
      (315,-3,32,28),(375,11,26,22),(434,0,22,20),(485,11,22,18),(523,15,21,16)],
     [(242,-26,34,22),(276,-61,27,17),(312,-109,20,18),(372,-129,14,13),(405,-136,13,9)],
     [(287,-76,24,14),(320,-88,42,11),(360,-79,66,8)],
     [(42,1,26,14),(65,22,46,11),(69,32,72,8)],
     [(404,1,23,14),(421,28,21,9),(465,76,12,8)],[(485,11,22,11),(498,-14,41,7)]]
]


def limb(mesh,stations,sides,rows,base,bleach,rng,twig=False):
    from scipy.interpolate import CubicSpline
    from scipy.ndimage import gaussian_filter1d
    data = np.asarray(stations)
    u = rng.uniform
    knots = np.r_[0,np.cumsum(np.linalg.norm(np.diff(data[:,:3],axis=0),axis=1))]
    spline = CubicSpline(knots,data,bc_type='natural')
    s = np.linspace(0,1,rows)
    line = spline(s*knots[-1])
    r = np.maximum(line[:,3],.48)
    tangent = unit(spline(s*knots[-1],1)[:,:3])
    side = unit(np.cross(Z,tangent))
    up = np.cross(tangent,side)
    # Wavy offset of the pith and broad longitudinal grain.
    if not twig:
        line[:,:3] += side*(r*.038*sin(17*s))[:,None]+up*(r*.043*cos(25*s))[:,None]
    a = np.linspace(0,TAU,sides+1)[None,:]
    q = s[:,None]
    theta = a+q*u(-.94,.94)+.088*sin(9*q)+.07*sin(3*a+q*7)
    taper = r[:,None]
    radius = taper*(1+.073*sin(3*a+q*4)+.061*sin(2*a+q*6)+.041*sin(7*a-3*q))
    def band(sigma):
        x = gaussian_filter1d(rng.normal(size=sides),sigma,mode='wrap')
        return np.r_[x,x[0]]/max(x.std(),.24)
    streak = band(.8)[None,:]
    gulf = np.zeros_like(theta)
    # Long split checks; incised dark walls, narrow raised splinter edges.
    for _ in range(max(2,sides//5)):
        centre = u(0,TAU)+q*u(-.26,.26)
        slot = np.exp(-(np.sin((a-centre)*.5)*sides*.59)**2)
        width = np.clip(1-((q-u(.01,.98))/u(.11,.64))**2,0,1)
        gulf += slot*width
    radius *= (1+.045*streak-.22*gulf).clip(.49,1.3)
    knot = np.zeros_like(theta)
    collar = np.zeros_like(theta)
    if not twig:
        radius *= 1+.17*np.exp(-q*13)
        for _ in range(1+rows//24):
            v = np.sin((a-u(0,TAU))*.5)*u(3.1,5.6)
            b = (q-u(.12,.87))*knots[-1]/r.mean()*1.7
            rr = np.sqrt(b*b+v*v)
            knot += np.exp(-3.1*rr**2)
            collar += np.exp(-((rr-.91)/.25)**2)
            theta += .22*v*cos((a*.5))*np.exp(-rr**2)
        radius *= 1+.19*collar-.24*knot
    split = np.zeros_like(theta)
    for sign,f in [(1,q),(-1,1-q)]:
        snap = (.21*band(.47)+.25*sin(a*2+u(0,TAU))+.18*cos(a*3+u(0,TAU)))
        split += sign*snap*(1-f)**max(3,min(14,knots[-1]/r.mean()*.75))
    lengthen = np.minimum(taper*.86,knots[-1]*.134)*split
    relief = u(-.019,.019,theta.shape)
    relief[:,-1] = relief[:,0]
    radius *= 1+relief
    direction = cos(theta)[...,None]*side[:,None]+sin(theta)[...,None]*up[:,None]
    surface = line[:,None,:3]+radius[...,None]*direction+lengthen[...,None]*tangent[:,None]
    surface[:,-1] = surface[:,0]
    norm,_ = normals(surface.reshape(-1,3),faces(rows,sides+1))
    norm = norm.reshape(surface.shape)
    norm[:,0] = norm[:,-1] = unit(norm[:,0]+norm[:,-1])
    wear = (.35+.23*sin(2*a+7*q)+.12*streak+.1*cos(18*q-4*a)+.24*split).clip(0,1)
    rgb = mix(base,bleach,wear)*((1-.71*gulf+.047*streak+1.6*relief).clip(.17,1.27))[...,None]
    uv = np.stack(np.meshgrid(a*r.mean()/72,s*knots[-1]/132),axis=2)
    roughness = np.full_like(theta,.83)
    if not twig:
        # Bleach in islands of exposed grain, with dark knots and thin checks.
        fade = .5+.5*cos(q*19+2.7*sin(a*3)+q*8*cos(a*2))
        rgb = mix(rgb,bleach,.29*fade)
        damage = np.maximum(gulf,knot*1.65)
        rgb *= (1+.14*collar-.68*damage.clip(0,1))[...,None]
        roughness[damage>.34] = .94
    mesh.add(surface,faces(rows,sides+1),uv,rgb,roughness.ravel(),norm)
    # Ragged exposed end grain with a shadowed pith and fragments of cambium.
    for idx,sign in [(0,-1),(-1,1)]:
        edge = surface[idx,:-1]
        center = line[idx,:3]+sign*tangent[idx]*lengthen[idx].mean()*.42
        layers = [.99,.67,.29] if not twig else [.74]
        rings = [edge]
        for f in layers:
            shrink = center+f*(edge-center)
            shrink += (tangent[idx]*sign)*r[idx]*(-.04-.16*(1-f)+u(-.058,.058,(sides,1)))
            rings.append(shrink)
        rings = np.stack(rings)
        # Wrap the angular axis without welding the cap to the bark normals.
        t = faces(len(rings),sides+1)
        tri = (t//(sides+1))*sides+(t%(sides+1))%sides
        fan = np.array([[j,(j+1)%sides,sides] for j in range(sides)])+sides*(len(rings)-1)
        tri = np.vstack([tri,fan])[:,::sign]
        cap = np.vstack((rings.reshape(-1,3),center-.27*sign*r[idx]*tangent[idx]))
        uv = np.column_stack([(cap-center)@side[idx],(cap-center)@up[idx]])/45
        rgb = mix(base,bleach,u(.26,.86,len(cap)))
        rgb[:sides] *= 1.27
        rgb[-1] *= .26
        mesh.add(cap,tri,uv,rgb,.88)


def driftwood(out,index):
    rng = np.random.default_rng(551+index)
    mesh = Mesh()
    base = pigment(['735238','675040','97755b','70594b','82634b'][index])
    tip = pigment(['d3b88a','b89770','e9d8b8','d4c2a8','d6bea0'][index])
    for j,stem in enumerate(WOOD[index]):
        sides = ([22,22,46,53,59] if not j else [9,13,15,23,25])[index]
        rows = [33,45,73,93,106][index] if not j else min(39,8*len(stem))
        limb(mesh,stem,sides,rows,base,tip,rng)
    mesh.save(out,'Wood'+str(index+1))


def twig(out,index):
    rng = np.random.default_rng(469+index)
    mesh = Mesh()
    u = rng.uniform
    base = pigment(['634329','493425','5d3d24','6b4c37','764429'][index])
    tip = pigment(['b2825a','976644','b78d72','cb9660','bb8553'][index])
    length = [89,128,171,211,256][index]
    q = np.linspace(0,1,10)
    p,a = winding(length,.18,q,u(-1.5,1.5),u(.13,.41),u(0,TAU))
    r = u(2.2,3.8)*(1-.67*q)
    p[:,2] = r+u(.3,4)*sin(q*9+1)**2
    main = np.column_stack([p,r])
    limb(mesh,main,9,39,base,tip,rng,True)
    for j,i in enumerate(rng.choice(np.arange(1,9),size=index+2,replace=False)):
        angle = a[i]+(-1)**j*u(.47,1.48)
        q = np.linspace(0,1,6)
        scale = length*u(.112,.38)
        line,heading = winding(scale,angle,q,u(-1,1),.29,u(0,TAU))
        line += p[i]
        line[:,2] += u(-2,9)*q+u(0,1.1)*sin(7*q)
        line[:,2] = np.maximum(line[:,2],1)
        radii = (.89-.61*q)*r[i]
        limb(mesh,np.column_stack([line,radii]),6,15,base,tip,rng,True)
        # Short snapped bud spurs left along the thin branchlets.
        for k in (2,4):
            vector = np.array([cos(heading[k]+1),sin(heading[k]+1),u(.3,.86)])
            bud = line[k]+vector*np.linspace(0,u(2.2,7),4)[:,None]
            mesh.tube(bud,np.linspace(.84,.38,4)*radii[k],5,mix(base,tip,np.linspace(0,.84,4)),.79)
    mesh.save(out,'Twig'+str(index+1))


def corallites(out,index,palette):
    """Dual-cell topology. Share walls, inset a broken lip and an actual pit,
    then register every UV island to an individual septate corallite on the map.
    """
    from scipy.spatial import ConvexHull
    import trimesh
    rng = np.random.default_rng(4513+index)
    u = rng.uniform
    hero = index==3
    radius = 72 if hero else 39
    seeds,radii = palette
    v = np.asarray(trimesh.creation.icosphere(subdivisions=3 if hero else 2).vertices)
    v = unit(v+rng.normal(0,.026 if hero else .046,v.shape))
    f = ConvexHull(v).simplices.copy()
    x,y,z = v.T
    lobe = .077*sin(4*x-1)*cos(4*y)+.071*cos(3*y+6*z)+.045*sin(8*x-5*y)+.031*sin(9*x+6*z)
    p = radius*v*(1+lobe[:,None])*([1.045,.695,.695] if hero else [.96,.9,.72])
    # Abraded wedge and basal cut: basal and side cuts have little intact relief.
    x,y,z = p.T
    z[:] = np.maximum(z,-.38*radius+.09*x-.11*y)
    y[:] = np.minimum(y,.76*radius-.17*x+.13*z+.047*radius*sin(x*.13))
    x[:] = np.maximum(x,-.79*radius+.22*z+.14*y-.043*radius*cos(y*.13))
    if hero:
        # A piece knocked from one side, not a complete miniature brain coral.
        # Two abraded fracture planes cut through the same shared skeleton.
        z[:]=np.minimum(z,.441*radius+.31*x-.175*y+2.3*sin(.132*y+.08*x))
        x[:]=np.minimum(x,.898*radius-.14*y-.48*z+1.7*cos(.15*y))
        fissure=np.exp(-((x+.27*y-5.3*sin(.067*y)+13.)/6.1)**2)
        z[:]-=fissure*.126*radius*np.clip((z/radius+.12)*3.,0.,1.)
    p = relax(p,f,.56)
    nf = normals(v,f)[1]
    swap = np.einsum('ij,ij->i',nf,v[f].mean(1))<0
    f[swap] = f[swap,::-1]
    n,_ = normals(p,f)
    # Order face centres and common edge midpoints as a shared crack-free dual.
    centroids = p[f].mean(1)+rng.normal(0,.28,(len(f),3))
    incident = [{} for _ in p]
    for i,face in enumerate(f):
        for j,k,l in zip(face,np.roll(face,-1),np.roll(face,1)):
            incident[j][k] = (l,centroids[i])
    mesh = Mesh()
    for j,pts in enumerate(incident):
        outward = n[j]
        side = unit(np.cross(outward,np.roll(outward,1)))
        up = np.cross(outward,side)
        center = p[j]
        # Traverse the dual by adjacency, not polar angle: near a sheared edge
        # projected angles can invert and leave a hairline crack in the shell.
        ring = []
        k = next(iter(pts))
        for _ in range(len(pts)):
            ring.append(.5*(p[k]+center))
            k,mid = pts[k]
            ring.append(mid)
        edge = np.asarray(ring)-center
        angle = np.arctan2(edge@up,edge@side)
        m = len(angle)
        scale = np.linalg.norm(edge,axis=1).mean()
        exposure = min(1.,max(.08,1.25+outward[2]*1.17))
        patina = (.16+.17*sin(center[0]*.16)*cos(center[2]*.105)+u(-.08,.12)).clip(0,1)
        tone = mix(pigment('eee9db' if hero else 'e6d7bf'),pigment('927c61'),patina)
        wear = exposure*u(.68,1.17)
        if rng.random()<.08:
            wear *= .19
        gap=1.
        if hero:
            # Clusters of intact septa alternate with water-rolled flats,
            # sand-filled pits and the younger fracture surfaces above.
            cx,cy,cz=center
            deposit=.46+.25*cos(.063*cy+.051*cx)+.21*sin(.092*cx-.107*cz)+.084*cos(.194*cy+.173*cx)
            sand=float(np.clip((deposit-.21)*1.32,0.,1.))
            gap=u(.68,1.22)*(1.-.39*sand)
            wear*=u(.72,1.32)*(1.12-.76*sand)
            tone=mix(tone,pigment('b09c77'),.58*sand)
        height = scale*wear
        lip = .76*edge+height*u(.044,.27,(m,1))*outward
        # Round the inner cell at the septa and irregularly chip the outward rim.
        unit_ring = cos(angle[:,None])*side+sin(angle[:,None])*up
        inside = gap*(.21*edge+.23*scale*unit_ring)-height*u(.035,.18,(m,1))*outward
        pit = -outward*height*u(.39,.64)
        pos = np.vstack([edge,lip,inside,pit])+center
        ind = faces(3,m+1)
        tri = (ind//(m+1))*m+(ind%(m+1))%m
        fan = np.array([[i,(i+1)%m,m] for i in range(m)])+2*m
        tri = np.vstack([tri,fan])
        norm = normals(pos,tri)[0]
        norm[:m] = unit(.32*norm[:m]+.68*outward)
        norm[-1] = outward
        # Match the polyp wall and starburst to a real cell, never across UV seams.
        cell = rng.integers(len(seeds))
        a = angle+u(0,TAU)
        coords = np.column_stack([cos(a),sin(a)])
        uv = (seeds[cell]+radii[cell]*np.vstack([coords,coords*.74,coords*.43,[0,0]]))/512
        cols = np.r_[u(.85,1.03,m),u(.99,1.13,m),u(.73,.97,m),u(.24,.48)]
        if hero:
            cols[-1]=.215+.55*sand+u(-.061,.104)
            cols[m:2*m]*=1.-.18*sand
        rgb = tone*cols[:,None]
        mesh.add(pos,tri,uv,rgb,.86,norm)
    mesh.save(out,'Colony'+str(index+1))


def build(out):
    for i in range(5):
        driftwood(out,i)
        twig(out,i)
    for i in range(4):
        cone(out,i)
    for i in range(5):
        grass(out,i)
        sargassum(out,i)
    for i in range(6):
        shell(out,i)
    palette = tiles(out)
    for i in range(5):
        coral(out,i,True)
    for i in range(4):
        if i in (1,3):
            corallites(out,i,palette)
        else:
            coral(out,i,False)
    for i in range(5):
        needles(out,i)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True,type=Path)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    build(args.out)