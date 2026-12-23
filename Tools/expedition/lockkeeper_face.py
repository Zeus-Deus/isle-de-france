"""The watchman's planes, orbital folds, brows and pressed silver crop."""
import numpy as np
from numpy import pi, sin, cos
from tailor_portrait import g, smooth, expression, eyes, cast
from tailor_mesh import add, grid, compact, refine, tri, thread, loop, asuv, unit
from tailor_work import xyz, mix


def relax(w, t, passes):
    """Spread a crease on its own surface, not across the physical gap."""
    from scipy.sparse import csr_matrix
    from tailor_mesh import edges
    e = edges(t)
    e = np.vstack([e,e[:,::-1]])
    ring = csr_matrix((np.ones(len(e)),e.T),shape=(len(w),len(w)))
    ring = ring.multiply(1/np.maximum(ring.sum(axis=1),1)).tocsr()
    for _ in range(passes):
        w = .69*w+.31*(ring@w)
    return w


def sculpt(a):
    ex,ey,ez = a.eye
    # Work in mm. Keep a little width at the mandibular angle but hollow
    # the planes below the cheek bones; long bent bridge, forward chin.
    x,y,z = a.v.T
    h = (z-ez)*1000
    d = abs(y)*1000
    face = smooth((x-ex+.046)/.048)
    brow = g(h, 14+.07*d,9)*g(d,31,24)
    bag = g(h, -13+.016*(d-31)**2,4.7)*g(d,34,15)
    plane = (3.1*g(h,-29,15)*g(d,46,16) - 4.1*g(h,-55,20)*g(d,48,15)
             + 5.2*g(h,-100,16)*g(d,8,24) + 2.8*brow + 1.7*bag
             - 1.3*g(d,17-(h+47)*.42,3)*g(h,-63,17)
             + 3.5*g(h,-21,14)*g(d,0,9) - 1.4*g(h,-47,8)*g(d,15,7))
    x += .001*plane*face
    y += .001*face*(1.6*g(h,-32,15)*g(d,0,12) + np.sign(y)*(
        2.6*g(h,-79,19)*g(d,49,22) + 2.8*g(h,-71,9)*g(d,24,17)
        - 1.6*g(h,-46,10)*g(d,15,8)))
    z += .001*face*((1.51-.16*sin(56*y))*g(h,-1,6)*g(d,30,17) - 2.1*g(h,-40,14)*g(d,0,18)
                     + 1.73*g(y,.025,.014)*g(h,-71,12) - 1.4*g(h,-97,11))
    q = np.array(a.faces['body'])[:,::-1]
    mid = a.v[q].mean(1)
    keep = (mid[:,2]>ez-.161) & (abs(mid[:,1])<.108)
    v,b,w = refine(*compact(a.v,q[keep],a.weights),roundness=.8)
    t = tri(b)
    # Bring the cut neck under the standing collar. Let the nape follow
    # neck flexion but keep the ear, orbital rim and lips head-rigid.
    x,y,z = v.T
    h = (z-ez)*1000
    d = abs(y)*1000
    fade = smooth((-h-106)/45)
    rho = np.hypot((x+.013)/.054,y/.050)
    scale = 1-fade*(1.12-1/np.maximum(1,rho))
    x[:] = (x+.013)*scale-.013
    y *= scale
    w = mix(a.one('head'), a.one('neck_01'), smooth((-h-82)/64))
    w = mix(w, a.one('spine_03'), .56*smooth((-h-116)/40))
    w = expression(a,v,w)
    # The small tear duct stays planted. Blend down the blink through the
    # nasal corner, including the return inside the aperture, not the iris.
    span = d-ey*1000
    anchor = smooth((span+11.3)/3.8)*smooth((14-span)/2)
    ids = [i for i,name in enumerate(a.names) if name.startswith('lid_')]
    margin = w[:,ids]*anchor[:,None]
    new = mix(margin,relax(margin,t,9),.93*smooth((abs(span)-6)/4))
    w[:,a.names.index('head')] += (w[:,ids]-new).sum(1)
    w[:,ids] = new
    w = np.maximum(w,0)
    # Trace the long planes with shallow skin folds. Do not disturb the
    # eyelid margins that also drive the moving lash roots.
    front = smooth((x-ex+.019)/.022)
    cheek = -17+.019*(d-31)**2+.7*sin(y*170)
    x -= front*(.00051*g(h,cheek,1.53)*g(d,34,15) + .00074*g(h,-84,3.8)*g(d,0,20))
    x += front*(.00051*g(h,31+.0018*d*d,2.1)+.00033*g(h,40+.0012*d*d,2))*g(d,0,40)
    red = g(h,-72+.004*d*d,8)*smooth((33-d)/12)
    lip = red*smooth((ex+.026-x)/.006)
    nostril = g(h,-48,5)*g(d,11,8)*smooth((ex+.029-x)/.008)
    duct = g(h,-2,7)*g(d,ey*1000,15)*smooth((ex+.017-x)/.006)
    ear = g(d,76,11)*g(h,-17,32)
    c = (255-lip[:,None]*[144,154,139]-nostril[:,None]*[162,175,166]
         -duct[:,None]*[92,115,98]-ear[:,None]*[0,25,20])
    rough = .55-.16*red-.16*g(h,-35,31)*g(d,0,19)-.095*g(h,35,22)-.11*duct
    cx,cy,cz = v[t].mean(1).T
    oral = (((cz-ez+.072)/.006)**2+(cy/.021)**2<1)&(cx>ex+.011)&(cx<ex+.024-8*cy**2)
    portrait = (cx>ex-.031)&(cz>ez-.114)
    uv = asuv('skin',.5+y/.21,(126-h)/292)
    add(a,v,t[portrait & ~oral],w,c,0,rough,uv)
    add(a,v,t[oral],w,c*[.83,.68,.69],6,.36,uv)
    # Keep the whole skull behind the short crop. Side and rear projections
    # use a low-contrast swatch; dominant-normal chart cuts avoid pinching.
    rear = t[~portrait & ~oral]
    A,B,C = v[rear].transpose(1,0,2)
    chart = abs(np.cross(B-A,C-A)).argmax(1)
    base = [168,112,83] - (g(h,-73,28)*g(d,51,17))[:,None]*[9,6,2]
    for i,(u,f) in enumerate([(.48+y*4,.45-h*.0025),(.39+x*3.1,.45-h*.0025),(.39+x*3.1,.48-y*4)]):
        add(a,v,rear[chart==i],w,c*base/232,0,rough,asuv('thread',u,f))
    eyes(a)
    bristles(a,v,t)
    a.scalp = (v,t)


def bristles(a,v,t):
    rng = a.rng
    for sign in (-1,1):
        # Broken, uneven silver brows. Trim them on the actual skin depth,
        # not on the projected portrait patch.
        def arc(u,f):
            y = (.010+.047*u)*sign
            z = .014+.006*sin(3.2*u)-.004*u+.0017*sign*u
            z = z + f*(.0051-.0024*u)*sin(.05+3.03*u)**.43
            yz = np.stack(np.broadcast_arrays(y,z),-1)
            x = cast(v,t,yz,np.array([0,0,a.eye[2]]))
            assert x.min()>0
            return xyz(x+.00039,y,z+a.eye[2])
        u = np.linspace(0,1,29)[None,:]
        f = np.linspace(-1,1,5)[:,None]
        b = arc(u,f)
        b[...,0] += .00048*(1-f*f)
        tone = [82,69,55]+(abs(f)**2)[...,None]*[67,39,26]+rng.normal(0,8,b.shape[:2])[...,None]
        w = expression(a,b.reshape(-1,3),a.one('head')).reshape(*b.shape[:2],-1)
        grid(a,b,w,tone,1,.69,'hair',flip=sign<0)
        q = rng.uniform(.002,.89,125)
        h = rng.uniform(-1.28,.86,len(q))
        for p,r in zip(arc(q,h),arc(q+.10,h+.6-q*.64+rng.normal(0,.35,len(q)))):
            strand = np.array([p,(p+r)*.5+[.0018,0,.0014],r+[.0011,0,.0001]])
            w = expression(a,strand,a.one('head'))
            col = [69,53,43] if rng.random()<.57 else [147,137,123]
            thread(a,strand,[.00014,.00022,.000034],w,col,1,.63,3)


def groom(a):
    """Receding at the corners, pinched flat under the old visor band."""
    v,t = a.scalp
    rng = a.rng
    origin = np.array([.012,0,a.eye[2]+.025])
    n,m = 120,27
    s = loop(n)[None,:]
    u = np.linspace(0,1,m+1)[:,None]
    hairline = np.interp(abs(s),[0,.25,.58,.84,1.02,1.18,1.34,1.54,1.9,2.08,2.26,pi],
                          [.54,.55,.72,.54,.30,-.04,-.48,-.04,-.14,-.47,-.79,-.97])
    hairline += .027*sin(6*s+.3)+.014*sin(21*s)+rng.normal(0,.011,s.shape)
    angle = hairline+(pi/2-hairline)*u
    ray = xyz(cos(angle)*cos(s),cos(angle)*sin(s),sin(angle))
    radius = cast(v,t,ray,origin)
    assert radius.max()<.18
    pressure = g(s,0,1.21)*g(u,0,.51)
    comb = 36*s+7*u+2*sin(4*s+3*u)
    ridges = (.73*sin(comb)+.32*sin(1.75*comb)+.23*sin(89*s-12*u))
    lift = .00086+smooth(u*7)*(.0069-.0054*pressure+.00126*ridges*(1-u)*(.87-.46*pressure))
    silver = [177,175,166]+(ridges[...,None]*12+rng.normal(0,4,radius.shape)[...,None])
    shade = (1-.32*smooth((.13-u)/.14)-.14*g(abs(s),2.52,.62)*(1-u))
    crown = origin+ray*(radius+lift)[...,None]
    crown[:,-1] = crown[:,0]
    silver *= shade[...,None]
    silver[:,-1] = silver[:,0]
    grid(a,crown,'head',silver,1,.66,'hair')
    root = origin+ray[0]*(radius[0]-.0022)[:,None]
    root[-1] = root[0]
    grid(a,np.stack([root,crown[0]]),'head',silver[0]*.91,1,.69,'hair')
    # Pull tapered, lightly swept locks out of the crop. Each follows the
    # underlying fitted grid rather than a sphere. Break up the hairline.
    from scipy.ndimage import map_coordinates
    def sample(field,rows,cols):
        return np.stack([map_coordinates(c[:,:-1], [rows,cols], order=1, mode='grid-wrap')
                         for c in np.moveaxis(field,2,0)],axis=1)
    for k in range(430):
        j = rng.integers(0,n)
        i = 0 if k<154 else rng.integers(1,m-4)
        shift = -1 if j<n*.62 else 1
        f = np.linspace(0,1,5)
        idx = j+rng.uniform(-.42,.42)+shift*(1.17*f+.47*f*f)
        rows = i+f*rng.uniform(2.4,4.0)
        strand = sample(crown,rows,idx)
        strand += sample(ray,rows,idx)*np.array([-.0011,.00031,.0012,.00088,.00016])[:,None]
        if i==0:
            strand[0] -= unit(strand[1]-strand[0])*rng.uniform(.0004,.0044)
        tint = rng.uniform(133,201)
        thread(a,strand,np.array([.19,.33,.31,.16,.031])*.001*rng.uniform(.51,1.08),
               'head',[tint+3,tint+1,tint-7],1,.64,4)
