"""Caesio teres and Acanthurus triostegus. Metres, facing +X.

The drawing coordinates s and z are fractions of total length measured
back from the snout and up from the centreline. UV0 indexes the shared
skin; UV1 carries station of flex and signed pectoral reach. RGB is a
linear multiplier, A the roughness of the local wet surface.
"""
import argparse
from math import tau
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates
from PIL import Image
from assets import Assets, block, mesh


SKIN = '''
float3 pigment = Texture2DSample(Scales,ScalesSampler,Chart).rgb;
float2 slope = Texture2DSample(Relief,ReliefSampler,Chart).rg * 2.0 - 1.0;
Nrm = normalize(float3(slope,1.0));
Rough = Film;
Spec = 0.32 + 0.13 * saturate(1.0 - Film * 2.0);
return pigment * Tissue.rgb;
'''

BEND = '''
float phase = Seconds * 11.4 + dot(Centre.xyz,float3(0.023,0.037,0.013));
float q = Fins.x;
float sweep = 1.6 * q*q * sin(phase - 1.65*q);
float scull = 0.24 * Fins.y * sin(phase + 0.81);
return mul(float3(0.0,sweep+scull,0.0),GetLocalToWorld3x3(Parameters));
'''

# Station, dorsal margin, belly margin, half breadth.
PROFILES = (
    [(0,.002,.002,0),(.005,.012,-.009,.013),(.023,.026,-.028,.024),
     (.060,.047,-.050,.036),(.112,.070,-.068,.048),(.19,.094,-.089,.059),
     (.26,.105,-.099,.062),(.333,.108,-.103,.061),(.434,.101,-.096,.055),
     (.545,.084,-.077,.042),(.65,.055,-.052,.029),(.719,.036,-.034,.018),
     (.753,.031,-.029,.014),(.775,.031,-.029,.009),(.792,.022,-.021,.004),
     (.8,.001,.001,0)],
    [(0,-.055,-.055,0),(.006,-.043,-.063,.014),(.023,-.029,-.073,.022),
     (.055,.004,-.083,.028),(.104,.069,-.106,.037),(.158,.129,-.134,.05),
     (.226,.177,-.16,.061),(.31,.201,-.181,.070),(.4,.207,-.19,.072),
     (.51,.193,-.178,.065),(.61,.151,-.147,.052),(.69,.100,-.101,.035),
     (.753,.059,-.060,.021),(.793,.050,-.049,.016),(.821,.048,-.047,.010),
     (.839,.04,-.04,.005),(.852,0,0,0)]
)
EYES = ((.092,.023,.025),(.158,.086,.0255))
LENGTH = (.26,.17)


def smooth(lo, hi, x):
    u = np.clip((x-lo)/(hi-lo),0.,1.)
    return u*u*(3.-2.*u)


def soft(x):
    return np.exp(-x*x)


def paint(rgb, swatch, amount):
    rgb += (np.asarray(swatch, np.float32)-rgb)*amount[...,None]


def mouth(i,s):
    return (-.055-.008*(1.-np.exp(-s/.021))+.048*s if i else
            .002-.019*(1.-np.exp(-s/.027))+.065*s)


def operculum(i,z):
    if i:
        return .263-.045*((z+.004)/.126)**2+.028*z
    return .205-.036*((z-.006)/.080)**2+.10*z


def scales(i):
    """Two independent flank paintings. Height is converted to shallow relief."""
    v,u = (np.mgrid[:1024,:2048].astype('f')+.5)/2048
    s = (u-.042)/.99
    z = (.25-v)/.90
    rng = np.random.default_rng(905+i)

    def noise(n):
        grid = rng.standard_normal((n//2,n),dtype='f')
        return map_coordinates(grid,[v*n,u*n],order=1,mode='wrap')

    fleck = noise(765)
    mottling = noise(34)+.65*noise(87)+.33*noise(212)
    edge = noise(205)*.00072 + .00028*fleck
    x = s + .0013*mottling + edge
    y = z + .0011*mottling + edge
    ink = np.empty((*u.shape,3),'f')
    # Countershading, with a second cool line along the mirror of the belly.
    if i:
        ink[:] = [193,198,177]
        paint(ink,[205,218,216],smooth(.01,-.116,y))
        paint(ink,[172,177,106],smooth(.017,.170,y))
        paint(ink,[206,184,63],smooth(.10,.205,y)*.84)
        paint(ink,[174,179,156],smooth(.2,.07,x)*.58)
        paint(ink,[176,189,145],smooth(.60,.83,s)*.37)
        # Bars are individual tapered strokes, not periodic stripes. The
        # eye stripe follows the slope of the snout; the last is a saddle.
        bars = ((.158,.013,.251,-.048,.086),(.268,.017,.041,-.028,.048),
                (.421,.020,.082,-.198,.135),(.568,.019,.105,-.172,.119),
                (.699,.014,.026,-.103,.068),(.797,.012,-.04,-.007,.014))
        for k,(at,w,tilt,low,mid) in enumerate(bars):
            centre = at + tilt*(z-mid) - (.009 if k else .005)*((z-mid)/.153)**2
            width = w*(.45+.55*smooth(low,mid,z))*(1.+.065*mottling)
            dist = abs(s+edge-centre)-width
            bar = smooth(.004,-.003,dist)*smooth(low-.008,low+.014,y)
            paint(ink,[120,139,112],.45*smooth(.008,.002,dist)*smooth(low-.01,low+.01,y))
            paint(ink,[24,30,32],bar*(.97-.16*smooth(mid,low,y)))
        line = .126-.12*smooth(.32,.815,s)
    else:
        ink[:] = [53,139,194]
        paint(ink,[30,104,181],smooth(.004,.070,y))
        paint(ink,[21,72,128],smooth(.067,.113,y))
        paint(ink,[74,164,203],soft((y+.002)/.018)*.61)
        paint(ink,[166,201,220],smooth(-.004,-.055,y))
        paint(ink,[206,215,217],smooth(-.044,-.102,y))
        paint(ink,[91,111,137],smooth(.138,.01,s)*smooth(.018,-.003,y)*.68)
        cut = y-.122+.36*(x-.426)+.17*(x-.45)**2
        paint(ink,[93,164,117],smooth(-.029,.007,cut))
        paint(ink,[237,196,28],smooth(-.008,.015,cut))
        paint(ink,[194,153,22],smooth(.041,.105,cut)*.53)
        axil = ((s-.231+.30*z)/.012)**2+((z+.004)/.018)**2
        paint(ink,[11,23,35],smooth(1.3,.52,axil))
        line = .067-.064*smooth(.25,.772,s)
    gill = s-operculum(i,z)
    g = soft((z/(.107 if i else .073))**4)
    # Staggered scallops flow down the narrowing peduncle. Restrict relief
    # to the flank; the covered head has scattered chromatophores instead.
    scaly = smooth(-.004,.016,gill)*smooth(.834,.775,s)
    rows = (y*.18+z*.82-.65*line)*(135 if i else 99)*(1.+.32*smooth(.42,.82,s))
    cols = (x*.15+s*.85 + .15*z + .053*smooth(.63,.82,s))*(117 if i else 87)
    row = np.floor(rows)
    stagger = cols+.5*row
    tile = (np.floor(stagger)*179+row).astype('i') % 24576
    weight = rng.standard_normal(24576,dtype='f')[tile]
    arc = (stagger+.31*(2*(rows-row)-1)**2)%1.
    hem = soft((arc-.85)/.115)
    sheen = soft((arc-.671)/.134)
    amp = scaly*(.45 if i else .77)
    ink *= (1.+.018*mottling+.017*fleck+amp*(.052*weight-.155*hem+.083*sheen))[...,None]
    ink[:,:,2] += amp*(sheen*7.+weight*2.7)
    height = amp*(.49*sheen-.77*hem+.13*weight)+.052*fleck
    canal = soft((y*.26+z*.74-line)/.00155)*scaly
    ink *= (1.-.145*canal)[...,None]
    height -= .51*canal
    # Posterior lid, preopercle, mouth crease and rim, nostrils.
    for distance, strength in ((gill,.82),(gill+.038+.12*z,.33)):
        seam = soft((distance+edge*.34)/.0027)*g
        lip = soft((distance+.005)/.0041)*g
        ink *= (1.+strength*(.18*lip-.53*seam))[...,None]
        height += strength*(lip-1.6*seam)
    fold = z-mouth(i,s)
    jaws = smooth(.062 if i else .089,.012,s)
    paint(ink, [143,124,104] if i else [112,127,150],.81*jaws*soft(fold/.009))
    paint(ink,[29,24,27],smooth(.003,.0004,abs(fold))*jaws)
    height -= 1.86*soft(fold/.0024)*jaws
    a,b,r = EYES[i]
    orbit = np.hypot(s-a,z-b)
    ink *= (1.-.48*soft((orbit-r*.95)/.006))[...,None]
    height -= soft((orbit-r)/.003)
    for x0,y0 in (((.083,.018),(.097,.024)) if i else ((.033,.012),(.046,.016))):
        pore = np.hypot((s-x0)*.83,z-y0)
        ink *= (1.+.15*soft((pore-.0038)/.0016))[...,None]
        paint(ink,[23,33,38],smooth(.0032,.0007,pore))
        height -= soft(pore/.0026)*1.5
    if i:
        # Recessed scalpel with a pale raised cutting edge.
        slot = z+.006+.004*soft((s-.773)/.022)
        blade = soft(((s-.771)/.027)**4)
        paint(ink,[66,71,63],blade*soft(slot/.004))
        paint(ink,[222,218,184],blade*soft((slot+.001)/.0017))
        height += blade*(1.9*soft((slot+.001)/.002)-soft(slot/.005))
    # Reserve the trailing gutter for surfaces painted in vertex colour.
    ink[u>.90] = 255
    height[u>.90] = 0.
    dy,dx = np.gradient(height)
    normal = np.stack((-.25*dx,-.25*dy,np.ones_like(dy)),axis=2)
    normal /= np.linalg.norm(normal,axis=2,keepdims=True)
    return np.clip(np.rint(ink),0,255).astype('u1'),np.rint((normal+1.)*127.5).astype('u1')


class Fish:
    def __init__(self,index):
        self.i = index
        knots = np.array(PROFILES[index])
        self.end = knots[-1,0]
        self.section = PchipInterpolator(knots[:,0],knots[:,1:])
        self.parts = []

    def flank(self,s,z):
        top,bottom,width = np.moveaxis(self.section(s),-1,0)
        h = (2*z-top-bottom)/np.maximum(top-bottom,1e-8)
        width = width*np.maximum(0.,1.-h*h)**(.54 if self.i else .5)
        d = s-operculum(self.i,z)
        width *= 1.+(.052*soft((d+.009)/.012)-.029*soft((d-.004)/.008))*soft((z/.094)**4)
        width *= 1.-.097*soft((z-mouth(self.i,s))/.004)*smooth(.076,.015,s)
        return width

    def part(self,s,y,z,tri,rgb,rough,chart=None,reach=0.):
        pts = np.stack((.5-s,y,z),axis=-1).reshape(-1,3)*LENGTH[self.i]
        shade = np.empty((*s.shape,4))
        shade[...,:3] = rgb
        shade[...,3] = rough
        flex = np.empty((*s.shape,2))
        flex[...,0] = np.clip((s-.42)/.58,0,1)
        flex[...,1] = reach*smooth(.25,.31,s)
        if chart is None:
            chart = (.042+.99*s,.25+.5*self.i-.9*z)
        uv = np.stack(chart,axis=-1).reshape(-1,2)
        self.parts.append((pts,tri,uv,flex.reshape(-1,2),shade.reshape(-1,4)))

    def body(self):
        nr,n = 102,48
        # Cluster sections at the snout and the caudal insertion.
        u = np.linspace(0.,1.,nr+2)[1:-1]
        s = self.end*(.41*u+.295*(1.-np.cos(np.pi*u)))
        top,bottom,width = self.section(s).T
        a = tau*np.arange(n)/n
        z = ((top+bottom)[:,None]+(top-bottom)[:,None]*np.sin(a))*.5
        station = np.broadcast_to(s[:,None],z.shape)
        y = np.sign(np.cos(a))*self.flank(station,z)
        y[:,[n//4,n*3//4]] = 0.
        # Closed rings with shared poles. Lateral charts mirror at the keels.
        k = np.arange(nr*n).reshape(nr,n)
        h = np.column_stack((k,k[:,0]))
        tri = h.ravel()[mesh.grid(nr,n+1)]
        caps = []
        for row,idx in ((0,nr*n),(-1,nr*n+1)):
            loop = h[row]
            if row!=0: loop = loop[::-1]
            caps.append(np.column_stack((np.full(n,idx),loop[:-1],loop[1:])))
        s = np.r_[station.ravel(),0.,self.end]
        z = np.r_[z.ravel(),self.section([0.,self.end])[:,0]]
        y = np.r_[y.ravel(),0.,0.]
        # Roll the two lips forward around the recessed jaw cleft.
        cleft = soft((z-mouth(self.i,s))/.0032)
        s -= .00327*(1.-cleft)*smooth(.052,0.,s)
        a = np.abs(y)/np.maximum(.01,self.section(s)[:,2])
        glaze = .86+.12*a+.015*np.sin(87*s+41*y+16*z)
        self.part(s,y,z,np.vstack([tri,*caps]),glaze[:,None],.39-.112*a)

    def eye(self,side):
        # Ringed cornea merging into the orbital socket. Profiles are
        # evaluated on the actual cheek rather than sunk spheres.
        n = 40
        a = np.arange(n)*tau/n
        radius = np.array([.23,.43,.492,.53,.57,.72,.81,.88,.92,1.,1.09])
        depth = np.array([.39,.337,.31,.294,.273,.205,.152,.117,.13,.106,-.055])
        colors = np.array([[.005,.009,.014],[.003,.005,.009],[.006,.010,.015],
                           [.021,.018,.012],[.52,.40,.19],[.32,.25,.12],
                           [.14,.18,.18],[.027,.034,.044],[.09,.106,.114],
                           [.24,.28,.28],[.06,.08,.08]])
        if not self.i:
            colors[4:7] = [[.38,.50,.54],[.16,.26,.33],[.093,.138,.18]]
            colors[-2] = [.07,.17,.27]
        cx,cz,r = EYES[self.i]
        s = np.r_[cx,(cx+r*radius[:,None]*np.cos(a)).ravel()]
        z = np.r_[cz,(cz+r*radius[:,None]*np.sin(a)).ravel()]
        y = side*(self.flank(s,z)+.82*r*np.r_[.415,depth.repeat(n)])
        lines = 1.+(.25*np.sin(17*a)+.15*np.sin(9*a+.3)-.39*np.sin(a))
        rgb = np.broadcast_to(colors[:,None],(len(radius),n,3)).copy()
        rgb[4:7] *= lines[None,:,None]
        rgb = np.vstack(([.005,.009,.014],rgb.reshape(-1,3)))
        rough = np.r_[.125,(.125+.23*smooth(.48,.97,radius)).repeat(n)]
        ids = np.arange(len(radius)*n).reshape(-1,n)+1
        h = np.column_stack((ids,ids[:,0]))
        tri = np.vstack((np.column_stack((np.zeros(n,int),h[0,:-1],h[0,1:])),
                         h.ravel()[mesh.grid(len(radius),n+1)]))
        self.part(s,y,z,tri[:,::side],rgb,rough,(.95+.58*(s-cx),.46-z))

    def fin(self,kind,side=1):
        i = self.i
        rays = {'tail':20,'ridge':33 if i else 25,'anal':24 if i else 15,
                'scull':16,'pelvic':6}[kind]
        pectoral = kind=='scull'
        paired = pectoral or kind=='pelvic'
        n = rays*(4 if paired or kind=='tail' else 3)+1
        m = 10 if pectoral or kind=='tail' else 7
        a,b = np.meshgrid(np.linspace(0.,1.,n),np.linspace(0.,1.,m),indexing='ij')
        # Raised rays, fine scallops, thin cupped webbing. b runs root to edge.
        ray = (.5+.5*np.cos(tau*rays*a))**2
        wrinkle = ray*.00086*b
        reach = 0.
        if kind=='tail':
            t = a*2.-1.
            root = .814 if i else .756
            tip = 1.-(.055 if i else .134)*(1.-abs(t)**1.37)
            length = b*(1.-.008*(1.-ray)*b)
            s = root+(tip-root)*length
            z = t*((.035 if i else .022)*(1.-length)+(.119 if i else .146)*length)
            y = .0038*t*np.sin(np.pi*b)+wrinkle
            if i:
                base,edge = [.35,.39,.245],[.21,.26,.235]
            else:
                base,edge = [.84,.53,.012],[.71,.39,.011]
        elif paired:
            if pectoral:
                root = (.28 if i else .226)+.017*a
                bottom = (.012 if i else .004)-(.066 if i else .037)*a
                span = (.195 if i else .178)*(.37+.63*(1.-a**1.65))
                tip = root + span + (.029 if i else .017)*np.sin(np.pi*a)
                height = (.012-.137*a**1.22 if i else .011-.074*a**1.16)
                spread = (.072 if i else .065)*(.97-.48*a)
                reach = side*b**1.45
                base = [.15,.18,.135] if i else [.037,.091,.13]
                edge = [.29,.31,.20] if i else [.14,.25,.303]
            else:
                root = (.292 if i else .254)+.035*a
                bottom = self.section(root)[...,1]+(.021 if i else .012)+.006*a
                tip = root + (.097 if i else .079)+.031*a
                height = (-.224 if i else -.135)+a*(.032 if i else .029)
                spread = .027-.013*a
                base,edge = [.27,.30,.264],[.37,.405,.373]
                if not i: base,edge = [.23,.34,.44],[.36,.445,.495]
            s = root+(tip-root)*b-.001*(1.-ray)*b
            z = bottom+(height-bottom)*b-.005*np.sin(np.pi*b)
            y0 = self.flank(root,bottom)-.0026
            y = side*(y0+spread*b+(.010 if pectoral else .004)*np.sin(np.pi*b)+.68*wrinkle)
        else:
            dorsal = kind=='ridge'
            if i and dorsal:
                start,last = .222,.743
                tips = [.198,.236,.241,.237,.217,.182,.145,.096,.064]
                base,edge = [.56,.475,.095],[.34,.306,.113]
            elif i:
                start,last = .398,.74
                tips = [.208,.225,.219,.209,.191,.159,.124,.091,.067]
                base,edge = [.44,.48,.42],[.25,.285,.255]
            elif dorsal:
                start,last = .224,.696
                tips = [.111,.143,.141,.135,.130,.118,.100,.082,.054]
                base,edge = [.047,.147,.283],[.107,.22,.337]
            else:
                start,last = .488,.694
                tips = [.096,.111,.102,.094,.088,.083,.073,.064,.05]
                base,edge = [.274,.386,.473],[.228,.319,.364]
            root = start+a*(last-start)
            s = root+b*(.017+.043*a+.026*np.sin(a*np.pi))
            margin = self.section(root)[...,0 if dorsal else 1]
            above = PchipInterpolator(np.linspace(0.,1.,len(tips)),tips)(a)
            sign = 1 if dorsal else -1
            z = (margin-sign*.004)*(1.-b)+sign*b*(above-.0012*(1.-ray))
            y = .0028*np.sin(4*a)*b*b+wrinkle
        color = np.asarray(base)+(np.asarray(edge)-base)*b[...,None]
        if kind=='ridge' and not i:
            paint(color,[.72,.476,.017],smooth(.48,.565,s))
        color *= (.805+.267*ray+.056*np.sin(29*a)+.085*b)[...,None]
        color *= (1.-.206*smooth(.84,1.,b))[...,None]
        tri = mesh.grid(n,m)
        reverse = (kind in ('tail','anal')) if not paired else side<0
        self.part(s,y,z,tri[:,::-1] if reverse else tri,color,.37+.05*b,
                  (.918+.067*a,.087+.826*b),reach)

    def add(self,lib):
        self.body()
        for side in (-1,1):
            self.eye(side)
            self.fin('scull',side)
            self.fin('pelvic',side)
        for part in ('tail','ridge','anal'):
            self.fin(part)
        p,t,uv,uv1,c = zip(*self.parts)
        offset = np.cumsum([0]+[len(q) for q in p[:-1]])
        triangles = np.vstack([faces+k for faces,k in zip(t,offset)])
        lib.add('SM_Shoal'+str(self.i),'M_Shoal',np.vstack(p),triangles,
                uv=np.vstack(uv),uv1=np.vstack(uv1),c=np.vstack(c),nanite=False,collision=False)


def build(lib):
    paintings = [scales(i) for i in range(2)]
    for channel,name,mode in ((0,'T_Shoal','color'),(1,'T_ShoalN','normal')):
        Image.fromarray(np.vstack([p[channel] for p in paintings])).save(lib.d/(name+'.png'))
        lib.texture(name,mode)
    skin = block('Scale pockets and orbital film',SKIN,'Albedo Nrm Rough Spec',
                 Chart='UV',Tissue='Vertex',Film='Alpha',Scales='T_Shoal',Relief='T_ShoalN')
    bend = block('Caudal wave and paired strokes',BEND,'Bend',
                 Fins='UV1',Seconds='Time',Centre='Object')
    lib.material('M_Shoal',skin,bend,kind='surface',double=True,instance=True)
    for index in range(2):
        Fish(index).add(lib)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out')
    library = Assets(parser.parse_args().out)
    build(library)
    library.commit()
