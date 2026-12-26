"""Pic-Pic, Mauritius Grey White-eye. Local centimetres; +X toward bill, +Z up.
UV1.y is signed by side: 1 contour, 2 bill, 3 orbit, 4 leg, 5 toes,
6 rectrices, 7 remiges and coverts. Wings store the open pose in UV0 and
UV1.x; RGB carries feather coordinates and shade. Elsewhere RGB is linear
reflectance, A roughness, UV0 surface chart and UV1.x the joint weight.
"""
import argparse
from pathlib import Path
import re
import sys
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from assets import Assets, block, mesh


def forks():
    text=(HERE.parents[1]/'Source/Morne/PicPic.h').read_text()
    part=text.split('Vec Forks[]={')[1].split('};')[0]
    return np.array([s.split(',') for s in re.findall(r'[{]([^}]+)[}]',part)],float)


def twist():
    text=(HERE.parents[1]/'Source/Morne/PicPic.h').read_text()
    return np.fromstring(text.split('int Twist[]={')[1].split('};')[0],sep=',')


def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)


def mix(a,b,t):
    return np.array(a)+(np.array(b)-np.array(a))*np.asarray(t)[...,None]


def norm(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1.e-12)


def cols(*channels):
    return np.stack(np.broadcast_arrays(*channels),axis=-1)


def rings(n,m):
    k=np.arange(n*m).reshape(n,m)
    return np.c_[k,k[:,0]].ravel()[mesh.grid(n,m+1)][:,::-1]


class Shape:
    def __init__(self):
        self.parts=[]
        self.size=0

    def add(self,p,f,tag,tone,film,uv=None,w=0.):
        shape=p.shape[:-1]
        if uv is None:uv=p[...,[0,2]]*.41
        colour=np.broadcast_to(tone,p.shape)
        self.parts.append((p.reshape(-1,3),f+self.size,uv.reshape(-1,2),
                           cols(np.broadcast_to(w,shape),tag).reshape(-1,2),
                           cols(*np.moveaxis(colour,-1,0),film).reshape(-1,4)))
        self.size+=p.size//3

    def cord(self,points,radii,tag,tone,n=7,w=0.,grain=False):
        p=np.array(points,float)
        tang=norm(np.gradient(p,axis=0))
        u=np.eye(3)[np.argmin(abs(tang[0]))]
        axes=[]
        for d in tang:
            u=norm(u-u.dot(d)*d);axes.append(u)
        a=np.array(axes)[:,None,:];b=np.cross(tang[:,None,:],a)
        phi=np.arange(n)*np.pi*2/n
        shell=np.cos(phi)[:,None]*a+np.sin(phi)[:,None]*b
        v=p[:,None,:]+np.asarray(radii)[:,None,None]*shell
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))][:,None]
        light=.93+.07*np.cos(3*phi+.73*s)
        if grain:light*=.92+.19*np.sin(phi*4+s*.07)+.11*np.sin(phi*2.7+.3*s)
        self.add(v,rings(len(p),n),tag,light[...,None]*tone,.71 if grain else .46,
                 cols(s*.117,phi/6.283),np.broadcast_to(np.asarray(w).reshape(-1,1),v.shape[:-1]))

    def write(self,lib,name):
        p,f,uv,rig,c=[np.vstack(x) for x in zip(*self.parts)]
        lib.add('SM_'+name,'M_'+name,.01*p,f,uv=uv,uv1=rig,c=c)


# Sagittal sections: mantle & crown, then throat/keel; cheek widens under the eye.
PROFILE=np.array([
    [-2.84,1.97,1.78,.18],[-2.51,2.24,1.58,.48],[-2.17,2.51,1.39,.67],
    [-1.57,2.92,1.16,.94],[-.83,3.33,1.07,1.19],[-.14,3.56,1.09,1.27],
    [.51,3.65,1.26,1.22],[.88,3.79,1.51,1.09],[1.14,4.11,1.79,1.02],
    [1.50,4.38,2.18,1.02],[1.88,4.44,2.53,.975],[2.25,4.34,2.78,.84],
    [2.54,4.11,3.06,.59],[2.72,3.82,3.28,.32],[2.81,3.64,3.4,.15]])
FORM=PchipInterpolator(PROFILE[:,0],PROFILE[:,1:])


class PicPic(Shape):
    def skin(self):
        x,a=np.meshgrid(np.linspace(-2.84,2.81,67),np.linspace(0,2*np.pi,41),indexing='ij')
        top,base,breadth=np.moveaxis(FORM(x),-1,0)
        h=np.sin(a);y=breadth*np.cos(a);z=.5*(top+base+h*(top-base))
        neck=smooth(.3,1.37,x+.25*(z-3))
        crown=smooth(.6,1.58,x)
        c=mix([.161,.151,.126],[.139,.145,.143],crown)
        c=mix(c,[.279,.27,.25],smooth(.63,-.43,h))
        c=mix(c,[.423,.410,.368],smooth(-.18,-.9,h))
        c=mix(c,[.485,.434,.332],smooth(.78,1.94,x)*smooth(3.38,2.88,z))
        c=mix(c,[.328,.315,.275],smooth(-1.64,-2.61,x)*smooth(-.15,.88,h))
        # Soft lores and a faint, broken brow. No white spectacle.
        lore=np.exp(-((z-3.57+.092*(x-2.))/.144)**2)*smooth(1.47,2.28,x)
        c=mix(c,[.045,.042,.034],lore)
        c=mix(c,[.258,.253,.22],np.exp(-((z-3.88)/.092)**2-((x-2.12)/.51)**2)*.69)
        c*=1.+(.04*np.sin(7*x+1.6*np.cos(5*a))+.027*np.sin(11*a-5.8*x))[...,None]
        self.add(cols(x,y,z),mesh.grid(*x.shape)[:,::-1],1,c,.763,cols(x*.41,a*3/(2*np.pi)),neck)
        for rows,ink in [([(2.52,3.787,3.51,.251),(2.9,3.691,3.49,.18),
                           (3.4,3.543,3.43,.094),(3.73,3.326,3.31,.014)],[.018,.016,.014]),
                         ([(2.54,3.498,3.338,.229),(2.9,3.481,3.365,.17),
                           (3.41,3.425,3.368,.083),(3.709,3.32,3.303,.014)],[.035,.029,.022])]:
            x,a=np.meshgrid(np.linspace(rows[0][0],rows[-1][0],15),np.arange(12)*np.pi/6,indexing='ij')
            top,base,width=np.moveaxis(PchipInterpolator(np.array(rows)[:,0],np.array(rows)[:,1:])(x),-1,0)
            self.add(cols(x,width*np.cos(a),.5*(top+base+np.sin(a)*(top-base))),rings(*x.shape),
                     2,ink*(.77+.22*np.sin(a))[...,None],.32,w=1.)

    def face(self,side):
        # Convex cornea and pupil set into the living section, not a sphere
        # pasted onto the outside of the skull. Specular only, no baked glint.
        a=np.arange(12)*np.pi/6
        r=np.array([.15,.84,1.,1.23])[:,None]
        x=2.888+.066*r*np.cos(a);z=3.592+.028*r*np.sin(a)-.101*(x-2.888)
        y=.18-.19*(x-2.888)+np.array([.012,.011,.014,-.008])[:,None]
        self.add(cols(x,side*y,z),rings(4,12)[:,::side],side*2,
                 np.array([[.004,.003,.003],[.005,.004,.004],[.033,.031,.026],[.014,.012,.011]])[:,None],.39,w=1.)
        r=np.array([.008,.079,.124,.147,.162,.178,.187,.192,.204,.221,.245])[:,None]
        a=np.arange(24)*np.pi/12
        x=2.045+r*np.cos(a);z=3.625+r*np.sin(a)*.973
        top,base,width=np.moveaxis(FORM(x),-1,0)
        y=width*np.sqrt(1.-((2*z-top-base)/(top-base))**2)
        y+=np.array([.119,.11,.092,.075,.054,.03,.021,.028,.034,.023,-.01])[:,None]
        pigment=np.array([[.005,.004,.004]]*3+[[.024,.016,.009],[.039,.026,.015],
                    [.011,.008,.006],[.026,.018,.012],[.147,.111,.075],[.21,.185,.144],
                    [.103,.091,.072],[.14,.137,.111]])[:,None,:]
        self.add(cols(x,side*y,z),rings(len(r),len(a))[:,::side],side*3,pigment,
                 .097+.48*smooth(.17,.198,r),w=1.)

    def feet(self,side):
        # The perch axis passes through the origin. Three forward toes and a
        # hooked hallux; the pads follow the actual 4.4 mm twig circumference.
        y=.475*side
        self.cord([[.02,y,1.69],[-.51,y,1.15],[-.52,y,1.03],[-.22,y,.63],[0,y,.307]],
                  [.149,.082,.067,.053,.077],4*side,[.119,.089,.071],9,[1,1,.95,.46,0])
        for j,k in enumerate([-.18,0,.18,-.067]):
            a=np.linspace(0,[1.76,2.35,1.98,-2.08][j],8)
            xyz=cols(.268*np.sin(a),y+k*side*np.linspace(0,1,8),.268*np.cos(a))
            self.cord(xyz,np.linspace(.059,.041,8),side*5,[.129,.097,.074],6)
            claw=np.linspace(a[-1],a[-1]+np.sign(a[-1])*.86,5)
            r=np.array([.265,.28,.282,.26,.226])
            self.cord(cols(r*np.sin(claw),xyz[-1,1],r*np.cos(claw)),[.04,.037,.029,.017,.007],
                      5*side,[.042,.034,.029],6)

    def feathers(self,side):
        # Rectrices: slightly notched, cream abraded vanes on the outer pair.
        t,l=np.meshgrid(np.linspace(0,1,10),[-1.,-.43,0.,.43,1.],indexing='ij')
        tip=(.21+.79*smooth(0.,.18,t))*(1.-.86*smooth(.86,1.05,t))
        f=mesh.grid(*t.shape)[:,::-side]
        for i in range(5):
            x=-1.98-(3.53-.056*abs(i-1)**1.68)*t
            y=.059+i*(.075+.068*t)+.229*tip*l
            z=2.02-.92*t-.048*i+.109*np.sin(np.pi*t)-.087*l*l+.047*l
            colour=mix([.083,.07,.054],[.192,.165,.135],.7*abs(l)**4+.27*t)
            self.add(cols(x,y*side,z),f,6*side,colour,.637,cols(t,l),t*(.13+.2175*i))
        # Shorter rump plumage steps down over and under the rectrix roots.
        for k in range(6):
            x=-1.85-(1.56-.075*k)*t
            y=.082*k+.188*tip*l
            z=(2.44-.084*k-.78*t+.039*np.sin(3*t)) if k<3 else (1.43+.03*k-.29*t)
            z=z+.051*(1.-l*l)*tip
            self.add(cols(x,side*y,z),f,6*side,[.218,.195,.16],.72,cols(t,l),t*.24)
        # Paired surfaces in folded and deployed form. Primary tips can split
        # on recovery without an on/off switch between two sets of wings.
        for layer,count in enumerate((16,12,10,8)):
            for i in range(count):
                j=i/(count-1)
                primary=smooth(.33,.96,j)
                width=(.344 if not layer else .294)*tip*(1.+.081*np.sin(1.76*i)+.092*l)
                # Longitudinal overlap wraps the tucked wing around the flank.
                startx=.345+.264*j+.089*layer
                endx=-1.95-1.42*primary if not layer else -2.05+.43*layer-.49*j
                x=startx+(endx-startx)*t
                height=2.12+1.04*j+.063*layer
                endz=(1.34+.55*j+.16*np.sin(j*np.pi)) if not layer else (1.41+.34*layer+.586*j)
                z=height+(endz-height)*t+.14*np.sin(t*np.pi)-width*l*.412+.056*t*np.sin(i*2.7)
                # Follow the cross-section, tucking the leading edge under the scapulars.
                top,base,breadth=np.moveaxis(FORM(np.maximum(x,-2.62)),-1,0)
                wall=breadth*np.sqrt(np.maximum(.18,1.-((2*z-top-base)/(top-base))**2))
                y=np.maximum(wall,.473+.236*j)+(.043+.035*layer)*smooth(0.,.26,t)
                y+=.028*np.cos(i*2.7)*t+width*(.081-.13*l*l)-.238*(1.-smooth(0.,.32,t))
                folded=cols(x,y*side,z)
                rooty=.70+(3.0-.69*layer)*j
                rootx=.02+.76*j+.03*layer
                if not layer:
                    endy=1.07+6.32*np.sin(j*1.41)
                    endx=-2.21-1.44*np.sin(j*np.pi)+2.32*j**4+.109*np.cos(i*4.6)
                else:
                    endy=1.+(5.62-.92*layer)*j
                    endx=-2.27+.54*layer-.45*np.sin(j*np.pi)+2.23*j**3
                dx,dy=endx-rootx,endy-rooty
                w=width*(1.71 if not layer else 1.91)/np.hypot(dx,dy)
                ox=rootx+dx*t+dy*l*w+.08*np.sin(t*np.pi)
                oy=rooty+dy*t-dx*l*w
                oz=2.86+.063*layer-.113*l*l*tip+.34*np.sin(np.pi*t)-.25*t-.39*j*j*t+.12*l*t*j
                shade=(.48+.083*layer+.041*np.sin(i*3.1))*(.87+.13*t)
                self.add(folded,f,7*side,cols(t,.5+.5*l,shade),.652,cols(ox,oy*side),oz)

    def contour(self,side):
        # Shingled, irregular plumes along scapular and throat tracts; embedded
        # follicle with a lifted tip. Keep the orbital disc clear.
        rng=np.random.default_rng(991+side)
        t,l=np.meshgrid([0.,.43,.79,1.],[-1.,0.,1.],indexing='ij')
        for patch in range(3):
            for i in range(42):
                w=rng.uniform(.064,.12)
                j=rng.uniform(0.,1.)
                if patch==0:
                    x=rng.uniform(-1.4,.51)-t*rng.uniform(.41,.78);a=.31+j*.96
                    color=[.167,.156,.132]
                elif patch==1:
                    x=rng.uniform(.03,1.67)-t*rng.uniform(.23,.44);a=-.73-j*.82
                    color=[.405,.384,.331]
                else:
                    x=rng.uniform(1.17,1.91)-t*rng.uniform(.18,.36);a=-.13-j*.44
                    color=[.239,.232,.202]
                a=a+l*w*(.38+.63*np.sin(np.pi*t))-.123*t
                top,base,breadth=np.moveaxis(FORM(x),-1,0)
                puff=.046*t-.025-.016*abs(l)
                y=(breadth+puff)*np.cos(a);z=.5*(top+base)+(puff+.5*(top-base))*np.sin(a)
                tone=np.array(color)*rng.uniform(.91,1.1)
                self.add(cols(x,side*y,z),mesh.grid(*t.shape)[:,::side],1,tone,.74,
                         cols(x*.41,a*3/(2*np.pi)),smooth(.3,1.37,x+.25*(z-3)))

    def build(self,lib):
        self.skin()
        for s in (-1,1):self.face(s);self.feet(s);self.feathers(s);self.contour(s)
        self.write(lib,'PicPic')

class Spray(Shape):
    bark=np.array([.135,.079,.047])

    def limb(self,points,r,n=7):
        if len(points)>2 and n>=8:
            knots=np.array(points);t=np.arange(len(points))
            s=np.linspace(0,len(points)-1,2*len(points)-1)
            path=PchipInterpolator(t,knots)(s)
            phase=knots[0,2]+s*4
            path[:,2]+=r[0]*.37*np.sin(phase)*np.sin(np.pi*s)
            r=np.interp(s,t,r)*(1.+.097*np.cos(phase))
            points=path
        self.cord(points,r,10,self.bark,n,grain=True)

    def flush(self,p,az,amount,sag=0.):
        # Short alternate side shoots; folded leaves on individual petioles.
        rand=self.rng.uniform
        d=np.array([np.cos(az),np.sin(az),rand(-.39,.89)-sag])
        h=np.array([-d[1],d[0],0.])
        u=np.linspace(0,1,amount+1)[:,None]
        shoot=p+u*rand(8.,16.)*d+1.6*h*u**2+[0.,0.,1.]*np.sin(u*3.1)
        self.limb(shoot,np.linspace(.155,.052,len(u)),4)
        for k,node in enumerate(shoot[1:]):
            v=norm(d*rand(.36,1.)+h*(-1 if k%2 else 1)*rand(.7,1.3)+[0,0,rand(-.8,.52)])
            base=node+v*.78
            self.limb([node,base],[.071,.041],3)
            axis=norm(np.cross(v,[0,0,1.])+[0,0,rand(-.67,.67)])
            up=np.cross(axis,v)
            a,l=np.meshgrid([0,.13,.31,.53,.73,.89,1.],[-1.,0.,1.],indexing='ij')
            size=rand(4.,8.1)
            width=.021+np.sin(np.pi*a)**rand(.61,1.06)*(.81+.35*a)*(1.+rand(-.19,.18)*l+.037*np.sin(23*a+5*l))
            bend=.123*np.sin(np.pi*a)-rand(.05,.4)*a*a+.057*abs(l)*width+.041*l*(a-.6)
            xyz=base+size*(a[...,None]*v+.242*(l*width)[...,None]*axis+bend[...,None]*up)
            age=rand(0.,1.)
            pigment=mix([.042,.086,.022],[.156,.199,.037],age**2)
            if rand(0,1)<.074:pigment=np.array([.227,.114,.036])
            self.add(xyz,mesh.grid(*a.shape)[:,::-1],12,pigment*(.75+.27*a[...,None]),.394,
                     cols(.02+.96*a,.5+.483*l))

    def build(self,lib):
        self.rng=np.random.default_rng(47921)
        # Splits from the second fork at ~1 m. Doglegs and subordinate laterals
        # connect the feeding shoots back to the same woody axes.
        root=np.array([53.,-24.,105.])
        for upper in (0,1):
            crotch=np.array([80.,-26.,154.]) if upper else np.array([98.,-14.,109.])
            self.limb([root,root*.57+crotch*.43+[3.,3.,-4.],crotch],[4.3,3.8,3.2],12)
            for left,lanes in [(True,[2,1,0]),(False,[3,4,5,6])]:
                at=crotch
                for i,lane in enumerate(lanes):
                    end=forks()[lane*2+upper]
                    sign=-1 if left else 1
                    joint=np.array([min(end[0]-29,crotch[0]+16+5*i),end[1]-sign*12,
                                    crotch[2]+9+9*i+6*upper])
                    r=2.86-i*.53
                    self.limb([at,at*.52+joint*.48+[-3.,0.,-3.],joint],[r,r-.29,r-.53],9)
                    at=joint
                    knuckle=end-[9.,sign*3.,6.]
                    elbow=.44*joint+.56*knuckle+[0.,-sign*6.,-3.]
                    self.limb([joint,elbow,knuckle,end],[1.41,.94,.46,.26],8)
                    for p in (joint,elbow,(elbow+knuckle)*.5):
                        for az in (1.76,-1.69,3.04):
                            self.flush(p,az+self.rng.uniform(-.91,.91),int(self.rng.integers(3,6)))
                    # Circular grip landings, axis local Y; continue into the
                    # fork rather than putting the toes on the point of a cone.
                    ang=np.deg2rad(twist()[lane*2+upper]);co,si=np.cos(ang),np.sin(ang)
                    orient=np.array([[co,si,0.],[-si,co,0.],[0,0,1.]])
                    for s in (-1,1):
                        seat=end+s*8.*orient[1]
                        path=end+cols(0,s*np.array([0,5,8,10,12.]),0)@orient
                        self.cord(path,[.264,.22,.22,.22,.156],11,self.bark,12,grain=True)
                        tip=path[-1]+[-3.4,s*1.6,-2.1]@orient
                        self.limb([path[-1],tip],[.165,.115])
                        self.flush(tip,3.14+ang+s*.48,4,1.08)
                        # Fruit/leaf axil at full neck extension.
                        bud=seat+[-3.31,0.,-.24]@orient
                        self.limb([path[-2],seat+[-1.85,s*.54,-.54]@orient,bud],[.119,.089,.059],5)
                        a,b=np.meshgrid(np.linspace(-1.51,1.51,6),np.arange(7)*np.pi*2/7,indexing='ij')
                        self.add(bud+cols(.219*np.cos(a)*np.cos(b),.216*np.cos(a)*np.sin(b),.25*np.sin(a)),
                                 rings(6,7),13,[.258,.144,.038],.414)
        self.write(lib,'PicPicSpray')


def surfaces(lib):
    rng=np.random.default_rng(2461)
    x,y=np.meshgrid(np.arange(512)/512,np.arange(512)/512)

    def field(s):
        q=gaussian_filter(rng.normal(size=x.shape),s,mode='wrap')
        return q/q.std()

    def save(name,g):
        Image.fromarray(np.uint8(np.clip(127.5+g*127.5,0,255))).save(lib.d/(name+'.png'))
        lib.texture(name,'data')

    # Layered contour feather tracts. Continuous tangent fibres break into
    # smaller packets at the end of each shingle, with interrupted pale tips.
    yy=y+.006*field(19)+.0015*field(7)
    xx=x+.013*field(24)
    scallop=np.cos(2*np.pi*yy*11)
    edge=np.mod(8*xx+.19*scallop,1.)
    barbs=.62*field((6,.76))+.34*np.sin((yy*143.+xx*10.+2.*scallop)*2*np.pi)
    vane=.46*barbs+.19*field(3)+.145*field(21)-.39*np.exp(-edge*13.)
    save('T_PicPicNap',cols(vane,.54*field((3,1)),.64*barbs))
    v=np.abs(2*y-1)
    vein=np.exp(-np.square(np.sin(np.pi*9*(x-v*.183-v*v*.045+.004*field(8)))*6.))
    rib=np.exp(-(v/.039)**2)
    fleck=field(3)+.84*field(12)
    stain=smooth(1.42,3.5,fleck)*smooth(.46,.93,v)
    save('T_PicPicBlade',cols(.14*fleck+.33*vein+.74*rib,stain*2-1,.38*field(1.2)+.36*field((8,2))))


def build(lib):
    surfaces(lib)
    def code(k):return (HERE/'shaders'/('picpic_'+k+'.hlsl')).read_text()
    params=dict(Chart='UV',Rig='UV1',Wing='V:0,0,0',Neck='V:0,0,0',Fan='V:0,0,0')
    skin=block('Smoke grey and umber vanes',code('joints')+code('nap'),'Albedo Nrm Rough Spec',
               Tint='Vertex',Film='Alpha',Nap='T_PicPicNap',**params)
    bend=block('Carpal fan and foraging reach',code('joints')+code('flight'),'Bend',**params)
    lib.material('M_PicPic',skin,bend,double=True,instance=True)
    blade=block('Leaf axils and fissured bark',code('spray'),'Albedo Nrm Rough Spec',
                Tint='Vertex',Film='Alpha',Chart='UV',Rig='UV1',Blade='T_PicPicBlade')
    lib.material('M_PicPicSpray',blade,double=True,instance=True)
    PicPic().build(lib);Spray().build(lib)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('source',type=Path,nargs='?',help='library to extend')
    args=parser.parse_args()
    if args.source is None and args.out.exists() and any(args.out.iterdir()):
        parser.error('specify an empty output or a source library to extend')
    library=Assets(args.out)
    if args.source is not None:library.join(args.source)
    build(library)
    library.commit()
