"""Join buttresses and forks with a single soft-union surface net.

Small branchlets remain analytic sweeps. On the lower bole, continuous geometry
carries both normals and displaced grooves over the saddle between two limbs.
"""
from itertools import product
import numpy as np
from scipy.spatial import cKDTree
from wood import frames, unit, Mesh


def sculpt(lines, pitch):
    # Signed distance in a rectangular local field. Union once per complete stroke
    # rather than per capsule, otherwise radius depends on sampling frequency.
    ctl = np.vstack(lines)
    origin = np.min(ctl[:,:3]-ctl[:,3:4],axis=0)-.26
    shape = np.ceil((np.max(ctl[:,:3]+ctl[:,3:4],axis=0)+.26-origin)/pitch).astype(int)
    axes = [np.arange(n,dtype='f4')*pitch+s for n,s in zip(shape,origin)]
    field = np.full(shape,10.,'f4')

    def box(points):
        left = np.floor((np.min(points[:,:3]-points[:,3:4],axis=0)-.23-origin)/pitch)
        right = np.ceil((np.max(points[:,:3]+points[:,3:4],axis=0)+.23-origin)/pitch)
        return left.astype(int),right.astype(int)

    for order,line in enumerate(lines):
        lo,hi = box(line)
        local = np.full(hi-lo,10.,'f4')
        for a,b in zip(line[:-1],line[1:]):
            v = b-a
            l,h = box(np.stack((a,b)))
            region = tuple(slice(i,j) for i,j in zip(l-lo,h-lo))
            q = np.ix_(*(ax[i:j]-o for ax,i,j,o in zip(axes,l,h,a)))
            t = (sum(x*y for x,y in zip(q,v))/(v[:3]@v[:3])).clip(0,1)
            sdf = np.sqrt(sum((x-y*t)**2 for x,y in zip(q,v)))-a[3]-t*v[3]
            local[region] = np.minimum(local[region],sdf)
        section = tuple(slice(i,j) for i,j in zip(lo,hi))
        old = field[section]
        blend = np.clip(line[0,3]*.71,.045,.153)
        field[section] = np.minimum(old,local)-np.maximum(blend-np.abs(old-local),0)**2/(4*blend)

    inside = field < 0
    # One dual vertex per mixed cell, positioned at the centroid of its edge crossings.
    corners = [tuple(slice(i,i+n-1) for i,n in zip(corner,shape)) for corner in product(range(2),repeat=3)]
    mixed = np.zeros(shape-1,dtype=bool)
    for key in corners[1:]: mixed |= inside[corners[0]] != inside[key]
    cells = np.argwhere(mixed)
    lookup = np.zeros(shape-1,dtype='i4')
    lookup[tuple(cells.T)] = np.arange(len(cells))
    indices = []
    avg = np.zeros_like(cells,float);total = np.zeros((len(cells),1))
    for k in range(3):
        a,b,d = np.roll(np.eye(3,dtype=int),-k,axis=0)
        for delta in (0*b,b,d,b+d):
            start = cells+delta
            f,g = field[tuple(start.T)],field[tuple((start+a).T)]
            crossing = (f<0) != (g<0)
            t = f[crossing]/(f[crossing]-g[crossing])
            avg[crossing] += start[crossing]+a*t[:,None]
            total[crossing] += 1
        v = start[crossing]
        ring = lookup[tuple((v[:,None,:]+np.array([-b-d,-d,0*b,-b])[None]).transpose(2,0,1))]
        flip = f[crossing]>=0
        ring[flip] = ring[flip,::-1]
        indices.append(ring[:,[0,1,2,2,3,0]].reshape(-1,3))
    p = origin+(avg/total)*pitch
    t = np.vstack(indices)
    # Two mild tangential relaxations remove voxel bias without erasing crotches.
    for _ in range(2):
        other = np.zeros_like(p)
        np.add.at(other,t.ravel(),p[np.roll(t,1,axis=1).ravel()])
        p = .56*p+.44*other/np.bincount(t.ravel())[:,None]
    # Keep the native root fan closed. A uniform horizontal trim is only
    # appropriate on the lightweight fallback; dunes cut through that plane.
    if pitch>.03:
        t = t[p[t][...,2].max(axis=1)>-.235]
    used, remap = np.unique(t,return_inverse=True)
    return p[used],remap.reshape(t.shape)


def skin(tree, lines, pitch):
    p,t = sculpt(lines,pitch)
    # Find the nearest heartwood line per triangle. Split UV islands only, never normals.
    labels = np.zeros(len(t),int)
    nearest = np.full(len(t),100.)
    centres = p[t].mean(axis=1)
    dense = []
    for i,line in enumerate(lines):
        s = np.r_[0,np.cumsum(np.linalg.norm(np.diff(line[:,:3],axis=0),axis=-1))]
        h = np.linspace(0,s[-1],int(s[-1]/.012)+2)
        spine = np.stack([np.interp(h,s,col) for col in line.T],axis=1)
        search = cKDTree(spine[:,:3])
        dist,idx = search.query(centres,distance_upper_bound=spine[:,3].max()+.25)
        surface = dist-spine[np.minimum(idx,len(h)-1),3]
        labels[surface<nearest] = i
        nearest = np.minimum(surface,nearest)
        dense.append((search,spine,h))
    corners = np.zeros((*t.shape,2))
    waves = np.zeros(t.shape)
    for i,(search,spine,h) in enumerate(dense):
        select = labels==i
        xyz = p[t[select]]
        idx = search.query(xyz)[1]
        right,front,axis = frames(spine[:,:3])
        d = xyz-spine[idx,:3]
        along = h[idx]+(d*axis[idx]).sum(-1)
        angle = np.arctan2((d*front[idx]).sum(-1),(d*right[idx]).sum(-1))
        # Unwrap once around the grain, never interpolate across an atlas repeat.
        angle[np.ptp(angle,axis=1) > np.pi] %= 2*np.pi
        scale = np.clip(spine[0,3]*2.8,.40,1.08)
        repeats = max(1,round(spine[0,3]*4.2/scale))
        U = angle*repeats/(2*np.pi)+.033*np.sin(along*2.7+.3*i)+i*.45
        V = -along/scale+.017*np.sin(3*angle+along)+i*.38
        uv = np.stack((U,V),axis=2)
        # At a buried cap pole, unwrap in the cap plane rather than round its axis.
        cap = np.ptp(uv,axis=1).max(axis=1)>.48
        uv[cap] = np.stack(((d[cap]*right[idx[cap]]).sum(-1), (d[cap]*front[idx[cap]]).sum(-1)),axis=2)/scale
        corners[select] = uv
        a = angle+.12*along+.04*np.sin(4*along)
        flutes = .048*np.sin(a*4+along*.65)+.035*np.cos(a*7)+.031*np.sin(13*a-along)
        grey = tree.height[(V*256).astype(int)%256,(U*256).astype(int)%256]
        waves[select] = (flutes + ((grey-87)/140).clip(-.52,.38)*.13)*spine[idx,3]

    def normal():
        a,b,c = p[t].transpose(1,0,2)
        face = np.cross(b-a,c-a)
        n = np.zeros_like(p)
        for j in range(3):np.add.at(n,t[:,j],face)
        return unit(n)

    n = normal()
    count = np.bincount(t.ravel())
    relief = np.bincount(t.ravel(),weights=waves.ravel())/count
    p += n*relief[:,None]
    n = normal()
    x,y,z = p.T
    c = np.ones((len(p),4))
    c[:,0] = .5+.18*np.sin(2.8*x+3*y+.7*z)+relief*4
    c[:,1] = (.94+relief*4)*(.57+.43*np.clip(z*3.,0,1))
    c[:,2] = .47+.26*np.sin(2.6*x-3.7*y+2.7*z)
    c[:,3] = np.clip((z-2)*.027,0,.4)
    # Wedge sharing is keyed on actual UV, including the cylindrical wrap seam.
    keys = np.column_stack((t.ravel(),corners.reshape(-1,2).round(5)))
    _,pick,remap = np.unique(keys,axis=0,return_index=True,return_inverse=True)
    idx = t.ravel()[pick]
    tree.bark.add(p[idx],corners.reshape(-1,2)[pick],c[idx],remap.reshape(t.shape),n[idx])


def integrate(tree,pitch=.046):
    parts = tree.bark.parts
    cutoff = {}
    lines = []
    for start,line,sides,kind in tree.strokes:
        if kind == 'bole':
            end = np.searchsorted(line[:,2],5.12)
        elif kind == 'root' and sides>=10:
            end = len(line)-1
        elif kind == 'fork' and line[0,2]<4.95:
            end = min(np.searchsorted(np.linalg.norm(line[:,:3]-line[0,:3],axis=1),1.23),len(line)-1)
        elif kind == 'snag' and line[0,2]<4.95:
            lines.append(line[:3]*np.array([1.,1.,1.,1.05]))
            continue
        else:continue
        lines.append(line[:end+1])
        cutoff[start] = ((end-1)*(sides+1) if end < len(line)-1 else -1)
    tree.bark = Mesh()
    skin(tree,lines,pitch)
    offset = 0
    for j,(p,n,uv,c,t) in enumerate(parts):
        t = t-offset
        offset += len(p)
        trim = cutoff.get(j,0)
        if trim<0: continue
        if trim: t = t[(t>=trim).all(axis=1)]-trim
        tree.bark.add(p[trim:],uv[trim:],c[trim:],t,n[trim:])