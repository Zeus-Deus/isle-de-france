#!/usr/bin/env python3
"""Lamame and bluefin trevally. Metres, +X towards the lips, +Z dorsal.

UV0: mirrored flank atlas with a white strip for vertex-painted appendages.
UV1: fraction from lip to fork tip; tissue code + ten on the larger species.
Signed 1..2 = moving pectorals, 3 = membrane, 4 = eye, 5 = tail, 0 = trunk.
"""
import argparse
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates

sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import Assets, block, mesh

LENGTH = (.125,.545)
EYE = ((.112,.021,.0335),(.114,.032,.025))
# Longitudinal stations, back, belly, half breadth in total lengths. The
# silverside has a high mouth, level back and a long second dorsal gap;
# the deeper jack has an arched shoulder, round chest and pinched keel.
FRAME = (
    [(0,.011,.011,0),(.007,.023,-.010,.012),(.021,.031,-.018,.021),
     (.061,.047,-.034,.033),(.121,.065,-.047,.042),(.201,.075,-.063,.046),
     (.308,.082,-.078,.049),(.405,.082,-.080,.048),(.51,.073,-.064,.042),
     (.615,.058,-.043,.032),(.739,.035,-.026,.018),(.794,.027,-.023,.012),
     (.831,.029,-.027,.007),(.856,.011,-.008,.003),(.863,.002,.002,0)],
    [(0,-.013,-.013,0),(.006,.002,-.027,.014),(.029,.023,-.049,.030),
     (.085,.067,-.076,.046),(.151,.106,-.099,.056),(.229,.139,-.120,.065),
     (.323,.151,-.123,.067),(.408,.142,-.112,.063),(.544,.111,-.084,.055),
     (.663,.068,-.052,.038),(.737,.039,-.030,.022),(.78,.026,-.021,.014),
     (.808,.024,-.020,.012),(.835,.032,-.029,.008),(.852,.017,-.015,.004),(.863,0,0,0)]
)

SKIN = """
float3 pigment = Texture2DSample(Scales,ScalesSampler,Chart).rgb;
float2 bevel = Texture2DSample(Relief,ReliefSampler,Chart).rg*2.-1.;
Nrm = normalize(float3(bevel,1.));
Spec = .44+.09*saturate(1.-Film*2.7);
Rough = Film;
return pigment*Tissue.rgb;
"""
BEND = """
float jack = step(6.,Rig.y);
float tag = Rig.y-jack*10.;
float beat = 6.28318530718*frac(Stroke);
float power = saturate(Effort);
float q = saturate((Rig.x-.32)/.68);
float wake = sin(beat-(3.46-.61*jack)*q);
float amp = (.027+.079*power)*q*q;
float fan = (abs(tag)>=1. && abs(tag)<=2.) ? abs(tag)-1. : 0.;
float scull = (.016-.008*power)*fan*sin(beat+.86);
float3 delta = float3(.19*amp*q*wake*wake,
                      amp*wake+sign(tag)*scull,
                      .011*fan*cos(beat+.86));
return mul(delta*lerp(12.5,54.5,jack),GetLocalToWorld3x3(Parameters));
"""


def ease(a,b,x):
    t = np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


def bell(x):
    return np.exp(-x*x)


def jaw(jack,s):
    return (-.013-.026*(1.-np.exp(-s/.047))+.053*s if jack else
            .011-.023*(1.-np.exp(-s/.035))+.045*s)


def gill(jack,z):
    return (.231-.049*((z+.015)/.125)**2 if jack else .207-.028*((z+.004)/.07)**2)

def paint(jack):
    """Dappled guanine, scutes, blue ocelli and the pocket of each scale."""
    v,u = (np.mgrid[:1024,:2048].astype('f')+.5)/2048
    s,z = u-.03,.25-v
    rng = np.random.default_rng(1081+jack)
    def grain(n):
        a = rng.normal(size=(n//2,n)).astype('f')
        return map_coordinates(a,[v*n,u*n],order=1,mode='wrap')
    speck = grain(795)
    mottled = grain(38)+.57*grain(107)+.31*grain(289)
    h = z+.00084*mottled+.00028*speck
    x = s+.00047*speck+.0013*mottled
    ink = np.empty((*u.shape,3),'f')
    ink[:] = [155,181,173] if jack else [122,151,154]
    def glaze(color,mask):
        ink[:] += mask[...,None]*(np.asarray(color,'f')-ink)
    seam = s-gill(jack,h)
    amp = ease(-.01,.021,seam)*ease(.84,.80,s)
    if jack:
        glaze([222,222,204],ease(.02,-.082,h))
        glaze([78,121,125],ease(.008,.1,h))
        glaze([35,62,70],ease(.086,.145,h))
        glaze([124,145,98],bell((h-.089)/.056)*.37)
        glaze([41,112,150],ease(.60,.82,s)*.53)
        glaze([190,164,103],bell((x-.137)/.076)*bell((h+.03)/.035)*.59)
        line = .066-.064*ease(.24,.595,s)
        # Broad dark blue centres in a field of smaller turquoise flecks.
        cols,rows = (x+.18*h)*42.,(h-.38*line)*46.
        index = (np.floor(rows)*89+np.floor(cols)).astype('i')%4096
        a,b,c = rng.random((3,4096),dtype='f')[:,index]
        d = np.hypot((cols%1.-.33-.34*a)*.92,rows%1.-.32-.36*b)
        spots = ease(.18,.24,x)*ease(.8,.705,x)*ease(-.042,.052,h)*ease(.147,.106,h)
        glaze([59,187,209],ease(.31,.17,d)*spots*.79)
        glaze([17,55,120],ease(.21,.068,d)*spots)
        glaze([10,23,29],ease(.18,.12,d)*ease(.62,.85,c)*spots)
        # Curving lateral canal straightens into a row of keeled plates.
        arch = (s*132.+.30*abs((z-line)*95.))%1.
        plates = bell((h-line)/.006)*ease(.52,.63,x)*ease(.828,.794,x)
        glaze([44,68,64],plates*bell((arch-.29)/.11))
        glaze([202,217,178],plates*bell((arch-.56)/.24))
        relief = plates*np.sin(arch*6.283-1.6)
    else:
        glaze([206,214,209],ease(.008,-.064,h))
        glaze([76,114,106],ease(.014,.064,h))
        glaze([41,64,59],ease(.055,.078,h))
        line = .013-.014*ease(.14,.79,s)
        ribbon = h-line
        glaze([29,60,74],ease(.024,.017,abs(ribbon)))
        glaze([94,183,211],bell((ribbon-.019)/.0038)*.89)
        glaze([210,221,222],ease(.017,.014,abs(ribbon)))
        glaze([154,186,202],bell((ribbon+.009)/.005)*.79)
        glaze([78,78,59],bell((ribbon+.027)/.003)*bell(((x*46.)%1.-.5)/.19)*amp)
        glaze([197,168,113],bell((s-.152)/.05)*bell((h+.021)/.021)*.65)
        relief = -.23*bell((ribbon-.016)/.002)
        amp *= 1.-.83*ease(.02,.012,abs(ribbon))
    # Stagger the seams and follow the taper of the peduncle.
    row = (z-.53*line)*(119 if jack else 64)*(1.+.38*ease(.45,.83,s))
    col = (s+.16*h+.024*ease(.55,.83,s))*(115 if jack else 49)+.5*np.floor(row)
    cell = (np.floor(row)*151+np.floor(col)).astype('i')%8192
    silver = rng.standard_normal(8192,dtype='f')[cell]
    scallop = (col+.27*(2*(row%1.)-1)**2)%1.
    ridge = bell((scallop-.7)/.143)-1.22*bell((scallop-.88)/.092)
    ink *= (1.+.023*mottled+.014*speck+amp*(.049*silver+.091*ridge))[...,None]
    relief += .047*speck+amp*(.63*ridge+.08*silver)
    g = bell((z/(.105 if jack else .055))**3)
    for cut,k in ((seam,.81),(seam+.03+.12*h,.45)):
        ledge = .37*bell((cut+.005)/.004)-.74*bell(cut/.0024)
        ink *= (1.+k*g*ledge)[...,None]
        relief += 2.3*k*g*ledge
    cleft = h-jaw(jack,s)
    reach = ease(.128 if jack else .115,.063,s)
    glaze([140,116,102],bell(cleft/.007)*reach)
    glaze([30,24,24],ease(.003,.0004,abs(cleft))*reach)
    relief -= 1.18*bell(cleft/.003)*reach
    cx,cz,r = EYE[jack]
    orbit = bell((np.hypot(x-cx,h-cz)-r)/.005)
    ink *= (1.-.52*orbit)[...,None]
    relief -= orbit
    for a,b in ((.049,.013),(.061,.019)):
        pore = np.hypot(x-a,h-b)
        glaze([29,38,33],ease(.0035,.0008,pore))
        relief -= bell(pore/.0023)
    ink[u>.905] = 255
    relief[u>.905] = 0.
    dy,dx = np.gradient(relief)
    normal = np.stack((-.27*dx,-.27*dy,np.ones_like(dy)),axis=2)
    normal /= np.linalg.norm(normal,axis=2,keepdims=True)
    return np.clip(np.rint(ink),0,255).astype('u1'),np.rint((normal+1.)*127.5).astype('u1')


class Specimen:
    def __init__(self,jack):
        self.jack = jack
        knots = np.array(FRAME[jack])
        self.section = PchipInterpolator(knots[:,0],knots[:,1:])
        self.parts = []

    def width(self,s,z):
        top,bottom,r = np.moveaxis(self.section(s),-1,0)
        q = (2*z-top-bottom)/np.maximum(top-bottom,1.e-8)
        lid = s-gill(self.jack,z)
        lip = z-jaw(self.jack,s)
        return (r*np.sqrt(np.maximum(0.,1.-q*q))*
                (1.+.055*bell((lid+.009)/.014)-.037*bell((lid-.006)/.006))*
                (1.-.134*bell(lip/.0048)*ease(.097,.006,s)))

    def add(self,s,y,z,t,rgb,rough,tag,chart=None):
        p = np.stack((.5-s,y,z),axis=-1).reshape(-1,3)*LENGTH[self.jack]
        if chart is None:
            uv = np.column_stack((s+.03,.25+.5*self.jack-z))
        else:
            u,v = chart
            uv = np.column_stack((.93+.055*u.ravel(),.065+.86*v.ravel()))
        f = np.column_stack((s.ravel(),np.broadcast_to(tag,s.shape).ravel()+10*self.jack))
        tissue = np.zeros((*s.shape,4))
        tissue[...,:3] = rgb
        tissue[...,3] = rough
        self.parts.append((p,t,uv,f,tissue.reshape(-1,4)))

    def trunk(self):
        m,n = (64,32) if self.jack else (39,20)
        f = np.linspace(0,1,m+2)[1:-1]
        at = .863*(.39*f+.305*(1.-np.cos(np.pi*f)))
        top,low,_ = self.section(at).T
        a = np.arange(n)*2*np.pi/n
        z = .5*((top+low)[:,None]+(top-low)[:,None]*np.sin(a))
        s = np.broadcast_to(at[:,None],z.shape)
        y = self.width(s,z)*np.sign(np.cos(a))
        y[:,[n//4,3*n//4]] = 0.
        idx = np.arange(m*n).reshape(m,n)
        loop = np.column_stack((idx,idx[:,0]))
        ring = loop.ravel()[mesh.grid(m,n+1)]
        nose = np.column_stack((np.full(n,m*n),loop[0,:-1],loop[0,1:]))
        wrist = np.column_stack((np.full(n,m*n+1),loop[-1,1:],loop[-1,:-1]))
        s = np.r_[s.ravel(),0.,.863]
        y = np.r_[y.ravel(),0.,0.]
        z = np.r_[z.ravel(),self.section([0.,.863])[:,0]]
        flash = .27+.093*ease(.006,.091,z)-.058*bell(z/.021)
        self.add(s,y,z,np.vstack((ring,nose,wrist)),1.,flash,0)

    def eye(self,side):
        cx,cz,r = EYE[self.jack]
        n = 32 if self.jack else 18
        a = np.arange(n)*2*np.pi/n
        profile = np.array([
            [.33,.37,.003,.006,.009],[.57,.31,.005,.009,.013],
            [.62,.285,.054,.064,.071],[.66,.25,.65,.56,.27],
            [.77,.194,.38,.35,.21],[.88,.153,.11,.14,.12],
            [.96,.11,.018,.023,.02],[1.09,-.09,.043,.071,.074]])
        if not self.jack:
            profile[3:6,2:] = [[.64,.72,.68],[.37,.43,.38],[.14,.19,.15]]
        radius,depth = profile[:,:2].T
        s = np.r_[cx,(cx+r*radius[:,None]*np.cos(a)).ravel()]
        z = np.r_[cz,(cz+r*radius[:,None]*np.sin(a)).ravel()]
        y = side*(self.width(s,z)+r*np.r_[.397,depth.repeat(n)])
        k = np.arange(len(radius)*n).reshape(-1,n)+1
        chain = np.column_stack((k,k[:,0]))
        cap = np.column_stack((np.zeros(n,int),chain[0,:-1],chain[0,1:]))
        t = np.vstack((cap,chain.ravel()[mesh.grid(len(radius),n+1)]))
        iris = np.repeat(profile[:,None,2:],n,axis=1)
        iris[3:6] *= (1.-.42*np.sin(a)+.11*np.sin(13*a+.4))[None,:,None]
        pigment = np.vstack(([.003,.005,.008],iris.reshape(-1,3)))
        self.add(s,y,z,t[:,::side],pigment,np.r_[.09,(.10+.22*ease(.57,1.,radius)).repeat(n)],
                 4,((s-cx)/r*.41+.5,(z-cz)/r*.41+.5))

    def fin(self,kind,side=1):
        jack = self.jack
        count = {'tail':18,'spines':8 if jack else 5,'dorsal':22 if jack else 10,
                 'anal':18 if jack else 14,'fan':17 if jack else 15,'pelvic':5}[kind]
        n,m = count*(3 if jack else 2)+1, (7 if jack else 5)
        u,v = np.meshgrid(np.linspace(0,1,n),np.linspace(0,1,m),indexing='ij')
        ray = (.5+.5*np.cos(2*np.pi*u*count))**2
        reach = v*(1.-.012*(1.-ray)*v*v)
        tag = 3
        if kind=='tail':
            k = 2*u-1
            # Two long lobes with a high, rounded inner crotch, never a
            # triangle tacked onto the end of the body.
            width = (.078+.103*k*k if jack else .108+.073*k*k)
            s = .819+reach*width
            z = .001+k*(.02+(.156 if jack else .079)*reach)
            y = .003*k*np.sin(np.pi*reach)+.00085*ray*reach
            tag = 5
        elif kind in ('spines','dorsal','anal'):
            down = kind=='anal'
            if kind=='spines':
                root = .241+.155*u if jack else .409+.092*u
                rise = (.057 if jack else .041)*(.12+.88*bell((u-.22)/.43))
                drift = .035+.01*u
            else:
                root = ((.433+.31*u if down else .416+.327*u) if jack else
                        (.524+.19*u if down else .593+.121*u))
                rise = (.014+.069*bell((u-.06)/.161)+.005*u if jack else
                        .012+.034*bell((u-.19)/.41))
                drift = .064-.027*u if jack else .045+.007*u
            s = root+drift*reach
            z = self.section(root)[...,int(down)]+(-1 if down else 1)*(rise*reach-.004)
            y = .0014*ray*reach+.003*np.sin(4*u)*reach
        else:
            fan = kind=='fan'
            root = (.24+.015*u if jack else .218+.012*u) if fan else (.284 if jack else .348)+.023*u
            pivot = (.008-.044*u if jack else .01-.024*u) if fan else (-.096 if jack else -.063)-.008*u
            reach_x = ((.294-.119*u if jack else .126-.059*u) if fan else .102-.018*u)
            tip = ((.045-.043*u if jack else .015-.048*u) if fan else -.052+.027*u)
            s = root+reach*reach_x
            z = pivot+tip*reach-(.017 if jack else .008)*np.sin(reach*np.pi)
            y = side*(self.width(root,pivot)-.004+(.056 if fan else .019)*reach+
                      .015*np.sin(reach*np.pi)+.001*ray*reach)
            if fan:
                tag = side*(1+v**1.5)
        blue = jack and kind in ('tail','anal','dorsal')
        if blue:
            pigment = [.012,.119,.327]+ease(.0,.8,v)[...,None]*[.005,.111,.23]
            pigment *= (1.-.41*ease(.86,1.,v))[...,None]
        elif jack:
            pigment = [.124,.16,.122]+v[...,None]*[.12,.105,.035]
        else:
            pigment = [.155,.232,.222]+v[...,None]*[.141,.135,.12]
            pigment *= (1.-.34*ease(.69,1.,v))[...,None]
        pigment *= (.78+.277*ray+.052*np.cos(u*41+v*4)+.04*np.sin(u*19-v*6))[...,None]
        faces = mesh.grid(n,m)
        if kind in ('anal','tail') or side<0:
            faces = faces[:,::-1]
        self.add(s,y,z,faces,pigment,.32+.1*v,tag,(u,v))

    def emit(self,lib):
        self.trunk()
        for side in (-1,1):
            self.eye(side)
            self.fin('fan',side)
            self.fin('pelvic',side)
        for kind in ('tail','spines','dorsal','anal'):
            self.fin(kind)
        p,t,uv,rig,colors = zip(*self.parts)
        offset = np.cumsum([0]+[len(q) for q in p[:-1]])
        lib.add(('SM_Hardyhead','SM_Bluefin')[self.jack],'M_LagoonFish',np.vstack(p),
                np.vstack([part+i for part,i in zip(t,offset)]),uv=np.vstack(uv),
                uv1=np.vstack(rig),c=np.vstack(colors))


def build(lib):
    plates = [paint(j) for j in range(2)]
    for i,name,mode in ((0,'T_LagoonFish','color'),(1,'T_LagoonFishN','normal')):
        Image.fromarray(np.vstack([plate[i] for plate in plates])).save(lib.d/(name+'.png'))
        lib.texture(name,mode)
    skin = block('Shoal enamel and keeled scutes',SKIN,'Albedo Nrm Rough Spec',
                 Chart='UV',Tissue='Vertex',Film='Alpha',Scales='T_LagoonFish',Relief='T_LagoonFishN')
    bend = block('Travelling tail beat and braking sculls',BEND,'Bend',
                 Rig='UV1',Stroke='S:0',Effort='S:0')
    lib.material('M_LagoonFish',skin,bend,double=True,instance=True)
    for j in range(2):
        Specimen(j).emit(lib)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('source',type=Path,nargs='?',help='existing library to extend, including in place')
    args=parser.parse_args()
    if args.source is None and args.out.exists() and any(args.out.iterdir()):
        parser.error('use an empty directory or specify a source library to extend')
    library=Assets(args.out)
    if args.source is not None:
        library.join(args.source)
    build(library)
    library.commit()
