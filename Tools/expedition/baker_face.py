"""An almost-smile. All modelling distances in the portrait chart are mm."""
import numpy as np
from numpy import pi, cos, sin
from scipy.ndimage import map_coordinates, gaussian_filter1d
from tailor_portrait import expression, eyes, g, cast
from tailor_mesh import add, asuv, compact, grid, loop, refine, sphere, thread, tri, unit
from tailor_work import fade, hem, mix, xyz
from lockkeeper_face import relax


OAT = np.array([221,202,166])
CORD = [153,88,60]


def smile(y):
    return (5.4-.061*y)*g(abs(y),26,14)


def fold(h):
    return 19-.72*(h+44)-.006*(h+44)**2


def portrait(a):
    ex,ey,ez = a.eye
    x,y,z = a.v.T
    l = 1000*y
    d = abs(l)
    h = (z-ez)*1000
    front = .001*fade(x,ex-.051,ex+.003)
    # Broad soft jaw, short nose, round cheeks lifted into the lower lids.
    # Pull one corner back farther; don't open the inner lip seam.
    apple = g(d,42,18)*g(h,-32,23)
    corner = g(d,26,13)*g(h,-67,16)
    cheek = g(d,53,21)*g(h,-59,26)
    bridge = g(h,-29,16)*g(d,0,10)
    x += front*(4.7*apple+3.4*cheek+2.6*g(h,-93,15)*g(d,0,19)
                -2.2*g(h,-66,14)*g(d,0,20)
                -2.6*corner-2.1*bridge-1.6*g(d,fold(h),3.7)*g(h,-58,17)
                +1.4*g(h,-12+.014*(d-31)**2,4.4)*g(d,32,14))
    y += front*np.sign(y)*(2.6*corner+4.0*cheek+2.7*g(h,-81,20)*g(d,39,26)
                            +1.55*g(d,12,8)*g(h,-39,9))
    z += front*(smile(l)*g(h,-67,17)+2.8*apple+1.9*g(h,-40,15)*g(d,0,17)
                +2.8*g(h,18,8)*g(l,-32,19)+.65*g(h,-4,4)*g(d,31,16)
                +.84*g(h,3,4)*g(d,30,9))
    q = np.array(a.faces['body'])[:,::-1]
    mid = a.v[q].mean(1)
    select = (mid[:,2]>ez-.176)&(abs(mid[:,1])<.108)
    v,b,_ = refine(*compact(a.v,q[select],a.weights),roundness=.78)
    t = tri(b)
    x,y,z = v.T
    h = 1000*(z-ez)
    d = abs(y)*1000
    # Pinch the actual rim of the left helix, rather than drawing a scar
    # on the ear. Keep the lobe and the concha intact.
    notch = fade(-y,.075,.082)*fade(x,.017,-.001)*np.maximum(0,1-abs(h+21.4)/3.7)
    y += .0038*notch
    x += .0046*notch
    nape = fade(h,-99,-164)
    scale = 1-nape*(1.09-1/np.maximum(np.hypot((x+.012)/.059,y/.054),1))
    x[:] = (x+.012)*scale-.012
    y *= scale
    # Soften the jaw-to-neck break, preserving the lip and ear loops.
    ease = fade(h,-65,-92)*fade(h,-160,-139)
    v[:] = mix(v,relax(v,t,5),ease)
    h = 1000*(z-ez)
    front = fade(x,ex-.02,ex+.008)
    x -= front*(.00088*g(d,fold(h),1.85)*g(h,-59,15)+.00058*g(h,-80,2.4)*g(d,0,18)
                +.00051*g(h,-15+.016*(d-32)**2,1.3)*g(d,32,14))
    w = mix(a.one('head'),a.one('neck_01'),fade(h,-83,-144))
    w = mix(w,a.one('spine_03'),.67*fade(h,-124,-174))
    w = expression(a,v,w)
    ids = [i for i,k in enumerate(a.names) if k.startswith('lid_')]
    lids = w[:,ids]*fade(abs(d-1000*ey),14,9)[:,None]
    lids = mix(lids,relax(lids,t,6),fade(abs(d-1000*ey),5,11))
    # The outer corner is already tapered on the cage. A second fade
    # there fixes too much of the rim to the temple. Keep the two lips
    # of the fold moving separately, with a single stationary junction.
    lateral = d-1000*ey
    close = .56*g(lateral,10.96,3.35)*g(h+.62,0,4.)*fade(x,ex+.004,ex+.009)
    upper = fade(h+.62,.05,.79)
    for j,key in enumerate(ids):
        side = 1 if a.names[key].endswith('_r') else -1
        share = upper if 'upper' in a.names[key] else 1-upper
        lids[:,j] += (y*side>0)*share*close*(1-lids.sum(1))
    w[:,a.names.index('head')] += (w[:,ids]-lids).sum(1)
    w[:,ids] = lids
    w = np.maximum(0,w)
    mouth = g(h,-65+smile(y*1000),8)*fade(d,32,19)
    nostril = g(h,-44,5)*g(d,11,7)*fade(x,ex+.036,ex+.023)
    wet = g(d,31,16)*g(h,-1,7)*fade(x,ex+.016,ex+.010)
    inner = mouth*fade(x,ex+.029-.00039*d,ex+.022-.00039*d)
    rough = .55-.16*mouth-.15*g(d,0,21)*g(h,-33,21)-.09*g(h,36,26)-.12*wet
    c = 255-inner[:,None]*[129,159,127]-nostril[:,None]*[158,165,148]-wet[:,None]*[84,111,104]
    cx,cy,cz = v[t].mean(axis=1).T
    front = (cx>ex-.027)&(cz>ez-.111)&(abs(cy)<.067)
    inside = front&(abs(cy)<.024)&(abs(cz-ez+.065-.001*smile(cy*1000))<.004)&(cx<ex+.028-10*cy**2)
    uv = asuv('skin',.5+y/.21,(126-h)/292)
    add(a,v,t[front&~inside],w,c,0,rough,uv)
    add(a,v,t[inside],w,c*[.82,.64,.65],6,.36,uv)
    side = t[~front]
    A,B,C = v[side].transpose(1,0,2)
    chart = abs(np.cross(B-A,C-A)).argmax(1)
    ear = g(d,79,10)*g(h,-20,31)
    base = [168,104,75]+ear[:,None]*[8,-8,-4]+notch[:,None]*[36,19,10]
    base += (g(d,43,21)*g(h,-31,17))[:,None]*[16,1,1]
    coords = (.48+y*4,.43+x*3.1,.42-h*.0025)
    for i,(u,f) in enumerate(((0,2),(1,2),(1,0))):
        add(a,v,side[chart==i],w,base,0,rough,asuv('thread',coords[u],coords[f]))
    eyes(a)
    brows(a,v,t)
    crop(a,v,t)


def brows(a,v,t):
    for sign in (-1,1):
        def arc(u,f):
            rise = .015+.005*sin(pi*u)-.004*u+.0036*(sign<0)*sin(2.6*u+.18)
            z = rise+f*(.0042-.0029*u)*sin(.17+2.93*u)**.52
            y = sign*(.012+.046*u)
            yz = np.stack(np.broadcast_arrays(y,z),-1)
            x = cast(v,t,yz,np.array([0,0,a.eye[2]]))
            if x.min()<0:
                raise ValueError('brow beyond temple')
            return xyz(x+.00048,y,z+a.eye[2])
        u = np.linspace(0,1,25)[None,:]
        f = np.linspace(-1,1,5)[:,None]
        ridge = arc(u,f)
        ridge[...,0] += .00067*(1-f*f)
        tone = [55,32,26]+(f*f)[...,None]*[61,36,23]
        w = expression(a,ridge.reshape(-1,3),a.one('head')).reshape(*ridge.shape[:2],-1)
        grid(a,ridge,w,tone,1,.65,'hair',flip=sign<0)
        s = a.rng.uniform(.004,.925,71)
        h = a.rng.uniform(-1.3,.68,len(s))
        for p,q in zip(arc(s,h),arc(s+.07,h+1.05-1.3*s)):
            strand = np.array([p,(p+q)*.5+[.00154,0,.00115],q+[.00039,0,0]])
            tone = [45,28,21] if a.rng.random()<.93 else [161,147,121]
            thread(a,strand,[.00015,.00021,.00004],expression(a,strand,a.one('head')),tone,1,.61,3)


def crop(a,v,t):
    # A scalloped hairline under a bias-cut cap. Ray-fit only the exposed
    # band of hair; the gathered crown closes over the skull separately.
    origin = np.array([.009,0,a.eye[2]+.025])
    n = 80
    s = loop(n)[None,:]
    u = np.linspace(0,1,11)[:,None]
    low = np.interp(abs(s),[0,.38,.76,1.04,1.25,1.42,1.63,1.95,2.23,2.65,pi],
                    [.32,.28,.18,-.045,-.42,-.19,-.135,-.25,-.68,-.91,-.97])
    low += .043*sin(8*s+1.1)+.022*cos(16*s)-.071*g(s,-.27,.28)
    brim = .079+.422*cos(s)-.066*sin(s)-.018*sin(3*s)
    brim = np.maximum(brim,low+.125)
    def fit(angle):
        ray = xyz(cos(angle)*cos(s),cos(angle)*sin(s),sin(angle))
        radius = cast(v,t,ray,origin)
        if radius.max()>.17:
            raise ValueError('missed scalp')
        return ray,radius
    ray,r = fit(low+u*(brim+.09-low))
    flow = 25*s-4*u+1.7*sin(s*8+u)
    wave = .0029*cos(flow)+.0018*sin(41*s+5*u)
    hair = origin+ray*(r+.00062+fade(u,0,.48)*(.0074+wave)*(.98-.47*fade(u,.62,.92)))[...,None]
    hair[:,-1] = hair[:,0]
    silver = g(abs(s),1.26,.36)*(.52+.31*sin(17*s-3*u))
    color = [52,32,24]+silver[...,None]*[114,116,114]+wave[...,None]*2200
    grid(a,hair,'head',color,1,.69,'hair')
    grid(a,np.stack([hair[0]-.003*ray[0],hair[0]]),'head',color[0],1,.68,'hair')
    def sample(field,rows,cols):
        return np.stack([map_coordinates(c[:,:-1],[rows,cols],order=1,mode='grid-wrap')
                         for c in np.moveaxis(field,2,0)],axis=1)
    for j in range(165):
        col = (j%n)+a.rng.uniform(-.6,.6)
        f = np.linspace(0,1,7)
        idx = col+np.sign(col-44)*(f*2.15+.56*sin(f*5.4))
        rows = (j//n)*1.6+f*a.rng.uniform(3.9,6.1)
        lock = sample(hair,rows,idx)
        normal = sample(ray,rows,idx)
        lock += normal*(-.0013+.0044*sin(pi*f))[:,None]
        if j<n:
            lock[:3] -= unit(lock[3]-lock[0])*np.array([.011,.005,.002])[:,None]*a.rng.random()
        grey = a.rng.random()<.15+.54*g(abs(col-40),16,6)
        tone = np.array([158,151,134] if grey else [60,38,27])*a.rng.uniform(.73,1.19)
        rad = (.00037 if grey else .00111)*a.rng.uniform(.44,1.4)
        thread(a,lock,rad*np.array([.07,.42,.76,1,.9,.61,.41]),'head',tone,1,.61,3)
    # Cotton band, two edge cords, and the draw gathered behind the ear.
    k = np.array([-.034,-.025,-.002,.068,.142,.162,.178,.192])[:,None]
    ray,r = fit(brim+k)
    smooth = gaussian_filter1d(r,2,axis=1,mode='wrap')
    roll = np.array([.001,.008,.012,.011,.013,.014,.012,.009])[:,None]
    band = origin+ray*(np.maximum(smooth,r-.001)+roll+.0017*sin(6*s+9*k))[...,None]
    band[:,-1] = band[:,0]
    grid(a,band,'head',OAT+[10,8,2],2,.77,'cloth')
    for i in [2,4,5]:
        hem(a,band[i],a.one('head'),CORD if i==4 else OAT,.00104,n=4)
    f = np.linspace(0,1,18)[:,None]
    ray,r = fit(brim+.14+f*(pi/2-brim-.14))
    wrinkle = .0033*cos(21*s+3*f+1.85*sin(s*4))+.0015*sin(33*s-5*f)+.003*cos(s*8+7*f)
    puff = .014+.008*sin(pi*f)+(.008*fade(cos(s),.4,-1)+wrinkle)*(1-f)**.7
    crown = origin+ray*(gaussian_filter1d(r,1.8,axis=1,mode='wrap')+puff)[...,None]
    crown[...,0] -= .009*f
    crown[...,1] -= .006*f
    crown[0] = band[-1]
    crown[:,-1] = crown[:,0]
    grid(a,crown,'head',OAT+(wrinkle*(1-f))[...,None]*2100,2,.75,'cloth')
    knot = band[3,4]+[-.009,0,0]
    sphere(a,knot,[.014,.024,.014],'head',OAT,2,.73,16,9)
    for sign in (-1,1):
        length = .069 if sign<0 else .052
        t = np.linspace(0,1,14)[:,None]
        w = np.linspace(-1,1,6)[None,:]
        tail = knot+xyz(-.009-.016*sin(3*t)+.004*cos(5*w+4*t),
                        sign*(.043*t-.017*t*t)+w*(.009+.009*t),-length*t+.008*w*t)
        grid(a,tail,'head',OAT,2,.75,'cloth')
        grid(a,tail+[.0014,0,0],'head',OAT*.89,2,.75,'cloth',flip=True)
        hem(a,tail[-2],a.one('head'),CORD,.0011,False,n=4)
        q = np.linspace(-1,1,11)
        line = knot+xyz(-.014*cos(q*1.52),.007*sign+.007*q,.014*sin(q*1.52))
        thread(a,line,.005,'head',OAT*(.96+.05*sign),2,.77,5,tile='cloth')
    # Ends that missed the band curl back towards the temple and forehead.
    f = np.linspace(0,1,7)
    for j in range(28):
        col = a.rng.integers(24,56)
        start = hair[3,col]
        tangent = unit(hair[0,col+1]-hair[0,col-1])
        bend = a.rng.uniform(.003,.009)*sin(4.4*f)
        lock = mix(start,hair[0,col],f)+bend[:,None]*tangent
        lock += xyz(0,0,-.013*f*f)+unit(start-origin)*(.003*sin(pi*f)-.0011*cos(4*f))[:,None]
        shade = [170,156,132] if j%4==0 else [64,42,28]
        thread(a,lock,.00036*(1-.89*f),'head',shade,1,.65,3)
