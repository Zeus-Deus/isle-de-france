"""Beach forest, two strands of dried tide wrack and windblown litter. Metres."""
from pathlib import Path
import numpy as np
from terrain import coast,sand
from ensemble import MASSIF


def grove(f):
    rng=np.random.default_rng(20291)
    boles=[]
    def tree(kind,x,edge,angle,size,lean=0):
        y=edge+coast(x); z=sand(x,y)-.097*size
        palm=type(kind)==int
        names=(f'SM_Palmwood{kind}',f'SM_Fronds{kind}') if palm else (f'SM_Filao{kind}Bark',f'SM_Filao{kind}Leaf')
        # Partition leaf/trunk stands identically. This keeps corresponding pose indices
        # aligned in editor, even outside the area where collision is wanted.
        solid=kind!='Far' and abs(x)<61 and edge<26
        near=solid or kind=='Far' and abs(x)<65 and edge<44
        for i,k in enumerate(names):
            # Keep fine sprays out of the opaque RT proxy. They still cast dynamic
            # masked shadows and participate in screen-space lighting and reflections.
            f.add(k,x,y,z,angle,size,lean,trace=near and (palm or i==0),collision=i==0 and solid,partition=near)
        boles.append([x,y])
    # The sea side is sinuous; the inner stands diverge around the little crest window.
    for t in [('C',-7.9,10.6,-11,1.02), ('A',-14.7,8.,14,.92), ('D',-5.3,15.,-32,.87), ('A',9.8,11.3,18,1.12),
              ('B',16.65,14.4,-20,1.05),('C',23.1,8.5,9,.95),('B',-19.8,12.4,8,1.11),('D',-28,8.8,-33,.97),
              (1,-13.,16.,24,1.07),(0,14.4,5.75,13,.87),(2,19.5,7.85,17,.85),(1,25.9,12.1,-21,1.15),
              (2,-10.9,9.3,-32,.96),(0,-23.,5.6,-17,1.06),(1,9.0,19.5,-17,.94),(2,-3.3,20,36,.81),
              (2,18.3,9.7,26,.99),(0,-31,10,-16,.84)]:tree(*t)
    for i in range(1700):
        x=rng.uniform(-210,210); a=rng.uniform(7.5,94)
        y=a+coast(x)
        if a<9+3.1*np.sin(x*.167) or abs(x)<26 and a<16:continue
        # Open up around the sunlit face at yaw 80 degrees. Only low plants here.
        if abs(x-.15*(y-3))<5.4+.22*y and y<62:continue
        b=np.asarray(boles)
        if ((b[:,0]-x)**2+(b[:,1]-y)**2).min()<(3.8 if a<30 else 6.65)**2:continue
        if abs(x)>76 and abs(x)<106 and a>63:continue
        if rng.random()<(.4 if a<25 else .12): kind=int(rng.integers(3))
        elif abs(x)>68 or a>28:kind='Far'
        else:kind=str(rng.choice(['A','B','C','D']))
        size=rng.uniform(.72,1.23)*(1. if a<45 or abs(x)>60 else .63)
        tree(kind,x,a,rng.uniform(-71,74) if a<20 else rng.uniform(-180,180),size,rng.normal(0,3.8))
    f.singles.extend(MASSIF)
    return np.array(boles)


class Ground:
    """Interpolate the exported triangular surface, including every track and sand wave."""
    def __init__(self,d):
        import json
        path=Path(d)/'SM_Beach.bin';_,n,_,_=np.fromfile(path,'<u4',4)
        p=np.memmap(path,mode='r',dtype='<f4',offset=16,shape=(n,18))
        if (Path(d)/'grid.json').is_file():
            nx,ny=json.loads((Path(d)/'grid.json').read_text());p=p[:nx*ny]
        self.x=np.unique(p[:,0]);self.g=p[:,:3].reshape(len(self.x),-1,3)
        assert (self.x==self.g[:,0,0]).all()
        zero=np.argmin(abs(self.x));self.a=self.g[zero,:,1]-coast(self.x[zero])
    def height(self,x,y):
        i=np.clip(np.searchsorted(self.x,x)-1,0,len(self.x)-2)
        u=(x-self.x[i])/(self.x[i+1]-self.x[i]);g=self.g
        a=y-((1-u)*g[i,0,1]+u*g[i+1,0,1]-self.a[0]);j=np.clip(np.searchsorted(self.a,a)-1,0,len(self.a)-2)
        v=(a-self.a[j])/(self.a[j+1]-self.a[j]);l=np.minimum(u,v);h=np.maximum(u,v)
        return (1-h)*g[i,j,2]+l*g[i+1,j+1,2]+(h-l)*np.where(u>v,g[i+1,j,2],g[i,j+1,2])


def jetsam(f,woods,d):
    r=np.random.default_rng(7445)
    # number of variations, sink in mm, tilt sampling radius in m, cull range in m
    types={'Needles':(5,-.35,.055,13),'Twig':(5,.92,.07,21),'Grass':(5,.22,.038,17),
           'Sargassum':(5,1.6,.037,21),'Finger':(5,2.4,.032,20),'Colony':(4,2.5,.04,24),
           'Wood':(5,4.,.123,36),'Shell':(6,.9,.025,15),'Cone':(4,.86,.019,13)}
    scatter={k:[] for k in types}
    def land(k,x,y,idx=0,size=0,yaw=None):
        count=types[k][0]
        if not idx:idx=int(r.integers(1,count+1))
        if not size:size=r.uniform(.69,1.13) if k!='Shell' else r.uniform(.48,1.04)
        if yaw is None:yaw=r.uniform(-180,180)
        scatter[k].append((idx,x,y,size,yaw))
    def loose(k,x,y,spread,amount):
        for j in range(amount):land(k,x+r.normal(0,spread),y+r.normal(0,.66*spread))
    # Trapped wrack and woody sections. Some collect only a few grass strands;
    # the broken stack nearest the low walk is the one large coral group.
    catches=[(-.56,4.55,-18,1.03,1.),(-2.51,2.14,17,.63,.77),(5.83,4.29,11,.82,1.26),
             (2.6,2.13,-6,.43,.68),(-4.12,2.96,34,.78,.89),(-12.2,2.95,41,1.24,.91),(17.12,6.03,4,.58,1.33)]
    shape=np.random.default_rng(9541)
    for j,(x,y,angle,scale,width) in enumerate(catches):
        land('Wood',x,y,int(r.integers(3,6)),scale,angle)
        if j==0:
            land('Finger',x-.084,y+.117,5,1.,angle-41);land('Colony',x+.19,y+.161,4,.92,angle+79)
        elif j in (1,3,5):
            land('Finger',x+shape.uniform(-.165,.2),y+shape.uniform(-.141,.135),j%4+1,shape.uniform(.45,.86),shape.uniform(-180,180))
        elif j in (2,4):
            land('Colony',x+shape.uniform(-.15,.22),y+shape.uniform(-.23,-.074),j//2,shape.uniform(.55,.83),shape.uniform(-180,180))
        sgn=shape.choice([-1.,1.]);off=shape.uniform(.076,.29)*sgn
        loose('Shell',x,y,.25*width,4);loose('Grass',x+off,y-.14*width,.13*width,4);loose('Sargassum',x-.62*off,y-.06*scale,.095*width,3)
    for j in range(155):
        x=r.uniform(-63,63);edge=2.3+.29*np.sin(.39*x)+.22*np.sin(.56*x+.55)+r.normal(0,.195)
        if j%5==1:edge*=.48
        if j%7==0:edge+=r.uniform(1,2.2)
        y=coast(x)+edge
        if abs(x)<4.2 and abs(y-3)<.47:continue
        if r.random()<.77:
            count=int(r.integers(2,10));angle=12+24*np.cos(x*.235)
            for i in range(count):
                k='Grass' if r.random()<.61 else 'Sargassum';t=r.normal(.0,.21)
                land(k,x+t,y+.29*t+r.normal(0,.056),yaw=angle+r.normal(0,38))
        else:loose('Shell',x,y,.34,4)
        if r.random()<.23:land('Wood',x+r.uniform(-.35,.35),y,yaw=r.normal(8,24))
        if r.random()<.51:land(str(r.choice(['Finger','Colony'])),x,y,int(r.integers(1,4)))
    for j in range(360):
        x=r.uniform(-61,61);y=coast(x)+r.uniform(-1.65,6.4)
        k=str(r.choice(['Finger','Colony','Shell','Grass'],p=[.22,.16,.48,.14]))
        land(k,x,y,int(r.integers(1,4)),r.uniform(.46,.93))
    for x,y in woods:
        if abs(x)>64 or y-coast(x)>25:continue
        for i in range(12):
            dx=x+r.normal(0,2.25);dy=y+r.normal(-1.,1.72)
            if dy-coast(dx)<4.25:continue
            loose('Needles',dx,dy,.55,int(r.integers(5,17)))
            if r.random()<.44:loose('Twig',dx,dy,.67,int(r.integers(1,5)))
            if r.random()<.45:loose('Cone',dx,dy,.45,int(r.integers(1,4)))
    for i in range(30):
        dx=r.normal(-5.4,1.63);dy=r.normal(10.03,1.48)
        loose('Needles',dx,dy,.4,11);loose('Cone',dx,dy,.56,1); loose('Twig',dx,dy,.42,2)
    # Alongshore flow traps frayed strands and partially buries them against wood.
    # Draw from separate seeds to preserve all earlier cluster transforms.
    mat=np.random.default_rng(9071)
    for x,y,angle,size,width in catches:
        phi=np.radians(angle);c,s=np.cos(phi),np.sin(phi)
        for j in range(int(mat.integers(16,26))):
            at=mat.uniform(-.255,.239)*(.46+.54*size);across=mat.normal(-.085,.043)*width+.026*np.cos(23*at)
            k='Grass' if mat.random()<.67 else 'Sargassum'
            scatter[k].append((int(mat.integers(1,6)),x+c*at-s*across,y+s*at+c*across,mat.uniform(.29,.83),angle+mat.normal(-13.,36.)))
    # Dense brown rafts where branchlets catch on the lee side of the nearest
    # filao roots, leaving wind-scoured gaps between the fans.
    for x,y in woods:
        if abs(x)>31 or y>21:continue
        for j in range(13):
            angle=mat.uniform(-np.pi,np.pi)
            dist=mat.uniform(.31,2.3)
            cx=x+dist*np.cos(angle);cy=y+dist*np.sin(angle)
            if cy-coast(cx)<5.4:continue
            for i in range(int(mat.integers(9,24))):
                shift=mat.normal(0,.27);offset=mat.normal(0,.098)
                scatter['Needles'].append((int(mat.integers(1,6)),cx+shift,cy+.24*shift+offset,mat.uniform(.78,1.42),mat.normal(8.,43.)))
            for i in range(int(mat.integers(1,4))):
                scatter['Cone'].append((int(mat.integers(1,5)),cx+mat.normal(0,.174),cy+mat.normal(0,.094),mat.uniform(.87,1.35),mat.uniform(-180,180)))
    # A secondary fan of detached needles in the shade at the walking start.
    for j in range(71):
        cx=mat.normal(-5.96,.97);cy=mat.normal(10.21,.84)
        for i in range(int(mat.integers(6,15))):
            scatter['Needles'].append((int(mat.integers(1,6)),cx+mat.normal(0,.19),cy+mat.normal(0,.115),mat.uniform(.73,1.41),mat.normal(16.,32.)))
    # Submerged pockets of broken coral. Favour the lee of the ledges and
    # tidal shallows. Leave broad open sand between the pockets, particularly
    # in front of the start to make the focusing light legible when wading.
    flat=np.random.default_rng(5504)
    patches=[(-6.9,-1.47,23),(6.37,-2.16,19),(4.55,-3.22,25),(-3.43,-3.86,14),
             (1.22,-1.91,17),(.11,-4.73,12),(-2.01,-2.3,9),(8.44,-1.13,18)]
    for i in range(84):
        x=flat.uniform(-60,60)
        if abs(x)>8:patches.append((x,flat.uniform(-5.3,-1.1),int(flat.integers(5,20))))
    for x,bar,count in patches:
        for i in range(count):
            a,b=flat.normal(size=2)*[.34,.113]
            xx=x+a;yy=bar+coast(xx)+b+.25*a
            which=str(flat.choice(['Colony','Finger','Shell'],p=[.22,.33,.45]))
            scale=.23+.97*flat.beta(1.7,2.4)
            scatter[which].append((int(flat.integers(1,types[which][0]+1)),xx,yy,scale,flat.uniform(-180,180)))
    h=Ground(d).height
    for k,data in scatter.items():
        idx,x,y,size,yaw=np.asarray(data).T
        count,sink,width,cull=types[k];z=h(x,y)-sink*.001*size;w=width*size
        dx=(h(x+w,y)-h(x-w,y))/(2*w);dy=(h(x,y+w)-h(x,y-w))/(2*w)
        angle=np.radians(yaw);cos=np.cos(angle);sin=np.sin(angle)
        pitch=np.arctan(dx*cos+dy*sin);roll=np.arctan((dx*sin-dy*cos)*np.cos(pitch))
        for a,b,c,g,m,j,t,u in zip(idx,x,y,z,yaw,size,np.degrees(pitch),np.degrees(roll)):
            scale=j
            if k in ('Sargassum','Grass'):
                scale=(j*mat.uniform(.9,1.23),j*mat.uniform(.76,1.11),j*mat.uniform(.36,.79))
                g-=.0004
            if k=='Wood':
                for cx,cy,angle,size,width in catches:
                    if b==cx and c==cy:scale=(j,j*width,j*min(1.09,width))
            if k in ('Wood','Colony','Finger'): g-=.00172
            f.add(f'SM_Wrack{k}{int(a)}',b,c,g,m,scale,t,u,folder='Wrack',shadow=k!='Needles',trace=k in ('Wood','Finger','Colony'),cull=cull)
