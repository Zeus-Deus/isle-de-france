"""Chelonia mydas. Metres; nose +X, starboard +Y. Forelimbs use shoulder space.

UV0: guarded tissue atlas. UV1: texture contribution and finish.
RGB: linear pigment multiplier or iris colour. A: occlusion, never opacity.
"""
import argparse
from pathlib import Path
import sys
import numpy as np
from numpy import sin, cos, pi, exp, sqrt
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates, gaussian_filter, distance_transform_edt
from scipy.spatial import cKDTree
from PIL import Image

if __name__ == '__main__':
    sys.path.append(str(Path.cwd() / 'Tools/expedition'))
from assets import Assets, block, mesh


SHOULDER = (.358, .176, -.043)
BOOK = {'shield': (0, 0, 1024, 1024), 'breast': (0, 1024, 1024, 1024),
        'face': (1024, 0, 1024, 896), 'blade': (1024, 896, 1024, 640),
        'rudder': (1024, 1536, 512, 512), 'fold': (1536, 1536, 512, 512)}
PAD = 14

HORN = """
float3 pigment = Texture2DSample(Enamel, EnamelSampler, Chart).rgb;
float3 relief = Texture2DSample(Grain, GrainSampler, Chart).rgb;
float cover = saturate(Region.x);
Nrm = normalize(float3((relief.rg-.5)*cover,1.0));
Rough = clamp(Region.y+cover*(relief.b-.5)*.33,.115,.85);
Spec = lerp(.5,.32,cover);
Cavity = saturate(Access * (1.-.21*cover*saturate((relief.b-.66)*3.)));
return Tint.rgb * lerp(float3(1.,1.,1.),pigment,cover);
"""


def clamp(a):
    return np.clip(a, 0., 1.)


def fade(a, b, x):
    u = clamp((x-a)/(b-a))
    return u*u*(3-2*u)


def mix(a, b, f):
    t = np.asarray(f)[..., None]
    return np.asarray(a)*(1-t) + np.asarray(b)*t


def xyz(*a):
    return np.stack(np.broadcast_arrays(*a), axis=-1)


def smooth(x, table):
    return PchipInterpolator(*np.array(table).T)(x)


def rgb(c, f):
    return c*np.asarray(f)[..., None]


def uv(name, u, v):
    x, y, w, h = BOOK[name]
    return xyz((x+PAD+u*(w-2*PAD))/2048, (y+PAD+v*(h-2*PAD))/2048)


def cells(x, y, seeds):
    # Soft intersection of three bisectors rounds the corners, not the faces.
    d, k = cKDTree(seeds).query(xyz(x,y), k=4)
    width = np.maximum(d[...,1:] - d[...,:1], 0.)
    edge = width[...,0] - .0015*np.log(exp((width[...,:1]-width)/.0015).sum(-1))
    return edge, k[...,0]


def head_uv(u,angle):
    # Azimuthal rather than cylindrical: no seam on the beak, even at the tip.
    s = sqrt(clamp(1-u))
    r = .496*s*(1.34-.34*s)
    return uv('face',.5+r*cos(angle),.5+r*sin(angle))


def skull(u, angle):
    # Continuous dorsal, cheek and lower-jaw profiles from tucked neck to bill.
    x = .285 + .325*u
    z0 = smooth(x, [(.285,-.091),(.366,-.092),(.429,-.078),(.463,-.064),
                    (.498,-.061),(.534,-.058),(.576,-.051),(.593,-.046),
                    (.604,-.043),(.610,-.043)])
    z1 = smooth(x, [(.285,.023),(.358,.029),(.420,.03),(.457,.042),
                    (.488,.064),(.523,.073),(.548,.067),(.582,.041),
                    (.600,.029),(.61,.022)])
    w = smooth(x, [(.285,.131),(.336,.106),(.39,.077),(.429,.062),(.451,.061),
                   (.498,.077),(.518,.076),(.553,.066),(.578,.055),
                   (.599,.042),(.606,.036),(.61,.035)])
    finish = sqrt(clamp(1-(np.maximum(x-.599,0)/.011)**2))
    w *= finish
    b = abs(angle)
    y = w*np.sign(angle)*np.maximum(0.,sin(b))**.91
    vertical = np.sign(cos(b))*abs(cos(b))**.92
    z = (z0+z1)/2+(z1-z0)*.5*vertical*finish
    # The upper bill barely overhangs its cutting edge. Not a hawksbill hook.
    lip = -.022+.0033*cos((x-.548)*58)+.006*fade(.588,.606,x)
    line = z-lip+.00021*sin(1180*y)*fade(.563,.601,x)*exp(-((z-lip)/.004)**2)
    jaw = fade(.506,.535,x)
    crease = exp(-(line/.0022)**2)*jaw
    rim = exp(-((line-.0038)/.0059)**2)*jaw
    orbit = np.hypot((x-.561)/.019, (b-1.242)/.255)
    nose = np.hypot((x-.6036)/.00255, (b-.492)/.125)
    roll = (x-.322)*238 + 1.36*sin(3*b+u*7)+.39*sin(9*b+u*16)
    fold = (.00152*sin(roll)+.00085*sin(roll*1.95)+.00234*cos(.44*roll))*fade(.467,.407,x)
    relief = (fold+.00065*exp(-((orbit-1.08)/.41)**2)-.00123*exp(-(orbit/.8)**4)
              -.0021*crease+.00145*rim-.0015*exp(-(nose/.83)**2))*finish
    y += relief*sin(angle)
    z += relief*cos(angle)
    forward = fade(.564,.60,x)
    x = x + forward*(.00145*rim-.0069*fade(-.001,-.011,line)-.00085*crease)
    x -= .00215*exp(-(nose/.85)**2)
    z -= forward*.0017*exp(-((line-.003)/.011)**2)*fade(.025,0,abs(y))
    return xyz(x,y,z), (line,jaw,orbit,nose,roll)


def plates(x, y, upper):
    # Draw interlocking marginal, vertebral and costal fields in disc space.
    b = abs(y)
    r = np.hypot(x,y)
    a = np.arctan2(b,x)
    if upper:
        width = np.interp(x, [-1,-.825,-.655,-.47,-.27,-.04,.16,.375,.578,.835,1],
                            [.32,.30,.169,.288,.217,.321,.216,.335,.188,.316,.33])
        vx = x + .039*b*b + .018*b*sin(12*x)
        mid = np.digitize(vx, [-.655,-.27,.16,.578])
        costal = 5+np.digitize(x+b*(x*.34-.021)-.098*x, [-.47,-.04,.375])
        field = np.where(b<width,mid,costal)
        # fan origins displaced to the old, posterior inner edge of each plate
        ax = np.take([-.816,-.542,-.166,.275,.673,-.622,-.353,.04,.403],field)
        ay = np.take([.015,-.012,.025,-.03,.005,.292,.308,.32,.325],field)
        theta = np.array([.113,.34,.57,.829,1.10,1.38,1.655,1.92,2.18,2.43,2.66,2.895])
        outer = r > .889+.013*cos(a*7)+.011*cos(a*13)
    else:
        mid = np.digitize(x+.045*cos(11*b+sin(x*15)),[-.624,-.365,.143,.40,.682])
        edge = np.interp(x,[-1,-.69,-.27,.28,.69,1],[.12,.34,.632,.64,.34,.09])
        field = np.where(b<edge,mid,6+np.digitize(x-.064*sin(7*b),[-.39,-.06,.288]))
        outer = r>.862-.065*cos(6*a)
        theta = np.linspace(.11,pi-.25,12)
        ax,ay = 0.,0.
    k = np.digitize(a+.082*(r-.915),theta)
    fan = np.r_[0.,(theta[1:]+theta[:-1])/2,(theta[-1]+pi)/2][k]
    vx = x-np.where(outer,.86*cos(fan),ax)
    vy = b-np.where(outer,.86*sin(fan),ay)
    if upper:
        vy = np.where((field<=4)&~outer, y-ay,vy)
    ids = np.where(outer, 12+k, field)
    ids += np.where((y<0)&(ids!=12)&((ids>4) | (not upper)),31,0)
    edge = np.zeros_like(ids,bool)
    edge[:,1:] = ids[:,1:]!=ids[:,:-1]
    edge[1:] |= ids[1:]!=ids[:-1]
    d = distance_transform_edt(~edge)
    return d,ids,np.arctan2(vy,vx),np.hypot(vx,vy),outer


def paint(name, seed, emboss):
    _,_,w,h = BOOK[name]
    j,i = np.mgrid[:h,:w].astype('f')
    u,v = (i+.5-PAD)/(w-2*PAD), (j+.5-PAD)/(h-2*PAD)
    rng = np.random.default_rng(seed)

    def noise(n,m=None):
        m = n if m is None else m
        field = rng.standard_normal((m,n)).astype('f')
        return map_coordinates(field,[v*m,u*n],order=3,mode='grid-wrap')

    cloud = noise(6)+.58*noise(13)+.29*noise(35)
    tooth = noise(113)+.63*noise(215)
    grain = rng.standard_normal(u.shape).astype('f')
    relief = .08*tooth+.049*grain
    rough = .5+.043*cloud+.035*tooth
    angle = (v-.5)*2*pi
    b = abs(angle)
    if name in ('shield','breast'):
        x,y = 2*u-1,2*v-1
        r = np.hypot(x,y)
        dx = .007*noise(7)+.003*noise(24)+.00083*tooth
        dy = .008*noise(8)+.002*noise(21)+.00076*noise(105)
        d,k,theta,s,outer = plates(x+dx,y+dy,name=='shield')
        variation = rng.normal(0,1,65)[k]
        groove = exp(-((d/.99)**2))
        seam = exp(-(d/2.63)**2)
        relief += .32*fade(0,9,d) - .67*seam-.36*groove+.17*exp(-((d-4)/2.4)**2)
        rough += .29*seam
        if name=='shield':
            # Millimetre-scale growth relief follows the same meandering sutures.
            emboss.append(gaussian_filter(.0019*fade(0,14,d)+.0017*fade(1,63,d),2.1))
            # Stained lamellae: a different fan per scute, forked by low-frequency flow.
            ang = theta+.057*variation+.024*cloud+.064*sin(s*9+variation)+.003*tooth
            def ray(n, radial):
                field = rng.standard_normal((radial,n)).astype('f')
                return map_coordinates(field,[s*radial,ang*(n/(2*pi))],order=3,mode='grid-wrap')
            band = .76*ray(47,4)+.43*ray(112,6)+.34*ray(217,9)+.23*ray(395,19)
            band *= .36+.53*fade(.025,.25,s)
            amber = fade(-.36,1.54, band+.28*cloud+.18*variation+.12*tooth)
            enamel = mix([72,55,35],[187,128,64],amber)
            fire = fade(.79,1.93,band+.15*grain+.2*tooth+.14*cloud)
            enamel = mix(enamel,[241,201,125],fire*.87)
            bloom = fade(-.84,1.56,noise(8)+.5*cloud+.35*tooth-.35*band-.11*variation)
            c = mix(enamel,[99,106,65],bloom*.69)
            c = rgb(c, .95+.106*cloud+.068*variation+.054*band-.07*outer)
            work = .5+.5*sin(.59*d+.75*cloud+.28*tooth)
            c = rgb(c,1-.066*work*fade(41,7,d))
            relief += .087*work*fade(41,7,d)
            c = mix(c,[219,189,131],.57*seam)
            c = rgb(c,1-.6*groove)
            c = mix(c,[231,212,159],.88*fade(.965,1.006,r+.003*tooth))
            # Shallow, broken abrasion marks and calcareous specks.
            scar = np.zeros_like(u)
            for _ in range(32):
                a,l = rng.uniform(-pi,pi),rng.uniform(.021,.123)
                xx,yy = x-rng.uniform(-.88,.88),y-rng.uniform(-.88,.88)
                t = xx*cos(a)+yy*sin(a)
                scar = np.maximum(scar,clamp(1-abs(-xx*sin(a)+yy*cos(a)+t*t*.51)/.0025)*fade(l,0,abs(t)))
            weather = clamp(.4*cloud+.37*tooth+.29*grain-1.04)
            c = mix(c,[203,186,148],clamp(.65*scar+.54*weather))
            relief += .108*band+.17*weather-.36*scar
            rough += .08*bloom+.18*weather
        else:
            stain = clamp(.38+.14*cloud+.095*tooth+.14*variation)
            c = mix([244,226,180],[194,161,96],stain)
            c = mix(c,[115,103,71],fade(.67,1.,r+.054*cloud+.027*tooth)*.84)
            c = rgb(c,1-.23*seam-.21*groove+.027*cloud)
        c = rgb(c,1+grain*.027+tooth*.025)
    elif name=='face':
        radius = np.hypot(u-.5,v-.5)/.496
        angle = np.arctan2(v-.5,u-.5)
        b = abs(angle)
        s = (1.34-sqrt(1.34**2-1.36*clamp(radius)))/.68
        head,(line,jaw,orbit,nose,roll) = skull(1-s*s,angle)
        x = head[...,0]
        # One broad pair ahead of orbit. Staggered temporal and subocular rows.
        seeds = [(.587,.455),(.555,0),(.536,.59),(.505,0),(.475,.55),(.476,1.20),
                 (.513,1.05),(.504,1.60),(.476,1.83),(.527,1.87),(.538,1.55),
                 (.549,.90),(.567,.89),(.577,1.03),(.587,1.43),(.569,1.66),
                 (.554,1.73),(.544,1.925),(.49,2.08),(.505,2.23),(.52,2.08)]
        seeds = [(x,s*a*.049) for x,a in seeds for s in ((-1,1) if a else (1,))]
        d,k = cells(x+.00084*cloud+.00029*tooth,angle*.049+.0013*noise(11)+.00015*tooth,seeds)
        dark = fade(.0024,.0051,d)*fade(.456,.492,x)*fade(2.35,1.79,b+.055*cloud)
        dark *= fade(-.003,.009,line+.002*cloud+.002*tooth+(.523-x)*.24)
        dark *= fade(.605,.589,x-.002*cloud)*fade(.925,1.11,orbit)
        freckle = fade(.85,1.94,noise(81,132)+.43*tooth+.4*cloud)
        fleck = fade(.9,1.39,noise(47,55)+.35*tooth+.32*cloud)
        c = mix([230,215,173],[147,136,94],clamp(.69-b*.26+.105*cloud))
        c = mix(c,[72,69,44],(.58*fleck+.38*freckle)*fade(.551,.487,x)*fade(2.98,1.22,b))
        bill = jaw*fade(.559,.591,x)*fade(.031,.01,line)
        c = mix(c,[162,143,97],bill)
        c = mix(c,[209,194,146],bill*fade(-.006,-.013,line))
        hue = clamp(.25+.115*cloud+.05*tooth+.1*rng.standard_normal(len(seeds))[k]+.21*fade(1.,2.,b))
        c = mix(c,mix([36,32,28],[119,101,63],hue),dark)
        # Pigmented keratin rays around the orbit and tiny mantle freckles.
        arc = np.arctan2((b-1.242)*.07,x-.561)
        spokes = fade(-.08,.56,cos(18*arc+.54*cloud)+.39*sin(34*arc+.26*tooth))
        c = mix(c,[58,48,31],spokes*exp(-((orbit-1.035)/.19)**2)*.73)
        c = mix(c,[87,67,43],.64*jaw*exp(-((line-.008)/.0048)**2))
        c = mix(c,[222,191,138],.94*jaw*exp(-((line-.0021)/.0017)**2))
        c = mix(c,[32,24,17],jaw*exp(-(line/.00148)**2))
        c = mix(c,[199,174,113],exp(-((nose-1)/.33)**2))
        c = mix(c,[19,16,11],fade(1.02,.76,nose))
        c = mix(c,[114,91,61],.48*fleck*fade(2.06,2.4,b)*fade(.597,.51,x))
        skin = fade(.496,.444,x)
        # Soft skin is stippled in physical coordinates. The azimuthal chart has
        # higher circumferential density than longitudinal density at the neck.
        organic = map_coordinates(rng.standard_normal((84,85,85)).astype('f'),
                                  np.moveaxis(head*243,2,0),order=1,mode='grid-wrap')
        flecks = fade(.19,.89,organic+.16*cloud+.07*tooth)
        neck = mix([216,201,156],[166,151,108],fade(2.94,.39,b))
        c = mix(c,neck,.57*skin)
        c = mix(c,[68,60,37],.57*skin*flecks*fade(3.,1.43,b))
        c = mix(c,[231,212,176],.38*flecks*skin*fade(1.43,2.91,b))
        relief += .38*flecks*skin+.22*spokes*exp(-((orbit-1.035)/.19)**2)
        c = rgb(c,1+.046*cloud+.037*tooth+.026*grain+.035*sin(roll)*fade(.49,.43,x))
        relief += .64*dark + .33*fleck - jaw*exp(-(line/.0018)**2) + .22*sin(roll)*skin
        relief += .31*dark - .8*exp(-((nose-.57)/.43)**2)
        rough += .13-.18*dark
    elif name=='fold':
        # Axillary web. Fine, rounded freckles break into differently sized
        # islands at each fold; wrinkles wrap around the flexure, not along it.
        field = noise(54,85)+.32*noise(91,124)+.13*tooth
        fleck = fade(.36,1.12,field+.33*cloud)
        c = mix([211,199,155],[177,164,119],fade(2.97,.25,b))
        c = mix(c,[75,69,44],.49*fleck*fade(3.,.79,b))
        c = rgb(c,1+.056*cloud+.029*tooth+.033*grain)
        relief += .4*fleck+.21*sin(u*46+sin(4*angle))
        rough += .094
    else:
        fore = name=='blade'
        # Unroll from the underside midline. Pack large shields along the edges,
        # a field of finer scales along the metacarpals and stippling near the axilla.
        seeds = []
        rows = [0,.28,.59,.91,1.42,2.01,2.46,2.88,pi]
        for row,a in enumerate(rows):
            for side in ((1,) if not row else (-1,1)):
                s = -.065+rng.uniform(0,.044)
                while s < 1.10:
                    seeds.append((s,side*a*.118+rng.uniform(-.011,.011)))
                    s += (.039+.053*fade(.18,.92,s))*(1.55 if row==4 else 1.)*rng.uniform(.68,1.21)*(1 if fore else 1.6)
        d,k = cells(u+.006*cloud+.0015*tooth,angle*.118+.0058*noise(10)+.001*tooth,seeds)
        mark = fade(.0022,.010,d+cloud*.0014+.0006*tooth+.0009*noise(31))
        if fore:
            mark = mark*(.93+.055*noise(17))
        freckle = fade(.72,1.46,noise(65,49)+.39*tooth+.4*cloud)
        belly = fade(1.46,2.90,b+.12*cloud)
        strength = fade(.078,.39,u+.04*cloud)
        dark = mark*strength*(1-.86*belly)
        dark += (.48*freckle+.27*mark)*(1-strength)*(1-.83*belly)
        c = mix([215,200,163],[238,218,168],belly)
        c = mix(c,[142,134,85],(1-belly)*(.39+.105*cloud))
        tone = clamp(.36+.127*cloud+.068*tooth+.156*rng.standard_normal(len(seeds))[k]+.17*(1-strength))
        c = mix(c,mix([32,31,24],[99,96,68],tone),clamp(dark))
        c = rgb(c,1+.047*cloud+.042*tooth+.033*grain+.015*noise(12,43))
        # Smooth out the narrow terminal cap and keep the midline quiet.
        end = fade(.966,1.,u)+fade(2.84,3.14,b)
        c = mix(c,[168,154,109],.54*clamp(end))
        relief *= 1-clamp(end)
        relief += .78*mark*strength+.27*freckle
        rough += .16-.17*mark
    # Tangent-space slopes (positive atlas axes). Blue biases finish and cavity.
    dv,du = np.gradient(gaussian_filter(relief,.76))
    detail = xyz(.5-du*.72,.5-dv*.72,rough)
    return np.clip(c,0,255).astype('uint8'), (clamp(detail)*255+.5).astype('uint8')


def atlas(lib):
    emboss = []
    color = np.zeros((2048,2048,3),np.uint8)
    grain = np.zeros_like(color)
    for i,(name,(x,y,w,h)) in enumerate(BOOK.items()):
        color[y:y+h,x:x+w], grain[y:y+h,x:x+w] = paint(name,11329+i,emboss)
    for k,data,mode in [('T_Chelonia',color,'color'), ('T_CheloniaRelief',grain,'data')]:
        Image.fromarray(data).save(lib.d/(k+'.png'))
        lib.texture(k,mode)
    return emboss[0]


class Skin:
    """Closed section lofts with welded shading across atlas cuts."""
    def __init__(self):
        self.parts = []
        self.size = 0

    def loft(self,p,chart,tint=(1.,1.,1.),weight=1.,rough=.48,ao=1.):
        rows,cols,_ = p.shape
        p[:,-1] = p[:,0]
        q = np.broadcast_to(np.asarray(tint),p.shape)
        attrs = np.concatenate((p,chart,xyz(*[np.broadcast_to(k,p.shape[:2]) for k in (weight,rough)]),
                                q,np.broadcast_to(ao,p.shape[:2])[...,None]),-1)
        caps = attrs[[0,-1],:-1].mean(axis=1)
        v = np.concatenate((attrs.reshape(-1,11),caps))
        first = np.arange(cols-1)
        last = first + cols*(rows-1)
        f = np.concatenate((mesh.grid(rows,cols),xyz(first,first+1,len(v)-2),xyz(last+1,last,len(v)-1)))
        self.append(v,f)

    def append(self,v,f):
        a,b,c = v[f,:3].transpose(1,0,2)
        if (np.cross(b-a,c-a)*a).sum()<0:
            f = f[:,[0,2,1]]
        self.parts.append((v, f+self.size))
        self.size += len(v)

    def commit(self,lib,suffix):
        v,f = [np.concatenate(k) for k in zip(*self.parts)]
        p = v[:,:3].astype('f')
        pos,index = np.unique(p,axis=0,return_inverse=True)
        a,b,c = p[f].transpose(1,0,2)
        n = mesh.unit(mesh.accum(len(pos),index[f],mesh.unit(np.cross(b-a,c-a))))[index]
        lib.add('SM_Chelonia'+suffix,'M_Chelonia',p,f,uv=v[:,3:5],uv1=v[:,5:7],
                c=v[:,7:],n=n,nanite=False,collision=False)


def shell(body,emboss):
    # Full-width bridge in the middle; neck and pelvic arches rise off the plastron.
    cols = 224
    a = np.arange(cols)[None,:]*(2*pi/cols)
    u = cos(a)
    v = sin(a)
    rim = 1-.048*exp(-(v/.19)**2)*(u>0)+.014*exp(-(v/.24)**2)*(u<0)
    rim += (.0019+.0013*(1-u))*cos(a*24+.17*sin(a*7))+.003*sin(5*a+.52)
    outer_x = .419*u*rim
    outer_y = .338*v*(1+.164*u-.105*u*u)*rim
    zlip = -.008+.046*fade(.67,1.,u)-.017*fade(-.51,-1.,u)+.0023*sin(6*a)
    levels = (np.linspace(.013,.94,87),np.linspace(.934,.016,55))
    radius = np.r_[levels[0],.963,.982,.992,.998,1.,.998,.992,.981,.965,levels[1]][:,None]
    joint = len(levels[0])+4
    top = np.arange(len(radius))[:,None]<=joint
    r = radius
    xx,yy = r*u,r*v
    x,y = r*outer_x,r*outer_y
    # Soft medial keel, muscle fullness ahead of centre, shallow dished trailing lip.
    crown = (.145+.014*xx)*(1-r**2)**.78+.007*exp(-(yy/.17)**2)*(1-r)
    crown -= .0076*exp(-((r-.947)/.079)**2)
    crown += .002*sin(17*xx+yy*4)*cos(14*yy)*(1-r)
    lookup = uv('shield',.5+.5*xx,.5+.5*yy)*2048-.5
    emboss_height = map_coordinates(emboss,[lookup[...,1],lookup[...,0]],order=1)
    crown += (emboss_height-.0019)*fade(.987,.84,r)
    crown *= fade(1.,.985,r)
    belly = -.104*(1-r**3.6)**.78 - .007*cos(6*xx)*(1-r)
    belly += (.024*fade(.26,.82,abs(xx))*fade(.38,.04,abs(yy))
              +.023*fade(-.36,-.89,xx))*fade(1.,.77,r)
    # Tuck under the rolled return before meeting the axillary web.
    belly *= 1-.44*fade(.833,.975,r)*fade(.54,.84,abs(u))
    # Keep a visible but narrow return under the peripheral scales.
    z = zlip*r**3+np.where(top,crown,belly)+np.where(top,1.,-1.)*.0044*sqrt(clamp((1-r)*56))
    points = xyz(x,y,z)
    chart = np.where(top[...,None],uv('shield',.5+.5*xx,.5+.5*yy),uv('breast',.5+.5*xx,.5+.5*yy))
    # Duplicate the rim for the plastron UV. Position normals are shared later.
    for dorsal,sl in [(True,slice(0,joint+1)),(False,slice(None,joint-1,-1))]:
        p = points[sl]
        q = chart[sl].copy()
        if not dorsal:
            q[-1] = uv('breast',.5+.5*u,.5+.5*v)[0]
        pigment = .93+.048*sin(10*xx[sl]+yy[sl]*4)*cos(7*yy[sl])
        c = xyz(pigment,pigment,.96*pigment)
        ao = .98-.19*fade(.65,.97,r[sl])*float(not dorsal)
        vtx = np.concatenate((p,q,xyz(np.ones_like(p[...,0]),.41 if dorsal else .54),c,
                              np.broadcast_to(ao,p.shape[:2])[...,None]),-1).reshape(-1,11)
        pole = vtx[:cols].mean(0)
        idx = np.arange(len(vtx)).reshape(-1,cols)[:-1].ravel()
        nxt = idx+1-(idx%cols==cols-1)*cols
        ring = np.arange(cols)
        f = np.concatenate((xyz(idx,idx+cols,nxt+cols),xyz(idx,nxt+cols,nxt),xyz(ring,(ring+1)%cols,len(vtx))))
        body.append(np.vstack((vtx,pole)),f)


def surface(rows,cols):
    return np.meshgrid(np.linspace(0,1,rows),np.linspace(-pi,pi,cols+1),indexing='ij')


def face(body):
    u,a = surface(163,128)
    u = .999992*(1-(1-u)**1.72)
    p,(line,jaw,orbit,nose,roll) = skull(u,a)
    occlusion = .64+.36*fade(.21,.475,u)-.19*exp(-((orbit-.92)/.21)**2)
    value = .905+.049*cos(a)*fade(1.,.945,u)+.03*sin(roll)*fade(.54,.24,u)
    body.loft(p,head_uv(u,a),xyz(value,value,.973*value),1.,
              .505-.131*jaw*fade(-.011,.015,line),occlusion)
    # Lens, radial iris, limbus and eyelids follow the head loft, not a flat disc.
    for side in (-1,1):
        theta = np.linspace(-pi,pi,69)[None,:]
        r = np.r_[np.linspace(.04,.51,8),.54,.56,.59,.62,.68,.71,.75,.78,.797,.83,.88,.92,.97,1.02,1.12,1.19,1.25][:,None]
        h = smooth(r,[(.04,.0064),(.55,.0047),(.74,.0021),(.79,.0011),(.87,.00164),
                      (.95,.0011),(1.06,-.0003),(1.16,-.0012),(1.25,-.0021)])
        s = .561+.0176*cos(theta)*r
        angle = 1.242-.205*sin(theta)*r+.026*cos(theta)*r+.019*cos(2*theta)*r
        p = skull((s-.285)/.325,angle)[0]
        h = h+.00056*exp(-((r-.91)/.119)**2)*sin(theta)
        p += xyz(.377*h,.913*h,.185*h)
        p[...,1] *= side
        iris = fade(.466,.535,r)*fade(.747,.66,r)
        light = .094+.022*sin(19*theta+.2)+.014*cos(28*theta+r*12)-.018*sin(theta)
        dark = mix([.002,.003,.003],xyz(light,.67*light,.31*light),iris)
        lid = mix([.035,.021,.014],[.26,.209,.128],fade(.817,.937,r))
        lid = mix(lid,[.115,.091,.053],fade(.92,1.01,r))
        c = mix(dark,lid*(.64+.24*cos(theta*17+r*6)+.13*sin(12*theta))[...,None],fade(.774,.829,r))
        body.loft(p,head_uv((s-.285)/.325,side*angle),c,.08*fade(.95,1.14,r),.122+.38*fade(.76,.85,r),
                  .93-.34*exp(-((r-.81)/.052)**2))


def shoulder(body,side):
    u,a = surface(42,56)
    s = u*.179
    w = smooth(s, [(0,.081),(.06,.076),(.117,.051),(.143,.042),(.186,.037)])
    z = smooth(s, [(0,.063),(.073,.057),(.119,.040),(.145,.036),(.186,.034)])
    fold = .00084*cos(209*s+1.6*sin(a*3+9*s))+.00052*sin(7*a+8*s)
    cap = sqrt(clamp(1-(np.maximum(0,s-.142)/.0371)**2))
    x = .302+(SHOULDER[0]-.302)*fade(0,.15,s)+cap*(w+fold)*sin(a)
    y = side*(SHOULDER[1]-.142+s)
    p = xyz(x,y,-.035+(SHOULDER[2]+.035)*u+cap*(z+fold)*cos(a))
    # The soft web receives its own non-stretched flexure chart.
    root = u*.92+.04
    tint = .905+.027*cos(a*7+s*195)
    body.loft(p,uv('fold',root,.5+a/(2*pi)),xyz(tint,tint,tint*.98),.961,.6,.64+.19*u)


def blade(arm,side,fore):
    if fore:
        u,a = surface(128,80)
        # The elbow runs forward before the wrist, which recurves into a narrow tip.
        profile = [(0.,0.,.009,.008),(.04,.001,.032,.030),(.091,.002,.041,.036),
                   (.17,.008,.046,.033),(.255,.023,.057,.027),(.35,.028,.074,.021),
                   (.475,.01,.085,.017),(.62,-.022,.076,.013),(.765,-.067,.06,.010),
                   (.887,-.114,.046,.009),(.965,-.149,.030,.007),(.994,-.161,.015,.004),(1.,-.162,.006,.0017)]
        length = .518
        ypos = -.044+length*u
        center = -.006*u-.026*u**2+.005*sin(2*pi*u)
        slope = .05-.21*fade(.25,.97,u)
    else:
        u,a = surface(53,54)
        profile = [(0.,.109,.047,.033),(.22,.121,.059,.034),(.48,.131,.078,.024),
                   (.66,.137,.084,.019),(.815,.148,.072,.014),(.942,.167,.041,.009),
                   (.989,.177,.019,.004),(1.,.179,.005,.002)]
        center = -.044-.042*u+.014*sin(u*4)
        slope = -.18+.31*u
    axis,w,h = PchipInterpolator(np.array(profile)[:,0],np.array(profile)[:,1:])(u).transpose(2,0,1)
    rounding = fade(1.,.901,u)
    across = sin(a)
    lateral = w*across
    z = center+h*cos(a)*(1+.17*across)+lateral*slope
    z += fade(.15,.55,u)*rounding*(.0031*(1-across**2)+.0013*sin(across*12+u*4))
    z += .00115*fade(.31,.08,u)*sin(u*110+1.6*sin(3*a+u*6))
    if fore:
        p = xyz(axis+lateral+.004*side*u**2,side*ypos,z+.012*side*u**2)
    else:
        p = xyz(-.267-.218*u+.0021*sin(10*across)*fade(.65,.83,u)*fade(.96,.85,u),side*(axis+lateral)+.009*u*u,z-.012*side*u**2)
    light = .87+.089*fade(.03,.31,u)+.036*sin(u*12+side*.8+2*a)
    # Separate the pigmentation of the two sides without a second chart.
    offset = side*.014*sin(3*pi*u)*cos(3*a)*fade(.11,.37,u)
    tone = side*.032*cos(u*18+2*a)
    arm.loft(p,uv('blade' if fore else 'rudder',u+offset,.5+a/(2*pi)),xyz(light+tone,light,.98*light-tone),
             .94+.055*fade(0,.28,u),.48+.135*fade(.37,.05,u)+.04*cos(a*3),.68+.31*fade(.01,.28,u))
    if fore:
        # A single small, blunt keratin spur on the leading edge.
        u,a = surface(12,18)
        r = .0046*(1-.83*u)
        p = xyz(.087+.019*u,side*(.139+.017*u*u+r*cos(a)),.0005-.011*u+r*sin(a))
        arm.loft(p,uv('fold',u,.5+a/(2*pi)),(.49,.358,.185),.15,.42,.8+.2*u)


def build(lib):
    emboss = atlas(lib)
    lib.material('M_Chelonia',block('Scutes and soft tissue',HORN,'Albedo Nrm Rough Spec Cavity',
                 Enamel='T_Chelonia',Grain='T_CheloniaRelief',Chart='UV',Region='UV1',
                 Tint='Vertex',Access='Alpha'),instance=True)
    body = Skin()
    shell(body,emboss)
    face(body)
    u,a = surface(23,28)
    r = .029*(1.015-u)**.68
    tail = xyz(-.32-.125*u,r*sin(a),-.049-.018*sin(3*u)+r*cos(a)*.78)
    body.loft(tail,uv('fold',u,.5+a/(2*pi)),(.71,.7,.62),.96,.6,.58+.36*u)
    for side in (-1,1):
        shoulder(body,side)
        blade(body,side,False)
    body.commit(lib,'')
    for side,suffix in ((-1,'Port'),(1,'Starboard')):
        arm = Skin()
        blade(arm,side,True)
        arm.commit(lib,suffix)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    args = parser.parse_args()
    library = Assets(args.out)
    build(library)
    library.commit()
