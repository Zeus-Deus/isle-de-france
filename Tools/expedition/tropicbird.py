#!/usr/bin/env python3
"""Adult Phaethon lepturus, bill forward (+X), in centimetres until transfer.

UV0: body x/z or rachis coordinates. UV1: span/hinge weight, signed tract
(1 breast, 2 bill, 3 orbit, 4 feet, 5 wing leading edge, 6 vanes, 7 long
rectrices, 8 fan, 9 coverts). Linear reflectance and roughness in vertex RGBA.
"""
import argparse
from pathlib import Path
import sys
import numpy as np
from scipy.interpolate import PchipInterpolator

sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import Assets, block, mesh


PEARL=np.array([.784,.767,.72])
INK=np.array([.013,.014,.021])
# x, crown, keel, half breadth. Round occiput and cheek flow into a
# much deeper pectoral mass; flatten the dorsum behind the shoulders.
BODY=[(-15.8,1.35,.73,1.3),(-13.1,1.98,-.45,2.1),(-9.4,2.75,-1.98,3.04),
      (-5.1,3.34,-3.69,4.01),(-1.3,3.62,-4.65,4.51),(1.7,3.56,-4.89,4.56),
      (4.4,3.48,-4.05,4.08),(6.1,3.94,-2.62,3.45),(7.7,4.83,-1.23,3.05),
      (9.3,5.56,-.56,3.07),(10.9,5.71,-.34,2.99),(12.2,5.32,.08,2.62),
      (13.35,4.49,.62,1.94),(14.03,3.47,1.48,1.08),(14.24,2.94,1.96,.79)]


def smooth(a,b,x):
    s=np.clip((x-a)/(b-a),0,1)
    return s*s*(3-2*s)


def profile(rows):
    x,*rest=np.asarray(rows).T
    return PchipInterpolator(x,np.array(rest).T)


class Longtail:
    def __init__(self):
        self.parts=[]

    def add(self,x,y,z,f,tag,weight,colour,film=.62,uv=None):
        def cols(*values):
            return np.stack(np.broadcast_arrays(*values),axis=-1).reshape(-1,len(values))
        p=cols(x,y,z)
        rig=cols(np.broadcast_to(weight,x.shape),tag)
        chart=cols(x,z) if uv is None else cols(*uv)
        rgb=np.broadcast_to(colour,(*x.shape,3)).reshape(-1,3)
        rgba=np.column_stack((rgb,np.broadcast_to(film,x.shape).ravel()))
        self.parts.append((p,f,chart,rig,rgba))

    def hull(self,rows,n,m,tag,colour,film,y0=0.):
        # Closed loops about X with terminals tucked under neighbouring tracts.
        t=np.linspace(rows[0][0],rows[-1][0],n)
        top,base,breadth=profile(rows)(t).T
        a=2*np.pi*np.arange(m)/m
        y=y0+breadth[:,None]*np.cos(a)
        z=.5*((top+base)[:,None]+(top-base)[:,None]*np.sin(a))
        x=np.broadcast_to(t[:,None],z.shape)
        ring=np.arange(n*m).reshape(n,m)
        loop=np.column_stack((ring,ring[:,0]))
        faces=loop.ravel()[mesh.grid(n,m+1)][:,::-1]
        # Use the end rings themselves: no fan centre or degenerate pole.
        cap=np.column_stack((np.zeros(m-2,int),np.arange(1,m-1),np.arange(2,m)))
        faces=np.vstack((faces,cap[:,::-1],cap+(n-1)*m))
        if abs(tag)==1:
            pearl=.967+.036*np.cos(1.7*z+.23*x)+.016*np.sin(6*x-z)
            colour=PEARL*pearl[...,None]
            # Dusky low cheek behind the orbital fan, white throat beneath.
            width=.78*smooth(6.65,10.5,x)*smooth(14.55,12.4,x)
            mask=smooth(width+.23,width,abs(z-3.1-.12*(x-10.))) * smooth(.2,.48,width)
            colour=colour+(INK-colour)*mask[...,None]
        if abs(tag)==2:
            colour=colour*(.75+.24*(np.sin(a)+1.)*.5)[None,:,None]
            colour=colour*(1.-.40*smooth(18.2,19.5,x))[...,None]
        self.add(x,y,z,faces,tag,smooth(5.5,9.55,x),colour,film)

    def head(self,side):
        # Dark brown iris in a narrow eyelid. Keep a convex, low-roughness
        # cornea; no painted sun or emissive dot.
        a=np.arange(20)*np.pi/10
        r=np.array([.09,.255,.30,.39,.455,.54,.67])[:,None]
        x=11.39+r*np.cos(a);z=3.12+r*np.sin(a)
        top,base,breadth=profile(BODY)(x).transpose(2,0,1)
        y=breadth*np.sqrt(1.-((2*z-top-base)/(top-base))**2)
        y+=np.array([.165,.143,.125,.095,.073,.057,-.029])[:,None]
        dye=np.array([[.003,.004,.006],[.003,.004,.006],[.042,.024,.013],
                      [.052,.031,.018],[.007,.008,.01],[.057,.05,.052],INK])
        ring=np.arange(x.size).reshape(x.shape)
        f=np.column_stack((ring,ring[:,0])).ravel()[mesh.grid(len(r),len(a)+1)]
        cap=np.column_stack((np.zeros(18,int),np.arange(1,19),np.arange(2,20)))
        self.add(x,side*y,z,np.vstack((f,cap))[:,::-side],side*3,1.,dye[:,None,:],
                 np.array([.08,.09,.13,.16,.22,.46,.56])[:,None])
        # Tucked feet: dark web and short toe ridges behind the pale heel.
        self.hull([(-13.8,-1.45,-1.65,.21),(-12.,-1.11,-1.97,.91),
                   (-10.,-.61,-2.12,.64),(-8.,-.94,-2.52,.38)],7,8,side*4,INK,.52,side*1.35)
        for k in (-1,0,1):
            self.hull([(-14.18+.28*abs(k),-1.48,-1.57,.045),(-12.,-1.75,-2.03,.115),
                       (-10.39,-1.52,-2.07,.1)],5,5,side*4,[.033,.031,.034],.44,side*(1.35+.46*k))

    def feather(self,root,tip,width,side,tag,colour,bow=.16,bend=0.,steps=8):
        # The shaft sits off-centre in the outer primaries. Both vanes
        # cup away from it and roll into the next feather, not a flat card.
        t,u=np.meshgrid(np.linspace(0,1,steps),[-1.,-.16,0.,.39,1.],indexing='ij')
        dx,dy,dz=np.subtract(tip,root)
        length=np.hypot(dx,dy)
        s=t-.046*u*u*t**5
        v=u*width*(.72+.43*np.sin(s*np.pi*.82))*(1.-.77*t**8)
        cross=v*(1.+.22*u)+bend*s*(1.-s)*4
        x=root[0]+s*dx-cross*dy/length
        y=root[1]+s*dy+cross*dx/length
        z=root[2]+s*dz+bow*np.sin(np.pi*s)+width*(.046-.067*u*u+.058*u)
        tone=(.90+.098*(1.-u*u)+.038*np.cos(3*s+u)+.09*(u==0.))[...,None]*colour
        f=mesh.grid(*x.shape)[:,::side]
        if tag==9:
            stripe=smooth(1.6,1.3,abs(x-.52*y+5.6))*smooth(5.,9.,y)*smooth(23.,20.,y)
            tone=tone+(INK-tone)*stripe[...,None]
        if tag==6 and np.max(y)>38:
            # Split the dark fingers with cold shafts and a paler inner vane.
            tone=tone+np.array([.053,.052,.044])*(smooth(.71,1.,u)+.39*(u==0.))[...,None]
        self.add(x,side*y,z,f,tag*side,np.abs(y) if tag in (6,9) else t,tone,.57+.1*abs(u),
                 (x if tag==9 else t,u))

    def tail(self,side):
        for i in range(5):
            self.feather((-11.,.45+.32*i,.67),(-21.9+.9*i,.8+1.01*i,.15-.1*i),1.31,
                         side,8,PEARL,.41-.13*i)
        # The two central feathers twist independently as their webs narrow.
        t,u=np.meshgrid(np.linspace(0,1,27),[-1.,-.13,0.,.16,1.],indexing='ij')
        width=(.72-.53*t+.069*np.cos(6.1*t))*(1.-.95*t**14)
        x=-13.-43.3*t+.57*u*u*t**12
        y=side*(.56+.45*t+.28*np.sin(6*t)+u*width)
        z=1.28-.76*t+1.01*np.sin(5.3*t)+.47*u*width*np.sin(8*t+side)+.096*(1.-u*u)
        tone=np.array([.84,.77,.625])*(.91+.1*(1.-u*u)+.068*(u==0.))[...,None]
        self.add(x,y,z,mesh.grid(*x.shape)[:,::-side],7*side,t,tone,.61,(t,u))

    def wing(self,side):
        # Tapered propatagium; a slight hollow behind the elbow, then a
        # convex carpal leading edge. Substantial section even seen edge on.
        rows=[(2.4,-5.7,4.,1.24,1.68),(6.,-5.,3.18,1.65,1.25),(11.,-4.1,3.68,1.77,.89),
              (17.,-2.94,5.82,2.14,.66),(22.,-1.32,7.23,2.32,.61),(25.,.38,7.04,2.2,.53),
              (29.,1.6,6.31,1.92,.36),(33.,2.8,4.73,1.52,.18),(35.,3.1,3.66,1.31,.062)]
        y,a=np.meshgrid(np.linspace(2.4,35,32),np.arange(22)*np.pi/11,indexing='ij')
        base,nose,mid,depth=profile(rows)(y).transpose(2,0,1)
        x=.5*(base+nose+(nose-base)*np.cos(a))
        z=mid+depth*np.sin(a)*(.92+.36*np.cos(a))-.24*(1-np.cos(a))
        rings=np.arange(y.size).reshape(y.shape)
        f=np.column_stack((rings,rings[:,0])).ravel()[mesh.grid(len(y),23)]
        # The dark diagonal grows through the greater coverts but does not
        # wrap across the entire white underwing.
        stripe=smooth(.98,0.65,abs(x-.52*y+5.6)/1.92)*smooth(5.,9.,y)*smooth(23.,20.,y)*smooth(-.06,.22,np.sin(a))
        tone=PEARL+(INK-PEARL)*stripe[...,None]
        self.add(x,y*side,z,f[:,::side],side*5,y,tone,.65,(x,np.sin(a)))
        for j in range(12):
            s=j/11
            self.feather((-1.4+3.62*s,3.31+17.6*s,1.56+.41*s),
                         (-11.12+3.82*s-.41*np.sin(5*s+j*.7),4.34+19.7*s,.45+.37*s+.061*np.sin(3*j)),
                         1.75,side,6,PEARL*(.96+.037*np.sin(7*j)),.19,.25,7)
        # Spreading primaries; the last dark fingers are long and narrow.
        for j,(xend,yend) in enumerate([(-7.23,26.8),(-7.6,29.3),(-8.1,31.9),(-8.47,34.2),
                    (-8.48,36.38),(-8.39,38.2),(-7.92,40.5),(-7.21,42.71),(-5.95,44.91),(-4.39,46.21)]):
            s=j/9
            colour=PEARL if j<6 else INK*(1.+(9-j)*.38)
            self.feather((1.37+3.75*s,19.8+9.35*s,1.93-.21*s),(xend,yend,.75-2.24*s*s),
                         2.1-.53*s,side,6,colour,.33,-1.03*s,12)
        # Scalloped shingled dorsal coverts, laid over the remex roots.
        for j in range(15):
            s=j/14
            y0=4.8+23.1*s
            _,nose,mid,depth=profile(rows)(y0)
            self.feather((nose-1.25,y0,mid+.63*depth),(-6.19+7.82*s,y0+1.97,1.58+.47*s),
                         1.61,side,9,PEARL,.41,-.08,8)

    def write(self,lib):
        self.hull(BODY,61,32,1,PEARL,.66)
        # Horn and mandible separated by a tapering, dark tomial line.
        self.hull([(12.7,3.4,2.19,1.15),(14.,3.48,2.18,1.22),(15.8,3.16,2.15,.88),
                   (17.91,2.64,2.08,.42),(19.18,2.04,1.89,.069)],14,14,2,[.94,.388,.023],.31)
        self.hull([(12.78,2.15,1.16,.89),(14.,2.14,1.39,1.17),(16.,2.13,1.68,.78),
                   (18.9,1.94,1.82,.095)],11,12,2,[.88,.251,.012],.37)
        self.hull([(13.1,2.37,2.,1.08),(14.,2.28,2.10,1.19),(16.,2.19,2.07,.77),
                   (18.86,2.03,1.91,.121)],11,8,2,[.288,.081,.013],.48)
        for side in (-1,1):
            self.head(side);self.wing(side);self.tail(side)
        p,f,uv,rig,c=zip(*self.parts)
        starts=np.cumsum([0]+[len(v) for v in p[:-1]])
        lib.add('SM_Tropicbird','M_Tropicbird',np.vstack(p)*.01,np.vstack([a+b for a,b in zip(f,starts)]),
                uv=np.vstack(uv),uv1=np.vstack(rig),c=np.vstack(c),nanite=False,collision=False)


def build(lib):
    directory=Path(__file__).parent/'shaders'
    joint=(directory/'tropic_joint.hlsl').read_text()
    motion=dict(Rig='UV1',Stroke='V:0,0,0',Bearing='V:0,0,0',Wake='V:0,0,0')
    skin=block('Folded vanes and orbital stripe',joint+(directory/'tropic_plume.hlsl').read_text(),
               'Albedo Nrm Rough Spec',Chart='UV',Tint='Vertex',Film='Alpha',**motion)
    fold=block('Carpal recovery and paired rectrices',joint+(directory/'tropic_flight.hlsl').read_text(),
               'Bend',**motion)
    lib.material('M_Tropicbird',skin,fold,double=True,instance=True)
    Longtail().write(lib)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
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
