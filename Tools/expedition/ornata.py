"""Phelsuma ornata. Drawn in mm; export in metres. +X nose, +Y right, +Z off the bark.

UV0: guarded skin charts. UV1: head influence or signed diagonal gait weight,
then tissue (0 trunk, 1 spectacle, 2/3 arms, 4..8 digits I..V). Vertex RGB is
local up in the rest tangent frame, A is access to indirect light.
"""
import argparse
from pathlib import Path
import numpy as np
from numpy import cos, sin, pi, exp
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
from PIL import Image
from assets import Assets, block, mesh


BOOK = {'skin': (0,0,2048,704), 'eye': (0,704,320,320),
        'arm': (320,704,656,320), 'leg': (976,704,656,320),
        'toe': (1632,704,208,320), 'rostrum': (1840,704,208,320)}
GUTTER = 14
# Longitudinal stations spend more of the chart on the face than on the tail.
STATIONS = [-78,-20,14,31.6]
SHEET = [0,.302,.661,1]
# x, lateral sweep, half-width, ventral and dorsal edges.
SECTIONS = [(-78,6,.085,.68,.85),(-77.7,6.12,.32,.49,1.08),(-74,7.7,.73,.15,1.61),
            (-68,8.5,1.21,.04,2.4),(-60,6.3,1.76,.09,3.54),(-48,-.6,2.42,.12,4.78),
            (-38,-4.1,3.01,.16,5.91),(-30,-4,3.57,.29,7.04),(-23,-2.87,3.92,.58,7.7),
            (-19,-2.0,4.37,.87,8.21),(-16,-1.34,5.14,1.18,8.68),(-13,-.7,5.58,1.32,9.19),
            (-9,.07,5.59,1.19,9.72),(-3,.72,6.39,.94,10.48),(2,.87,6.6,.98,10.87),
            (7,.68,5.87,1.21,10.72),(11,.19,5.54,1.6,10.59),(14,0,4.79,1.94,10.15),
            (15.8,0,4.6,2.17,10.11),(18,0,5.17,2.54,10.72),(20.3,0,5.84,2.99,11.38),
            (22,0,5.87,3.4,11.75),(24,0,5.35,3.89,11.66),(26,0,4.57,4.29,11.09),
            (28.5,0,3.76,4.83,10.13),(30,0,3.18,5.33,9.52),(31,0,2.49,5.89,9),
            (31.46,0,1.43,6.57,8.29),(31.6,0,.19,7.23,7.55)]
PROFILE = PchipInterpolator(np.asarray(SECTIONS)[:,0],np.asarray(SECTIONS)[:,1:])


def xyz(*a):
    return np.stack(np.broadcast_arrays(*a),-1)


def fade(a,b,x):
    k = np.clip((x-a)/(b-a),0,1)
    return k*k*(3-2*k)


def chart(name,u,v):
    x,y,w,h = BOOK[name]
    return (xyz(u,v)*(np.array([w,h])-2*GUTTER)+[x+GUTTER,y+GUTTER])/[2048,1024]


def features(x,b):
    lip = b - (1.91-.17*fade(20,23,x)-.10*fade(26,31.6,x)+.026*sin(1.3*x)+.012*sin(4.3*x))
    ear = np.hypot((x-18.96+.46*(b-1.6))/.48,(b-1.6)/.183)
    nare = np.hypot((x-29.86+.5*(b-.91))/.39,(b-.91)/.136)
    socket = np.hypot((x-24.28)/2.58,(b-1.09)/.56)
    return lip,ear,nare,socket


def trunk(x,a):
    sweep,w,low,high = np.moveaxis(PROFILE(x),-1,0)
    b = abs(a)
    lip,ear,nare,socket = features(x,b)
    skull = fade(17,21,x)*fade(31.6,31.1,x)
    tail = fade(-17,-31,x)*fade(-78,-73,x)
    scale = 1-.13*skull-.14*fade(12,-2,x)*fade(-21,-10,x)
    # Broad chin, crown above each orbit, rolled upper labials overhanging a fine cleft.
    y = w*np.sign(a)*np.maximum(0,sin(b))**scale
    z = .5*(high+low+(high-low)*np.sign(cos(b))*abs(cos(b))**(.92-.08*skull))
    roll = .113*exp(-((lip+.089)/.075)**2) - .125*exp(-(lip/.045)**2)
    ridge = .43*exp(-((socket-.78)/.38)**2)*fade(1.35,.61,b)
    ridge += .16*exp(-((x-26.8)/2.7)**2)*cos(6*b)*fade(.79,0,b)
    wrinkle = sin(6.7*x+.84*sin(4*b))*.061*exp(-((x-15)/2.4)**2)*fade(.83,1.8,b)
    annulus = .037*cos(4.44*x+.48*cos(3*b))*tail
    # Wrap the skin over the scapula and pelvic girdle before the leg roots.
    shoulder = exp(-((x-10.61)/2.94)**2-((b-1.47)/.48)**2)
    hip = exp(-((x+13.71)/3.45)**2-((b-1.48)/.54)**2)
    relief = (skull*roll+ridge-.34*exp(-(nare/.81)**2)+.087*exp(-((nare-1.25)/.38)**2)
              -.22*exp(-ear**2)+wrinkle+annulus+.69*shoulder+.84*hip)
    y += relief*sin(a)
    z += relief*cos(a)
    x = x+.15*roll*fade(27,30,x)-.18*fade(26,30,x)*fade(0,.27,lip)*fade(31.6,31.1,x)
    return xyz(x,y+sweep,z)


class Animal:
    def __init__(self):
        self.parts = []
        self.count = 0

    def loft(self,p,uv,drive,tag,access=1.,front_cut=None):
        # Duplicate texture cuts only. Fan tiny end sections shut.
        rows,cols,_ = p.shape
        p[:,-1] = p[:,0]
        attrs = np.concatenate((p,uv,xyz(drive,tag,access+0*p[...,2])),-1)
        caps = attrs[[0,-1],:-1].mean(axis=1)
        data = np.vstack((attrs.reshape(-1,8),caps))
        lo = np.arange(cols-1)
        hi = lo+(rows-1)*cols
        faces = np.vstack((mesh.grid(rows,cols),xyz(lo,lo+1,len(data)-2),xyz(hi+1,hi,len(data)-1)))
        if front_cut is not None:
            # Beyond this section, unwrap looking straight at the nose. Keep
            # the last ring of the cylindrical chart for its upstream faces.
            split = cols*front_cut
            ring = data[split:split+cols].copy()
            use = (faces >= split) & (faces.min(1,keepdims=True) < split) & (faces < split+cols)
            faces[use] += len(data)-split
            tip = np.r_[split:rows*cols,len(data)-1]
            data[tip,3:5] = chart('rostrum',.5+data[tip,1]/5.8,.5-(data[tip,2]-7.45)/9.4)
            data = np.vstack((data,ring))
        a,b,c = data[faces,:3].transpose(1,0,2)
        if (np.cross(b-a,c-a)*a).sum() < 0:
            faces = faces[:,[0,2,1]]
        self.parts.append((data,faces+self.count))
        self.count += len(data)

    def write(self,lib):
        v,t = [np.concatenate(k) for k in zip(*self.parts)]
        p = (v[:,:3]*.001).astype('f')
        uv = v[:,3:5].astype('f')
        pos,index = np.unique(p,axis=0,return_inverse=True)
        index = index.reshape(-1)
        a,b,c = p[t].transpose(1,0,2)
        e,f = b-a,c-a
        n = mesh.unit(mesh.accum(len(pos),index[t],mesh.unit(np.cross(e,f))))[index]
        # Match mesh.encode's oriented tangent, including the mirrored left limbs.
        # Rotating the sampled normal about this axis follows the turning skull.
        a,b,c = uv[t].transpose(1,0,2)
        du,dv = b-a,c-a
        sign = np.sign(du[:,0]*dv[:,1]-dv[:,0]*du[:,1])[:,None]
        tangent = mesh.accum(len(p),t,mesh.unit((e*dv[:,1:]-f*du[:,1:])*sign))
        tangent -= n*(n*tangent).sum(1,keepdims=True)
        bad = (tangent*tangent).sum(1) < 1e-10
        base = np.zeros_like(n[bad])
        base[:,0] = 1
        base[abs(n[bad,0])>.9] = (0,1,0)
        tangent[bad] = base-n[bad]*(base*n[bad]).sum(1,keepdims=True)
        tangent = mesh.unit(tangent)
        bitan = mesh.accum(len(p),t,mesh.unit((f*du[:,:1]-e*dv[:,:1])*sign))
        cross = np.cross(n,tangent)
        flip = np.where((cross*bitan).sum(1)<0,-1,1)
        # Rotation axes are pseudovectors: reverse on a left-handed UV frame.
        axis = xyz(tangent[:,2]*flip,cross[:,2],n[:,2]*flip)
        tint = np.column_stack((axis*.5+.5,v[:,7]))
        lib.add('SM_Ornata','M_Ornata',p,t,uv=uv,uv1=v[:,5:7],c=tint,n=n)


def spine(body):
    stations = np.r_[np.linspace(-78,-20,51,endpoint=False),np.linspace(-20,14,41,endpoint=False),
                     np.linspace(14,28,38,endpoint=False),np.linspace(28,31,19,endpoint=False),
                     31,31.15,31.29,31.4,31.49,31.56,31.6]
    x,a = np.meshgrid(stations,np.linspace(-pi,pi,59),indexing='ij')
    # Spend more angular samples on the narial pit and overhanging labial.
    face = np.r_[np.linspace(0,.71,6,endpoint=False),np.linspace(.71,1.11,7,endpoint=False),
                 np.linspace(1.11,1.53,4,endpoint=False),np.linspace(1.53,1.85,5,endpoint=False),
                 np.linspace(1.85,pi,8)]
    a += fade(23,29,x)*(np.r_[-face[:0:-1],face]-a)
    p = trunk(x,a)
    access = .64+.36*fade(.15,4,p[...,2])
    for joint in (-14,11):
        access -= .27*exp(-((x-joint)/3.2)**2-((abs(a)-1.77)/.58)**2)
    body.loft(p,chart('skin',np.interp(x,STATIONS,SHEET),.5+a/(2*pi)),fade(11.9,19.5,x),0,access,
              front_cut=np.searchsorted(stations,31))


def spectacle(body,side):
    # Clear convex spectacle, recessed annulus and raised, immobile ciliary rim.
    # Last rings bury into the cheek. No floating sclera or painted catchlight.
    r,h = np.asarray([(.068,1.53),(.31,1.51),(.61,1.445),(.93,1.33),(1.2,1.18),(1.45,.99),
                      (1.63,.795),(1.75,.65),(1.81,.56),(1.86,.50),(1.90,.57),(1.94,.72),
                      (2.03,.82),(2.14,.86),(2.25,.84),(2.38,.75),(2.51,.60),(2.64,.36),
                      (2.74,.01),(2.78,-.56),(2.77,-1.7),(2.63,-2.52)]).T
    r,a = np.meshgrid(r,np.linspace(-pi,pi,41),indexing='ij')
    normal = np.array([.30,.843,.447]); normal /= np.linalg.norm(normal)
    up = np.cross(normal,[1.,0.,0.]); up /= np.linalg.norm(up)
    front = np.cross(up,normal)
    brow = fade(1.83,2.5,r)
    x = .933*r*cos(a)
    z = r*sin(a)*(.836-.043*brow)+.074*x*brow
    depth = .89*h[:,None]+brow*(.195*sin(a)-.14*cos(2*a)+.065*sin(3*a+.26))
    p = [24.17,4.61,9.47]+xyz(x,depth,z)@np.stack([front,normal,-up])
    p[...,1] *= side
    # Allocate radial arc length for the steep turn into the socket.
    arc = r.copy()
    arc[10:13] = np.array([1.895,1.975,2.067])[:,None]
    arc[-5:] = np.array([2.74,3.04,3.48,4.11,4.67])[:,None]
    uv = chart('eye',.5+arc*cos(a)/9.6,.5-arc*sin(a)/9.6)
    body.loft(p,uv,1,1,1-.42*exp(-((r-1.86)/.13)**2))


def toe(body,palm,side,pair,digit):
    # A reduced inner digit; the other phalanges open into broad adhesive fans.
    angle = [-.79,-.08,.46,.98,1.69][digit] + .121*side*pair+.047*sin(digit*3.6+side)
    length = [2.79,4.29,5.25,5.08,3.94][digit]*(1.1 if pair < 0 else 1)
    size = [.72,.94,1.,1.02,.92][digit]
    row = np.array([(0,.19,.64,.19),(.11,.405,.60,.31),(.22,.415,.55,.31),(.34,.32,.48,.29),
                    (.43,.285,.44,.255),(.51,.32,.38,.255),(.59,.43,.306,.255),(.69,.55,.24,.24),
                    (.78,.595,.225,.225),(.86,.566,.21,.21),(.92,.48,.20,.2),(.965,.34,.19,.19),
                    (.991,.19,.176,.151),(1,.052,.17,.061)])
    u,a = np.meshgrid(row[:,0],np.linspace(-pi,pi,13),indexing='ij')
    w,z,h = row[:,1:].T[:,:,None]
    along = .66+length*u
    pad = fade(.5,.72,u)*fade(1,.96,u)
    across = (.31*sin(pi*u)*sin(2.4*digit+side)+size*w*(1+.07*pad)*sin(a))
    height = z+h*cos(a)-.102*pad
    p = xyz(palm[0]+pair*(along*cos(angle)-across*sin(angle)),
            palm[1]+side*(along*sin(angle)+across*cos(angle)),np.maximum(0,height))
    body.loft(p,chart('toe',u,.5+a/(2*pi)),side*pair,digit+4,.56+.42*fade(0,.51,p[...,2]))


def limb(body,side,pair):
    front = pair == 1
    # Shoulder/hip, extensor, bent elbow/knee, flexor, wrist, palm. Draw one
    # continuous soft outline; the larger hind limb folds forward at the knee.
    path = np.array([(11.6,3.45,5.27,.98,.89),(10.53,5.58,5.28,1.91,1.79),
                     (9,7.12,5.15,1.88,1.73),(8,9.05,4.85,1.58,1.59),
                     (8.53,11.02,4.24,1.51,1.5),(10.27,12.41,3.33,1.72,1.56),
                     (12.52,13.43,1.91,1.31,1.12),(14,14.01,1.04,1.02,.84),
                     (15.48,14.56,.67,1.46,.56),(16.46,14.91,.58,1.13,.42),
                     (16.88,15.07,.61,.27,.12)] if front else
                    [(14,2.58,5.38,1.33,1.16),(12.98,5.1,5.4,2.47,2.14),
                     (11.41,7.49,5.42,2.54,2.25),(10.43,9.84,5.15,2.01,1.91),
                     (11.21,12.28,4.54,1.74,1.73),(13.67,13.71,3.47,2.05,1.88),
                     (16.68,14.42,2.05,1.47,1.31),(18.12,14.99,1.09,1.06,.87),
                     (19.65,15.85,.71,1.54,.59),(20.68,16.33,.63,1.2,.51),
                     (21.12,16.55,.65,.32,.15)])
    station = np.arange(len(path))
    path[:,0] += 1.86*side*fade(1,8,station)
    path[:,1] += .79*side*pair*fade(1,6,station)
    path[:,2] += (.32+.25*side*pair)*exp(-((station-2.42)/1.52)**2)
    if not front:
        path[:,1] -= .94*side*fade(7,0,np.arange(len(path)))
    q = np.r_[np.linspace(0,7,28,endpoint=False),np.linspace(7,10,11)]
    curve = CubicSpline(np.arange(len(path)),path,bc_type='natural')
    x,y,z,w,h = curve(q).T[:,:,None]
    dx,dy = curve(q,1)[:,:2].T[:,:,None]
    s,a = np.meshgrid(q,np.linspace(-pi,pi,21),indexing='ij')
    # Extensor ridge and a soft compression fold on the inside of the joint.
    tendon = .123*cos(3*a+.66*s)*exp(-((s-4.9)/1.26)**2)
    knuckle = .105*cos(4*a-.65)*exp(-((s-8.6)/.62)**2)
    fold = -.16*exp(-((s-3.1)/.32)**2)*fade(.4,1.,-sin(a))
    muscle = tendon+knuckle+fold+.22*exp(-((s-1.3)/.93)**2)*fade(.2,1.,cos(a))
    k = (w+muscle)*sin(a)/np.hypot(dx,dy)
    p = xyz(pair*(x-k*dy),side*(y+k*dx),z+(h+muscle*.54)*cos(a))
    # The short, tight inside elbow needs a plateau: never shear its opposing
    # creases through one another on the return stroke. Hind knees are wider.
    reach = (.4*fade(1.2,3.5,s)+.6*fade(4.3,7.15,s)) if front else fade(.9,7.15,s)
    drive = side*pair*reach
    body.loft(p,chart('arm' if front else 'leg',s/10,.5+a/(2*pi)),drive,2 if front else 3,
              (.61+.39*fade(.7,2.8,s))*(.67+.33*fade(0,1.5,p[...,2])))
    for digit in range(5):
        toe(body,path[8,:2]*[pair,side],side,pair,digit)


def mix(a,b,f):
    return a+(np.asarray(b,dtype='f')-a)*np.clip(f,0,1)[...,None]


def granules(x,y,rng):
    # Stagger the rows and let each chromatophore follow its own scale edge.
    i,j = np.mgrid[int(x.min())-3:int(x.max())+4,int(y.min())-3:int(y.max())+4]
    seeds = xyz(i,j+.5*(i%2)).reshape(-1,2)
    seeds += rng.uniform(-.255,.255,seeds.shape)
    d,idx = cKDTree(seeds).query(xyz(x,y),k=2)
    d = d.astype('f')
    seam = fade(.27,.025,d[...,1]-d[...,0])
    crown = np.maximum(0,1.-1.48*d[...,0]**2)
    scatter = rng.standard_normal(len(seeds)).astype('f')[idx[...,0]]
    return seam,crown,scatter


def muzzle(x,a,rng):
    # On a rounded nose an angular lattice collapses at the pole. Instead place
    # individual granules in surface mm; sample the nearest two in 3D.
    seeds = []
    for station in np.r_[np.arange(24,30.9,.27),30.96,31.12,31.25,31.36,31.44,31.51,31.56,31.6]:
        width = PROFILE(station)[1]
        count = round(2*pi*width/.337)
        arc = (np.arange(count)+rng.uniform(-.24,.24,count)+rng.random())*(2*pi/count)-pi
        arc = (arc+pi)%(2*pi)-pi
        seeds.append(trunk(station+min(.06,(31.6-station)*.3)*rng.uniform(-1,1,count),arc))
    seeds = np.vstack(seeds)
    d,idx = cKDTree(seeds).query(trunk(x,np.clip(a,-pi,pi)),k=2)
    seam = fade(.084,.009,d[...,1]-d[...,0])
    crown = np.maximum(0,1.-16*d[...,0]**2)
    scatter = rng.standard_normal(len(seeds))[idx[...,0]]
    return seam,crown,scatter


def dorsal(x,a,cloud,mottle,spot):
    # Three longitudinal chains, not a tiled rosette. Coalesce into streaks
    # towards the pelvis and an interrupted line on the original tail.
    b = abs(a)
    ox = x+.13*spot+.19*mottle+.27*cloud
    oa = a+.018*spot+.022*mottle+.044*cloud
    marks = np.zeros_like(x)
    for row in (-1,0,1):
        lane = row*(.595+.063*sin(.32*x+.8))+ .058*sin(.57*x+row)
        along = ox+1.12*row+.38*sin(ox*.41+row)+.54*cos(ox*.73+row)
        width = (.133+.036*sin(.71*ox+row)+.037*fade(-17,-6,x))*(1.14 if not row else 1.)
        gap = sin(.79*along)**2*(1.25+.56*cos(.26*x-1.6*row))
        fleck = fade(1.15,.74,((oa-lane)/width)**2+gap)
        marks = np.maximum(marks,fleck*fade(-24,-16,x)*fade(15-2*abs(row),10,x))
    thread = abs(oa-.058*cos(.48*ox))-.082*cos(ox*1.14)
    marks = np.maximum(marks,fade(.192,.084,thread)*fade(-63,-34,x)*fade(-11,-18,x))
    # Crown medallion and the transverse blaze between the eyes and nares.
    blaze = np.hypot((ox-27.38+.96*abs(oa))/.72,oa/.95)
    star = np.hypot((ox-21.92+1.82*abs(oa))/1.61,oa/.37)
    marks = np.maximum(marks,fade(1.08,.88,np.minimum(blaze,star)))
    marks = np.maximum(marks,fade(.195,.082,abs(oa)+.044*sin(ox*2.7))*fade(11,14,x)*fade(21,19,x))

    shade = .33+.18*cloud+.093*spot+.14*sin(x*.31+b*2.6)
    color = mix([49,132,91],[151,193,80],shade+.35*fade(-23,-58,x))
    turquoise = mix([32,114,124],[86,197,174],.57+.15*spot+.19*cloud+.22*cos(b*3.1))
    color = mix(color,turquoise,.22+.76*fade(-28,15,x)+.24*sin(2.9*b+.24*x))
    ochre = fade(10,20,x)*fade(29,24,x)*fade(1.26,.71,b)
    color = mix(color,[142,97,54],ochre*(.87+.22*cloud))
    color = mix(color,[61,178,177],fade(22,25,x)*fade(1.29,.82,b))
    # Faint segmented tail. Preserve a clear pale ventral field under the jaw.
    bars = cos(4.44*x+.48*cos(3*b))
    color *= (1+fade(-17,-38,x)*(.093*bars+.089*cos(1.37*x+.69*cos(3*b))))[...,None]
    edge = b+.03*spot+.043*mottle+.038*cloud
    color = mix(color,mix([148,178,130],[230,223,174],.61+.16*spot),fade(1.64,2.38,edge))
    color = mix(color,mix([138,34,28],[212,57,38],.61+.31*cloud+.14*spot),marks)

    # Charcoal and cream lateral ribbons; the dark canthus runs into the eye.
    path = edge-.14*cos(.221*x-.90)+.30*fade(16,25,x)
    mask = fade(-29,-4,x)*fade(31,29,x)
    ink = mix([27,31,26],[86,58,42],.42+.26*spot+.29*cloud)
    color = mix(color,ink,mask*fade(.33,.226,abs(path-1.39)))
    color = mix(color,[213,215,166],mask*fade(.144,.078,abs(path-1.118))*fade(24,21,x))
    color = mix(color,[208,219,174],mask*fade(.158,.048,abs(path-1.72)))
    freckles = fade(1.12,1.66,spot+.63*cloud)*fade(1.115,1.37,b)*fade(2.04,1.68,b)*fade(10,4,x)
    color = mix(color,[157,213,181],freckles)
    lip,ear,nare,socket = features(x,b)
    labial = fade(18,21,x)
    color = mix(color,[218,214,155],labial*fade(.31,.11,abs(lip+.052)))
    color = mix(color,[56,42,29],labial*fade(.044,.012,abs(lip+.009*mottle))*(.91+.067*spot))
    color = mix(color,[84,166,156],fade(1.23,.87,socket))
    port = np.minimum(ear,nare)
    color = mix(color,[180,158,99],fade(1.38,.93,port)*(.62+.16*spot))
    color = mix(color,[26,25,20],fade(1.02,.46,port))
    return mix(color,[189,180,131],fade(31.52,31.60,x))


def paint(name,seed,atlas_rgb):
    rng = np.random.default_rng(seed)
    _,_,w,h = BOOK[name]
    v,u = np.mgrid[:h,:w].astype('f')+.5
    u = (u-GUTTER)/(w-2*GUTTER)
    v = (v-GUTTER)/(h-2*GUTTER)
    a = (v-.5)*2*pi

    def noise(step):
        source = rng.standard_normal((h//step+4,w//step+4)).astype('f')
        return map_coordinates(source,[(v*h+GUTTER)/step+1,(u*w+GUTTER)/step+1],mode='reflect')

    cloud,mottle,grain = noise(33),noise(8),noise(2)
    if name == 'skin':
        x = np.interp(u,SHEET,STATIONS).astype('f')
        # Compress the longitudinal rows on the muzzle, stretch down the tail.
        local = np.interp(x,[-78,-40,-20,13,25,31.6],[0,105,167,284,321,337]).astype('f')
        seam,crown,spot = granules(local+.18*mottle,v*115+.29*cloud,rng)
        nose = x > 24.7
        mask = fade(24.7,26,x[nose])
        for field,shaped in zip((seam,crown,spot),muzzle(x[nose],a[nose],rng)):
            field[nose] += (shaped-field[nose])*mask
        # Two offset rows of enlarged scales flank the mouth.
        lip = features(x,abs(a))[0]
        labials = fade(19,22,x)*fade(.146,.073,abs(abs(lip)-.137))
        plate = cos(7.7*x+.39*sin(2.6*x)+.28*mottle+2.7*(lip>0))
        seam += labials*(fade(-.51,-.99,plate)-seam)
        crown += labials*(.56+.37*plate-crown)
        spot *= 1-.6*labials
        color = dorsal(x,a,cloud,mottle,spot)
        finish = fade(-78,-74,x)*fade(31.59,31.41,x)*fade(pi,2.77,abs(a))
    elif name == 'rostrum':
        # A separate frontal chart carries the mouth uninterrupted across
        # the pole. Meet the cylindrical painting along its actual seam.
        y,z = (u-.5)*5.8,7.45-(v-.5)*9.4
        seam,crown,spot = granules(y*3.1,z*3.8,rng)
        line = z-7.22+.048*cos(1.37*y)+.015*mottle
        plate = cos(7.5*y+.14*mottle+2.7*(line>0))
        lip = fade(.34,.14,abs(abs(line)-.26))
        seam += lip*(fade(-.51,-.99,plate)-seam)
        crown += lip*(.56+.37*plate-crown)
        color = mix([213,208,150],[69,169,152],fade(.42,1.3,line+.073*spot))
        color = mix(color,[54,44,28],fade(.108,.029,abs(line)))
        angle = np.linspace(-pi,pi,1601)
        edge = trunk(np.full_like(angle,31.),angle)
        dist,idx = cKDTree(edge[:,1:]).query(xyz(y,z))
        coord = chart('skin',np.interp(31.,STATIONS,SHEET),.5+angle[idx]/(2*pi))*[2048,1024]-.5
        sample = xyz(*[map_coordinates(channel,coord[...,::-1].transpose(2,0,1),order=1)
                       for channel in atlas_rgb.transpose(2,0,1)])
        finish = fade(0,.27,dist)
        color = mix(sample,color,finish)
    elif name == 'eye':
        x,y = (u-.5)*9.6,(v-.5)*9.6
        radius,angle = np.hypot(x,y),np.arctan2(y,x)
        seam,crown,spot = granules(x*5,y*5,rng)
        rays = .18*sin(97*angle+3*radius)+.13*sin(143*angle+1.6*sin(27*angle))+.08*grain
        filaments = sin(17*angle+.73*mottle+sin(radius*8))
        iris = mix([50,33,16],[200,152,69],.54+rays+.12*mottle+.11*filaments-.14*cos(17*radius))
        iris = mix(iris,[12,12,10],fade(1.57,1.76,radius))
        color = mix([8,10,9],iris,fade(1.073,1.116,radius+.012*grain+.034*cos(2*angle)))
        rim = mix([48,116,122],[106,194,182],.52+.19*spot+.35*cloud)
        rim = mix(rim,[217,180,90],fade(.127,.055,abs(radius-2.096+.034*spot+.049*sin(angle*3)))*(.74+.13*cloud))
        color = mix(color,rim,fade(1.91,2.005,radius))
        finish = fade(1.91,2.05,radius)
    else:
        finger = name == 'toe'
        seam,crown,spot = granules(u*(24 if finger else 73)+.25*cloud,v*(13 if finger else 37),rng)
        fleck = spot+.67*mottle+.54*cloud+.43*sin(35*u+2*cos(a))
        color = mix([62,116,87],[132,180,118],.45+.22*cloud+.19*spot)
        color = mix(color,[30,60,55],fade(.79,1.72,fleck))
        color = mix(color,[112,189,172],fade(-.69,-1.6,fleck))
        color = mix(color,[192,185,131],fade(1.43,2.58,abs(a)))
        color = mix(color,[166,143,91],.78*fade(.61,1.,u)+(.31 if finger else 0))
        if finger:
            # Pale adhesive lamellae turn up just around the edge of each pad.
            pad = fade(.43,.69,u)
            ribs = cos(172*u+2.3*cos(a))
            adhesive = pad*fade(.98,1.92,abs(a))
            color = mix(color,[193,172,137],pad*.37+.59*adhesive)
            color *= (1+.048*sin(57*u)+.148*ribs*adhesive)[...,None]
            seam *= 1-.74*pad
            spot *= 1-.67*pad
            crown += adhesive*(.45+.49*ribs-crown)
        finish = fade(pi,2.8,abs(a))
    color *= (1.+finish*(.044*cloud+.025*grain+.038*spot+.041*crown-.14*seam))[...,None]
    rough = .515+.024*grain+.038*spot+.079*seam-.054*crown
    if name == 'skin':
        rough -= .068*fade(-17,22,x)*fade(2.2,1.2,abs(a))
    if name == 'eye':
        rough = .117+(rough-.117)*finish
    relief = finish*(.52*crown-.32*seam+.04*grain+.035*spot)
    dv,du = np.gradient(gaussian_filter(relief,.72))
    detail = xyz(.5-.435*du,.5-.435*dv,np.clip(rough,.11,.76))
    return np.clip(color,0,255).astype('uint8'),np.clip(255*detail+.5,0,255).astype('uint8')


def atlas(lib):
    pigment = np.empty((1024,2048,3),np.uint8)
    relief = np.empty_like(pigment)
    for i,(name,(x,y,w,h)) in enumerate(BOOK.items()):
        pigment[y:y+h,x:x+w],relief[y:y+h,x:x+w] = paint(name,8703+i,pigment)
    for name,data,mode in [('T_Ornata',pigment,'color'),('T_OrnataRelief',relief,'data')]:
        Image.fromarray(data).save(lib.d/(name+'.png'))
        lib.texture(name,mode)


def build(lib):
    animal = Animal()
    spine(animal)
    for side in (-1,1):
        spectacle(animal,side)
        for pair in (-1,1):
            limb(animal,side,pair)
    animal.write(lib)
    atlas(lib)
    shaders = Path(__file__).parent/'shaders'
    skin = block('Granules, labials and spectacle',(shaders/'ornata.hlsl').read_text(),
                 'Albedo Nrm Rough Spec Cavity',Chart='UV',Rig='UV1',Axis='Vertex',Access='Alpha',
                 Pigment='T_Ornata',Relief='T_OrnataRelief',Lookout='S:0',Strike='S:0')
    gait = block('Gular pump and diagonal steps',(shaders/'ornata_gait.hlsl').read_text(),'Bend',
                 Rig='UV1',Breath='S:0',Lookout='S:0',Cycle='S:0',Stride='S:0',Strike='S:0')
    lib.material('M_Ornata',skin,gait,instance=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    library = Assets(parser.parse_args().out)
    build(library)
    library.commit()
