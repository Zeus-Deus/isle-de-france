"""Pigment studies for the oilcloth, reed twill, glaze and portrait. No light baked in."""
import numpy as np
from numpy import exp,sin,cos
from PIL import Image
from tailor_mesh import TILES


def layers(rng,n,pitch,width=None):
    arr=rng.standard_normal((max(2,n//pitch),max(2,n//(width or pitch)))).astype('f')
    return np.asarray(Image.fromarray(arr).resize((n,n),Image.Resampling.BICUBIC))


def g(x,m,w):return exp(-((x-m)/w)**2)


def stain(a):
    n=1024;rng=np.random.default_rng(152 if a.neri else 914)
    y,x=np.mgrid[:n,:n].astype('f');u=(x-16)/992;v=(y-16)/992
    # Coordinates of the portrait tile in millimetres. Keep all orbital and lip work
    # well inside the planar patch. Freckling and pore contrast vary with site.
    l=(u-.5)*210;z=126-v*292;d=abs(l);b=d-1000*a.eye[1]
    fuzz=layers(rng,n,7);speck=layers(rng,n,2);cloud=layers(rng,n,34)
    pigment=layers(rng,n,110)*2+cloud*1.6+fuzz*1.8+speck*2+layers(rng,n,1)*2.1
    c=np.array([178,112,78] if a.neri else [137,81,55],dtype='f')+pigment[...,None]
    def wash(mask,tone):
        c[:]+=mask[...,None]*np.array(tone,'f')
    wash(g(z,-31,17)*g(d,45,20),[9,-3,-1])
    wash(g(z,-42,10)*g(d,0,19),[8,-2,1])
    wash(g(z,-1,15)*g(b,0,22),[-19,-15,-7])
    wash(g(z,-11,6)*g(b,1,16),[-6,-4,2])
    wash(g(z,-5,9)*g(b,-14,5),[9,-3,-1])
    wash(g(z,-25,17)*g(d,0,9),[4,5,4])
    wash(g(z,-45,5)*g(d,12,4),[-16,-12,-7])
    wash(g(z,-46,17)*g(d,74,13),[8,-3,1])
    # Small asymmetries: sun pigment, broken capillaries and expression lines.
    for _ in range(160 if a.neri else 355):
        cx=rng.normal(0,39);cy=rng.uniform(-85,68)
        if abs(cx)<14 or abs(cx)>74 or abs(cy)<6:continue
        ix,iy=round(512+cx*992/210),round(16+(126-cy)*992/292)
        r=rng.uniform(.17,1.05);sl=np.s_[iy-10:iy+10,ix-10:ix+10]
        c[sl]-=(g(l[sl],cx,r)*g(z[sl],cy,.82*r)*rng.uniform(4,26))[...,None]*[1,.74,.57]
    age=.32 if a.neri else 1.
    for j in range(4):
        arc=25+j*6.2+sin(l/8+j*.8)*.72+.35*fuzz+.0018*l*l
        wash(g(z,arc,.39+j*.045)*g(d,0,39)*age,[-19,-12,-7])
        wash(g(z,arc+.82,.4)*g(d,0,38)*age,[6,4,3])
        arc=(b*.54-9)*(j-1.6)-4+j*.7+.25*fuzz
        wash(g(z,arc,.44)*g(b,24,7)*age,[-24,-16,-11])
    for j in range(2):
        arc=-12-j*2.7+.019*b*b+.11*b+.23*fuzz
        wash(g(z,arc,.5)*g(b,4,15)*age,[-22,-15,-9])
        wash(g(d,3+1.4*sin(z/6+j)+j*2+.18*fuzz,.63)*g(z,21,8)*age,[-20,-14,-9])
    fold=19+(-z-45)*.55-.004*(-z-45)**2+.4*fuzz
    wash(g(d,fold,1.25)*g(z,-61,18)*(.42+.45*age),[-24,-17,-10])
    lipz=-67 if a.neri else -70
    lip=g(d,0,23)**.75*exp(-((z-lipz-.003*d*d)/(8 if a.neri else 9))**4)
    wash(lip,[1,-17,0]);wash(lip*sin(l*5+fuzz*.45),[3,2,2])
    if not a.neri:
        shadow=g(z,-94,20)*(1-g(z,-75,11)*g(d,0,24))+g(d,52,15)*g(z,-71,25)+g(z,-58,5)*g(d,0,24)
        wash(shadow,[-16,-7,0]);wash(np.maximum(0,-speck-1.1)*shadow,[-34,-26,-17])
    return c


def iris(a,x,y,rng):
    dx=(x-256)/240*18;dy=(y-256)/240*18
    t=np.arctan2(dy,dx);r=np.hypot(dx,dy);n=512
    p=layers(rng,n,2);f=layers(rng,n,6)
    c=(np.array([219,209,187])+p[...,None]*2+f[...,None])*np.ones((n,n,1))
    c-=np.clip((r-5)/10,0,1)[...,None]*[15,44,37]
    for i in range(7):
        vein=g(dy,5*sin(dx*.4+i*3)+.09*f+i-3,.08)*np.clip((abs(dx)-5)/5,0,1)
        c-=vein[...,None]*[18,46,34]
    spokes=sum(sin(t*k+sin(r*2+k)*.5+r*.4+k) for k in (22,48,57,79,107,141,174))
    warm=(12*g(r,3.8,1.1)+spokes*5+5*p+3*f+6*sin(12*t))
    inside=np.array([107,79,45] if a.neri else [93,55,30])+warm[...,None]*[1,.69,.34]
    inside*=1-.56*g(r,5.65,.43)[...,None]
    pupil=2.58+.028*sin(14*t)
    inside=np.where((r<pupil)[...,None],[14,10,9],inside)
    return np.where((r<5.94+.021*f)[...,None],inside,c)


def atlas(a,out):
    rng=np.random.default_rng(28+int(a.neri));tex=np.zeros((2048,2048,3),np.uint8)
    for name,(x0,y0,width,height) in TILES.items():
        if name=='ivory':continue
        n=width+32;y,x=np.mgrid[:n,:n].astype('f')
        f=layers(rng,n,2);cloud=layers(rng,n,41);grain=layers(rng,n,1)
        twill=sin(x*2.2)*cos(y*2.3)+sin((x+y)*1.7)
        flake=3*layers(rng,n,9)+grain*3+5*cloud+layers(rng,n,150)*5
        if name=='skin':c=stain(a)
        elif name=='eye':c=iris(a,x,y,rng)
        elif name=='hair':
            v=227+layers(rng,n,44,2)*15+f*10+grain*6+layers(rng,n,5)*7
            if not a.neri:v+=13*sin(x*.53+1.3*sin(y*.3))
            c=np.repeat(v[...,None],3,2)
        elif name=='thread':
            v=232+grain*4+cloud*2.7+f*3+layers(rng,n,6)*2.1
            c=np.repeat(v[...,None],3,2);c[-104:,-104:]=255
        elif name=='hide':
            marks=np.clip((f+.43*cloud-1.)*7,0,24)
            c=(224+flake+f*6+marks)[...,None]*[1,.985,.975]
        elif name=='cloth':
            weave=twill*6+sin(x*3.1+y*.02)*4+layers(rng,n,55,2)*4+layers(rng,n,2,48)*3
            c=(226+weave+flake)[...,None]*[1,.994,.985]
            if a.neri:
                for t in (x+y,x-y):
                    edge=abs((t+1.2*cloud+.3*f)%96-48)
                    c-=(g(edge,0,4)*38)[...,None];c+=(g(edge,1,1)*((x//5)%2)*59)[...,None]
        else:
            # Oil bloom, short pale rub marks, random splashes and tide line; V grows downward.
            rise=y/n+.021*cloud+.007*layers(rng,n,7)+.002*grain
            damp=np.clip((rise-.58)*3.25,0,1)
            w=228+flake+layers(rng,n,62,4)*4+f*4+twill*3-26*damp+14*g(rise,.83,.009)
            for i in range(720):
                j,k=rng.integers(17,n-17,size=2);r=rng.uniform(1,6 if i%7 else 11)
                sl=np.s_[j-16:j+17,k-16:k+17];d=np.hypot(x[sl]-k,(y[sl]-j)*rng.uniform(.7,1.15))
                w[sl]+=(g(d,r,1.2)*12-(d<r)*rng.uniform(8,38))*(.4+j/n)
            for x1 in (29,n-29):
                w-=g(x,x1,5)*25;w+=g(x,x1,1.8)*((y%14)<9)*70
            for y1 in (32,n-36,n-48):
                w-=g(y,y1,4)*38;w+=g(y,y1,1.6)*((x%15)<10)*67
            c=w[...,None]*[1,.99,.96]
        tex[y0-16:y0-16+n,x0-16:x0-16+n]=np.clip(c,0,255).astype('u1')
    Image.fromarray(tex).save(out/('T_'+a.name+'.png'),compress_level=6)
