"""A solitary adult Labroides dimidiatus for the northern coral crown.

Metres, +X towards the lips, +Z dorsal. Sketch coordinates s and z are
fractions of the 82 mm total length, s increasing from mouth to tail.
One lit material. Vertex RGB is linear tissue colour, alpha roughness.
UV0 is a mirrored lateral chart on the body, local on each appendage.
UV1 is longitudinal station and a tissue code (signed reach on sculls).
"""
import argparse
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from assets import Assets, block, mesh


# Station, dorsal and ventral outlines, half breadth. High-set orbit,
# terminal lips, long back sloping down to a short stout caudal wrist.
SECTION = np.array([
    [0,0,0,0],[.005,.009,-.010,.009],[.018,.016,-.018,.014],
    [.047,.029,-.025,.020],[.084,.044,-.035,.026],[.126,.057,-.044,.032],
    [.178,.066,-.053,.037],[.231,.071,-.059,.039],[.314,.075,-.063,.040],
    [.406,.074,-.061,.038],[.523,.067,-.053,.033],[.644,.055,-.042,.024],
    [.741,.042,-.032,.017],[.797,.034,-.028,.011],[.844,.032,-.027,.005],
    [.858,.023,-.019,.003],[.865,.003,.003,0]])
outline = PchipInterpolator(SECTION[:,0],SECTION[:,1:])


def fade(a,b,x):
    u = np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)


def mix(a,b,u):
    return np.asarray(a)+(np.asarray(b)-a)*u[...,None]


def flank(s,z):
    top,belly,r = np.moveaxis(outline(s),-1,0)
    h = (2*z-top-belly)/np.maximum(top-belly,1.e-8)
    lid = s-.207+.026*((z-.002)/.05)**2
    cut = z+.008*(1.-np.exp(-s/.021))
    width = r*np.sqrt(np.maximum(0.,1-h*h))
    width *= 1+.058*np.exp(-((lid+.006)/.012)**2)-.030*np.exp(-((lid-.006)/.009)**2)
    width *= 1-.16*fade(.068,0.,s)*np.exp(-(cut/.0037)**2)
    return width


class Wrasse:
    def __init__(self):
        self.parts = []

    def add(self,s,y,z,tri,rgb,film,tag,chart=None):
        p = np.stack((.5-s,y,z),axis=-1).reshape(-1,3)*.082
        if chart is None:
            chart = (s,z*3.+.5)
        uv = .02+.96*np.stack(chart,axis=-1).reshape(-1,2)
        rig = np.column_stack((s.ravel(),np.broadcast_to(tag,s.shape).ravel()))
        tint = np.column_stack((rgb.reshape(-1,3),np.broadcast_to(film,s.shape).ravel()))
        self.parts.append((p,tri,uv,rig,tint))

    def body(self):
        m,n = 54,32
        u = np.linspace(0,1,m+2)[1:-1]
        at = .865*(.33*u+.335*(1-np.cos(np.pi*u)))
        top,belly,_ = outline(at).T
        a = np.arange(n)*np.pi*2/n
        z = .5*((top+belly)[:,None]+(top-belly)[:,None]*np.sin(a))
        s = np.broadcast_to(at[:,None],z.shape)
        y = np.sign(np.cos(a))*flank(s,z)
        y[:,[n//4,3*n//4]] = 0
        links = np.arange(m*n).reshape(m,n)
        loop = np.column_stack((links,links[:,0]))
        faces = loop.ravel()[mesh.grid(m,n+1)]
        front = np.column_stack((np.full(n,m*n),loop[0,:-1],loop[0,1:]))
        back = np.column_stack((np.full(n,m*n+1),loop[-1,1:],loop[-1,:-1]))
        s = np.r_[s.ravel(),0.,.865]
        y = np.r_[y.ravel(),0.,0.]
        z = np.r_[z.ravel(),0.,.003]
        # Pearl anterior, straw crown, ice-blue underside. The lateral
        # marking is resolved per pixel so it stays sharp across rings.
        rear = fade(.18,.79,s)
        color = mix([.52,.62,.62],[.045,.39,.86],rear)
        color = mix(color,[.46,.40,.16],fade(.022,.069,z)*(1-rear)*.82)
        color = mix(color,[.096,.18,.21],fade(.049,.079,z)*.76)
        color = mix(color,[.49,.62,.70],fade(-.024,-.059,z)*(1.-rear))
        color *= (.97+.026*np.cos(62*s+37*z)+.011*np.sin(216*s+159*z))[...,None]
        self.add(s,y,z,np.vstack((faces,front,back)),color,.34+.04*fade(.02,.07,z),0)

    def eye(self,side):
        # The last ring tucks under the cheek. Amber below, slate above;
        # leave high lights to the scene and keep pupil inside the mask.
        n = 24
        a = np.arange(n)*np.pi*2/n
        radius = np.array([.30,.51,.56,.63,.74,.85,.96,1.08])
        depth = np.array([.375,.299,.281,.247,.206,.16,.13,-.091])
        tone = np.array([[.003,.005,.009],[.004,.008,.013],[.12,.09,.055],
                         [.33,.24,.118],[.165,.146,.094],[.024,.039,.049],
                         [.062,.10,.126],[.01,.021,.026]])
        r = .0195
        s = np.r_[.111,(.111+r*radius[:,None]*np.cos(a)).ravel()]
        z = np.r_[.016,(.016+r*radius[:,None]*np.sin(a)).ravel()]
        y = side*(flank(s,z)+r*np.r_[.405,depth.repeat(n)])
        color = np.broadcast_to(tone[:,None],(len(radius),n,3)).copy()
        color[2:5] *= (1+.16*np.sin(11*a)-.48*np.sin(a))[None,:,None]
        color = np.vstack(([.003,.005,.009],color.reshape(-1,3)))
        film = np.r_[.108,(.11+.20*fade(.55,1.,radius)).repeat(n)]
        k = np.arange(len(radius)*n).reshape(-1,n)+1
        chain = np.column_stack((k,k[:,0]))
        fan = np.column_stack((np.zeros(n,int),chain[0,:-1],chain[0,1:]))
        faces = np.vstack((fan,chain.ravel()[mesh.grid(len(radius),n+1)]))
        self.add(s,y,z,faces[:,::side],color,film,4,((s-.111)*18+.5,(z-.016)*18+.5))

    def fin(self,kind,side=1):
        rays = dict(dorsal=20,anal=13,tail=15,scull=12,pelvic=5)[kind]
        n,m = rays*3+1, 7 if kind in ('tail','scull') else 5
        u,v = np.meshgrid(np.linspace(0,1,n),np.linspace(0,1,m),indexing='ij')
        vein = (.5+.5*np.cos(rays*2*np.pi*u))**3
        b = v*(1-.005*(1-vein)*v*v)
        arch = np.sin(np.pi*b)
        tag = 3
        if kind=='tail':
            # Round blade, not a fork. The aft band expands across the
            # caudal rays, leaving a blue fringe and a fine dark pencil rim.
            k = 2*u-1
            s = .822+(.178-.025*k*k-.017*k**4+.002*k)*b
            z = .002+k*(.024+.052*b-.009*k*k*b)
            y = .0038*k*arch+.0011*vein*b
            color = mix([.006,.013,.024],[.054,.42,.82],fade(.59,.83,abs(k)*(.5+.5*b)))
            color = mix(color,[.015,.064,.125],fade(.77,1.,v)*.84)
            tag = 5
        elif kind in ('dorsal','anal'):
            up = kind=='dorsal'
            root = (.204 if up else .48)+(.78-(.204 if up else .48))*u
            s = root+(.024+.038*u)*b
            direction = 1 if up else -1
            base = outline(root)[...,0 if up else 1]
            extension = (.012+.021*np.sin(np.pi*u)**.6+.008*u) if up else .013+.020*np.sin(np.pi*u)
            z = base+direction*(extension*b-.004)
            y = .0019*np.sin(5*u)*b+.001*vein*b
            color = mix([.19,.25,.23] if up else [.25,.41,.52],[.032,.31,.67],fade(.25,.78,s))
            color = mix(color,[.046,.10,.15],fade(.72,1.,v)*.70)
        else:
            scull = kind=='scull'
            root = (.216+.018*u) if scull else (.243+.021*u)
            base = (.003-.028*u) if scull else (-.044-.009*u)
            width = (.108+.018*np.sin(np.pi*u)-.062*u*u) if scull else (.076+.017*u)
            s = root+b*width
            z = base-b*((.044*u-.010) if scull else (.049-.023*u))-.004*arch
            y = side*(flank(root,base)-.0025+(.052-.020*u if scull else .018)*b+.009*arch+.0009*vein*b)
            color = mix([.091,.15,.19],[.286,.421,.51],v)
            color = mix(color,[.46,.56,.58],.32*fade(.63,1.,u))
            if scull:
                tag = side*(1+v**1.5)
        color *= (.81+.225*vein+.038*np.sin(32*u)+.033*np.sin(83*u+5*b)+.056*b)[...,None]
        tri = mesh.grid(n,m)
        reverse = kind in ('tail','anal') or side<0
        self.add(s,y,z,tri[:,::-1] if reverse else tri,color,.32+.1*v,tag,(u,v))

    def write(self,lib):
        self.body()
        for side in (-1,1):
            self.eye(side)
            self.fin('scull',side)
            self.fin('pelvic',side)
        for name in ('dorsal','anal','tail'):
            self.fin(name)
        p,t,uv,rig,c = zip(*self.parts)
        offsets = np.cumsum([0]+[len(q) for q in p[:-1]])
        faces = np.vstack([part+k for part,k in zip(t,offsets)])
        lib.add('SM_Cleaner','M_Cleaner',np.vstack(p),faces,uv=np.vstack(uv),
                uv1=np.vstack(rig),c=np.vstack(c),nanite=False,collision=False)


def build(lib):
    directory = Path(__file__).parent/'shaders'
    skin = block('Mirror scales and widening mask',(directory/'cleaner.hlsl').read_text(),
                 'Albedo Nrm Rough Spec',Chart='UV',Rig='UV1',Tissue='Vertex',Film='Alpha')
    swim = block('Trailing wave and paired fans',(directory/'cleaner_swim.hlsl').read_text(),
                 'Bend',Rig='UV1',Stroke='S:0',Effort='S:0')
    lib.material('M_Cleaner',skin,swim,double=True,instance=True)
    Wrasse().write(lib)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('base',type=Path,nargs='?')
    args = parser.parse_args()
    library = Assets(args.out)
    if args.base:
        library.join(args.base)
    build(library)
    library.commit()
