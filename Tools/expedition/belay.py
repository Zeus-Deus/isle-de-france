"""Trail survey furniture, markers and staging tackle. Metres; walk along +X."""
import numpy as np
from numpy import pi, sin, cos
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image
from assets import Assets, block, mesh
from hardware import Kit, basis, srgb

X,Y,Z=np.eye(3)
TAU=2*pi
IRON=('58564b',.62,.55,.69)
ZINC=('aaa99d',.43,.79,.55)
RUST=('824a30',.83,.21,.71)
SLATE=('383d3a',.54,.56,.47)
AMBER=('ce6336',.53,.39,.61)
BONE=('d0c4aa',.73,.02,.67)
TAPE=('e56c39',.79,0.,.99)
TIMBER='M_FieldTimber'


def grain(lib):
    # Periodic wood, a 0.48 x 1.28 m repeat. Slow tangential drift around knots,
    # torn-out earlywood and intermittent, very narrow splits in the sun face.
    rng=np.random.default_rng(7630)
    y,x=np.indices((1024,512),dtype='f')
    def band(h,w):
        q=gaussian_filter(rng.standard_normal(x.shape).astype('f'),(h,w),mode='wrap')
        return q/q.std()
    u=x+2.7*band(65,36)+1.2*band(21,19)+.32*band(4,4)
    pits=0
    for i in range(13):
        a=(x-rng.uniform(0,512)+256)%512-256
        b=(y-rng.uniform(0,1024)+512)%1024-512
        d=(a/rng.uniform(6,19))**2+(b/rng.uniform(15,35))**2
        u-=a*.90*np.exp(-d*.41)
        pits+=np.exp(-d*2)*(.51+.23*cos(21*np.sqrt(d)))
    def draw(q):return map_coordinates(q,[y,u],order=1,mode='grid-wrap')
    checks=draw(np.clip((band(61,.5)+.48*band(21,3)-1.79)*1.46,0,1))
    dry=band(38,34)
    rings=draw(band(95,3))
    fibre=draw(band(23,.53))
    grit=band(.45,.32)
    relief=.029*rings+.048*fibre+.014*grit-.42*checks-.14*pits
    tone=.52+.081*rings+.075*fibre+.051*grit+.065*dry-.40*checks-.36*pits
    rgb=np.stack([tone,.5-1.6*np.gradient(relief,axis=1),.5-np.gradient(relief,axis=0)],-1)
    Image.fromarray((255*rgb.clip(0,1)).astype('uint8')).save(lib.d/'T_TrailChecks.png')
    lib.texture('T_TrailChecks','data')
    # One opaque slot per complete object. UV1.y > 1 indicates cut timber/bark;
    # all remaining parts use Kit's metal/cloth convention.
    shader="""
float3 wood=Texture2DSample(Sawn,SawnSampler,TUV).rgb;
float3 patina=Texture2DSample(Grain,GrainSampler,TUV*float2(6.6,7.0)).rgb;
float3 wear=Texture2DSample(Grain,GrainSampler,TUV*float2(1.7,3.8)+.153).rgb;
float2 twill=Texture2DSample(Cloth,ClothSampler,TUV*1.2).rg*2.-1.;
float isBoard=step(1.5,Finish.y);
float linen=smoothstep(.78,.93,Finish.y);
float3 tint=Tone.rgb;
float salt=saturate((wear.r+.2*patina.b-.76)*2.5)*saturate(Finish.y*1.5);
float splinter=saturate((wood.r-.72)*2.8+.12*salt);
float3 faded=lerp(tint,tint.ggg*1.32+.045,splinter);
float3 base=lerp(tint*(.82+.36*patina.g),float3(.34,.31,.25),.28*salt);
Metal=saturate(Finish.x)*(1.-.33*salt);
Rough=clamp(Weave+.14*(patina.g-.5)+.14*salt,.19,.96);
Spec=lerp(.30,.5,Metal);
float2 scratched=lerp((patina.rg-.5)*.24,twill*.45,linen);
Nrm=normalize(float3(lerp(scratched,(wood.gb-.5)*1.65+(wear.rg-.5)*.13,isBoard),1.));
return lerp(base,faded*clamp(.035+1.81*wood.r+.32*(wear.g-.5),.09,2.),isBoard);
"""
    lib.material(TIMBER,block('Split hardwood, zinc and woven tape',shader,
                 'Albedo Nrm Rough Spec Metal',TUV='UV',Finish='UV1',Tone='Vertex',
                 Weave='Alpha',Sawn='T_TrailChecks',Grain='T_Patch',Cloth='T_StrideNormal'),instance=True)


def unit(v):return v/np.linalg.norm(v)


def sweep(k,p,col,uv=None,density=1.,caps=None):
    """Rows along the fibre, CCW section with repeated seam, split cap normals."""
    n,m=p.shape[:2]
    k.add(p,mesh.grid(n,m)[:,[0,2,1]],col,uv,density)
    if caps:
        for row,d in [(0,-1),(-1,1)]:
            end=p[row,:-1];o=end.mean(0);r=np.arange(m-1)
            b=basis(np.cross(end[0]-o,end[1]-o))
            points=np.vstack([end,o]);faces=np.array([r,(r+1)%(m-1),r*0+m-1]).T
            k.add(points,faces if d>0 else faces[:,[0,2,1]],caps,(points-o)@b[:2].T*3.1)


def plank(k,a,b,width,depth,across,shade,rng,bevel=.004,crown=0):
    a,b=np.array(a),np.array(b);axis=unit(b-a);length=np.linalg.norm(b-a)
    side=unit(np.cross(axis,across));along=np.cross(side,axis)
    h=np.array([width,depth])*.5;r=min(bevel,h.min()*.52)
    # Small bevel strips and a few samples through the crown of each broad face.
    ring=[];light=[]
    for i in range(4):
        mid=(i+.5)*pi/2;corner=np.sign([cos(mid),sin(mid)])*(h-r)
        v=np.array([cos((i+1)*pi/2),sin((i+1)*pi/2)])
        for t in (0.,.5,1.):
            angle=(i+t)*pi/2
            ring.append(corner+r*np.array([cos(angle),sin(angle)]));light.append([1.13,1.42,1.08][int(2*t)])
        for t in (.13,.36,.52,.78,.91):
            ring.append(corner+r*v+2*t*np.array([-v[1],v[0]])*(h-r));light.append(1.)
    xy=np.array(ring+[ring[0]]);u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
    s=np.r_[0,r,np.linspace(.02,length-.02,int(6+length*17)),length-r,length][:,None]
    t=s/length;noise=rng.uniform(-1,1,(len(t),len(ring)))
    noise=.25*noise+.375*(np.roll(noise,1,1)+np.roll(noise,-1,1))
    noise=np.c_[noise,noise[:,0]]
    chips=(.72+.28*np.abs(noise))*(np.minimum(t,1-t)<.0001)
    scale=(1-r*chips*.47/h.min()+.008*noise)
    x=scale*xy[:,0]+.0014*sin(t*4.3);y=scale*xy[:,1]+.0011*cos(t*5.)
    z=s+crown*(1-np.abs(xy[:,0]/h[0]))*t**14
    p=a+x[...,None]*along+y[...,None]*side+z[...,None]*axis
    density=(np.r_[light,light[0]]+.08*noise)*rng.uniform(.83,1.13)
    density*=.47+.53*np.clip((p[...,2]+.025)*4,0,1)
    uv=np.stack([u[None,:]+s*0,z],-1)/[.48,1.28]+rng.random(2)
    sweep(k,p,(shade,.84,0.,2.),uv,density,('a58d70',.87,0.,2.))


def fastener(k,at,n,r=.010,old=False):
    at=np.array(at);n=np.array(n)
    k.shaft(at-n*.002,at+n*.002,r*1.51,RUST if old else IRON,n=14)
    k.shaft(at+n*.001,at+n*r*.85,r,IRON if old else ZINC,n=6)


def badge(k,o,r=.056):
    # Enamel survey disc with a raised triangulation mark, no text or arrow.
    k.shaft(o+X*.003,o-X*.004,r,IRON,n=36)
    k.shaft(o-X*.004,o-X*.0055,r*.90,BONE,n=36)
    tri=np.array([[0,0,.60],[0,-.52,-.30],[0,.52,-.30]])*r+o-.006*X
    for a,b in zip(tri,np.roll(tri,1,axis=0)):k.shaft(a,b,.055*r,AMBER,n=7)
    k.shaft(o-.005*X,o-.009*X,r*.115,SLATE,n=12)
    for s in (-1,1):
        for axis in (Y,Z):
            k.shaft(o-.006*X+s*axis*r*.16,o-.006*X+s*axis*r*.45,r*.024,SLATE,n=5)
        a=o-.005*X+Y*s*r*.73
        k.shaft(a,a-.003*X,r*.062,IRON,n=8)


def gate(lib):
    k=Kit();rng=np.random.default_rng(9121)
    for side in (-1,1):
        y=1.085*side;end=side*(2.18 if side<0 else 2.40)
        plank(k,(0,y,-.235),(0,y,1.27+.03*side),.168,.168,Y,'695548',rng,.009,.025)
        plank(k,(0,end,-.245),(-.002,end+.023*side,1.061),.121,.147,Y,'73604f',rng,.007,.012)
        for z in (.37,.918):
            plank(k,(-.104,y,z),(-.097,end+.057*side,z-.049),.126,.049,Z,'746052',rng)
            for i,yy in enumerate([y,end]):fastener(k,(-.128+i*.007,yy,z-.048*i),-X,old=i==1)
    badge(k,np.array([-.084,1.085,1.132]),.069)
    # Catch loop and worn contact plate on the opposite jamb.
    k.box((0,.997,.86),(.10,.012,.16),.005,IRON,N=2)
    k.cord([(.036,.993,.856),(.036,.95,.856),(.036,.936,.884),(.036,.95,.909),(.036,.993,.909)],.006,ZINC)
    for z in (.808,.911):fastener(k,(0,.992,z),-Y,.008,True)
    pivot=np.array([.109,-1.049,0.])
    for z in (.31,.883):
        k.box((.088,-1.083,z),(.011,.142,.139),.005,IRON,N=2)
        k.shaft(pivot+Z*(z-.091),pivot+Z*(z+.091),.012,SLATE)
        for dz in (-.059,.059):
            k.shaft(pivot+Z*(z+dz-.027),pivot+Z*(z+dz+.027),.021,IRON)
            fastener(k,(.092,-1.128,z+dz*.67),X,.009,True)
    first=len(k.parts)
    # Open leaf local X along stile-to-stile span; positive Y faces path.
    for i,x in enumerate(np.linspace(.087,1.981,14)):
        top=1.036+.071*cos(i*pi/6.5)+rng.uniform(-.011,.011)
        plank(k,(x,-.029,.138+rng.uniform(-.012,.012)),(x,-.029,top),.118,.038,X,
              rng.choice(['604e43','695447','5a4b41','766050']),rng,.0035,.013)
        for z in (.31,.883):
            fastener(k,(x,-.047,z),-Y,.005,True)
            if i>=3:fastener(k,(x,.046,z),Y,.006,i%3==0)
    for z in (.31,.883):
        plank(k,(.026,.018,z),(2.041,.018,z),.126,.056,Z,'705847',rng)
        k.box((.216,.051,z),(.417,.011,.052),.005,IRON,N=2)
        k.shaft((0,0,z-.031),(0,0,z+.031),.022,ZINC)
        k.box((.009,.029,z),(.025,.056,.051),.006,IRON,N=2)
        for x in (.064,.22,.38):fastener(k,(x,.056,z),Y,.009,x<.1)
    plank(k,(.078,.017,.372),(1.953,.017,.822),.083,.047,Z,'806653',rng)
    for i in (2,7,11):
        x=.087+1.894*i/13;fastener(k,(x,.04,.372+.24*(x-.078)),Y,.006)
    k.box((1.918,.051,.886),(.240,.013,.081),.006,IRON,N=2)
    for x in (1.84,1.985):
        k.box((x,.069,.886),(.024,.031,.042),.005,RUST,N=2)
    k.shaft((1.789,.073,.885),(2.032,.073,.885),.010,ZINC)
    k.shaft((1.903,.073,.885),(1.903,.093,.818),.008,SLATE)
    k.cord([(1.789,.048,.883),(1.789,.093,.858),(1.782,.111,.754),(1.782,.095,.674),(1.782,-.013,.663)],.011,IRON)
    k.turn(np.zeros(3),(0,0,-23),first)
    for p,*_ in k.parts[first:]:p+=pivot
    k.write(lib,'SM_FieldGate',TIMBER)


def curve(points,n,closed=False):
    p=np.asarray(points,float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    spline=CubicSpline(s,p,bc_type='periodic' if closed else 'natural')
    return spline(np.linspace(0,s[-1],n))


def web(k,path,across,width,thick,col,twist=0,ripple=0,fray=False,trim=None):
    """Compressible rounded webbing; local width axis follows the fabric grain."""
    path=np.array(path);n=len(path);t=np.linspace(0,1,n);tangent=mesh.unit(np.gradient(path,axis=0))
    v=mesh.unit(np.cross(tangent,across));u=np.cross(v,tangent)
    a=np.broadcast_to(twist,(n,))[:,None];u,v=cos(a)*u+sin(a)*v,cos(a)*v-sin(a)*u
    w=.5*np.broadcast_to(width,(n,));h=.5*np.broadcast_to(thick,(n,))
    q=np.array([-.96,-.85,-.69,-.45,-.22,0,.22,.45,.69,.85,.96])
    s=np.r_[q,1.,-q,-1.,q[0]];z=np.r_[-np.ones(len(q)),0,np.ones(len(q)),0,-1.]
    b=sin(10.*s+6*t[:,None])*.39+sin(5*s-12*t[:,None])*.61
    r=w[:,None]*s
    p=(path[:,None,:]+u[:,None,:]*r[...,None]+v[:,None,:]*
       (h[:,None]*z*(1-.4*s**6)+w[:,None]*ripple*b)[...,None])
    if fray:
        tear=.005*s+.0014*cos(33*s)+.002*sin(4*s)
        p+=t[:,None,None]**8*tear[None,:,None]*tangent[-1]
        for i in [1,3,7,9]:
            end=p[-1,i];k.cord([end,end+(.012+.006*sin(i))*tangent[-1]+.002*v[-1]],.00039,col,n=5,s=1)
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    uv=np.stack([r,arc[:,None]+s*0],-1)*12
    light=(1.+.21*s**8+.054*b+.055*sin(44*t[:,None]+s*3))
    c=np.empty((n,len(s),4));c[...,:3]=srgb(col[0])*light[...,None];c[...,3]=col[1]
    if trim is not None:c[:,np.abs(s)>.92,:3]=srgb(trim)*light[:,np.abs(s)>.92,None]
    aux=np.tile(col[2:],(n*len(s),1))
    sweep(k,p,(c.reshape(-1,4),aux),uv)
    if np.linalg.norm(path[-1]-path[0])<1.e-6:return
    # Paired edges follow the torn hem. A fan would cross folded fabric.
    faces=[[10,11,12],[22,23,0]]
    for i in range(10):faces.extend([[i,i+1,22-i],[i+1,21-i,22-i]])
    faces=np.array(faces)
    for row in (0,-1):
        k.add(p[row,:24].copy(),faces if row else faces[:,[0,2,1]],col,np.stack([s[:24],z[:24]],1)*.07)


def tie(k,o,r,side,flat=False):
    # Two overlapping passes gather into a knot on the approach side.
    a=np.linspace(pi,5*pi+.2,112);t=np.linspace(0,1,len(a))
    rad=r+.0007+.0026*t
    if flat:rad=rad/np.maximum(np.abs(sin(a)),np.abs(cos(a)))
    path=o+np.stack([rad*cos(a),rad*sin(a),.007*sin(a+.7)+.018*(t-.5)],-1)
    web(k,path,Z,.061+.009*cos(a),.0021,TAPE,ripple=.032,trim='ec935e')
    knot=o-X*(r+.018)
    a=np.linspace(0,TAU,32)
    web(k,knot+np.stack([.016*cos(a),.009*sin(a),.021*sin(a)],1),Y,.037,.006,
        ('c64a21',.85,0.,.97),ripple=.062,twist=.14*cos(a))
    web(k,knot+np.stack([.019*cos(a),.032*sin(a),-.013*sin(a)],1),Z,.028,.005,TAPE,ripple=.1)
    tails=[[(-.012,0,-.005),(-.033,.056,-.009),(-.025,.106,-.061),(-.049,.148,-.131),
            (-.042,.154,-.207),(-.069,.196,-.274),(-.055,.198,-.352)],
           [(-.008,0,.003),(-.016,-.047,-.049),(-.014,-.051,-.13),(.006,-.084,-.196),(.02,-.080,-.249)]]
    for i,coords in enumerate(tails):
        path=curve(coords,46);path*=np.array([1.,side,.8 if side<0 else 1.])
        t=np.linspace(0,1,len(path));d=mesh.unit(np.gradient(path,axis=0))
        web(k,knot+path,np.cross(d,X),.058-.037*np.exp(-t*14),.0014,
            TAPE if not i else ('d75d2e',.81,0.,.96),.59*sin(8*t+i)-.19,.111,True,'ed9864')
        # Alternating sun bleach and grime on the selvage, strongest at the tear.
        p,_,uv,_,c=k.parts[-3]
        age=.21+.13*cos(uv[:,0]*14+uv[:,1]*3)+.07*sin(uv[:,1]*13)+.34*(uv[:,1]/uv[:,1].max())**3
        c[:,:3]*=1.-.26*age[:,None]
        c[:,1:3]+=age[:,None]*[.078,.047]


def branch(k,controls,seed):
    rng=np.random.default_rng(seed);a=np.linspace(0,TAU,25)[None,:]
    controls=np.array(controls);n=max(11,int(np.linalg.norm(controls[-1,:3]-controls[0,:3])*55))
    q=curve(controls,n);path=q[:,:3];r=q[:,3:];t=np.linspace(0,1,n)[:,None]
    tangent=mesh.unit(np.gradient(path,axis=0));v=mesh.unit(np.cross(tangent,X));u=np.cross(v,tangent)
    d=cos(7*a+.7*sin(12*t))*.042+sin(3*a+5*t)*.063+sin(11*a+t*7)*.03
    d+=.031*cos(6*a-19*t+seed)*sin(14*t)
    ring=r*(1+d-.15*t**41)
    p=path[:,None,:]+ring[...,None]*(cos(a)[...,None]*u[:,None,:]+sin(a)[...,None]*v[:,None,:])
    p[-1]+=(.34*r[-1]*sin(3*a+seed)).T*tangent[-1]
    light=(1.+d*3.1+.095*rng.standard_normal(d.shape))*(.54+.46*np.clip(p[...,2]*5,0,1))
    vdist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    uv=np.stack([a*r.mean()+t*0,vdist[:,None]+0*a],-1)/[.34,.72]+rng.random(2)
    sweep(k,p,('695b4e',.91,0.,2.),uv,light,('ae906e',.87,0.,2.))


def markers(lib):
    k=Kit();rng=np.random.default_rng(815)
    plank(k,(0,0,-.169),(0,0,.885),.074,.074,Y,'937156',rng,.004,.018)
    tie(k,np.array([0,0,.724]),.037,1,True)
    badge(k,np.array([-.037,0,.821]),.029)
    k.turn(np.zeros(3),(-4.,2.,-7.))
    k.write(lib,'SM_TrailTie',TIMBER)
    k=Kit()
    branch(k,[(0,0,-.19,.081),(.009,.015,.057,.068),(.039,-.049,.238,.052),
              (.021,-.077,.416,.047),(.028,-.033,.56,.052),(.005,.062,.703,.039),
              (-.015,.096,.838,.033),(-.015,.10,.979,.030),(.017,.13,1.119,.024),(.04,.11,1.223,.016)],9)
    branch(k,[(.028,-.04,.506,.041),(.031,-.102,.633,.032),(.085,-.202,.759,.022),
              (.078,-.237,.891,.018),(.041,-.329,1.041,.010),(.065,-.351,1.097,.007)],14)
    branch(k,[(.078,-.225,.836,.017),(.105,-.188,.952,.009),(.079,-.18,1.024,.005)],7)
    branch(k,[(.011,.126,1.102,.016),(-.03,.185,1.185,.012),(-.019,.282,1.24,.006)],31)
    branch(k,[(.028,-.042,.242,.029),(-.016,.005,.326,.022),(-.065,.024,.366,.019)],33)
    for i in range(4):
        a=i*1.61
        branch(k,[(.01,.016,.155,.037),(.091*cos(a),.084*sin(a),.034,.032),
                  (.18*cos(a+.19),.16*sin(a+.19),-.038,.013)],51+i)
    tie(k,np.array([-.020,.097,.928]),.031,-1)
    k.write(lib,'SM_TrailFork',TIMBER)


ALLOY=('b4b8b2',.32,.81,.45)
BLUED=('667776',.39,.72,.54)
ORANGE=('d96731',.42,.64,.48)


def clip(k,center,angles=(0,0,0),body=BLUED,sleeve=ORANGE):
    """Cold-formed offset pear, milled spine and knurled screw-lock barrel."""
    first=len(k.parts)
    form=[(-.032,.024),(-.044,.022),(-.049,.012),(-.048,-.010),(-.041,-.024),
          (-.029,-.028),(.024,-.023),(.039,-.019),(.045,-.012),(.046,-.002),
          (.041,.009),(.029,.013),(.018,.014)]
    path=curve([(x,y,0) for x,y in form],68);t=np.linspace(0,1,len(path))[:,None]
    tangent=mesh.unit(np.gradient(path,axis=0));side=np.cross(Z,tangent)
    a=np.linspace(0,TAU,21)[None,:];groove=np.exp(-((t-.55)/.17)**6)
    r=.0059+.0008*cos(4*pi*t)**2+.0011*groove
    offset=r*cos(a)*(1+.12*groove);depth=r*sin(a)*(1-groove*(.19+.44*sin(a)**12))
    p=path[:,None,:]+offset[...,None]*side[:,None,:]+depth[...,None]*Z
    uv=np.stack([a*.23+0*t,3*t+0*a],-1)
    sweep(k,p,body,uv,1.-.56*groove*sin(a)**14+.14*sin(2*a)**4,body)
    start,end=path[-1],path[0];axis=unit(end-start)
    def along(x):return start+axis*x
    k.shaft(start,end,.0047,ALLOY,n=16)
    k.shaft(start-Z*.0071,start+Z*.0071,.00235,ZINC,n=14)
    k.shaft(start-Z*.0073,start+Z*.0073,.0011,SLATE,n=10)
    k.shaft(along(.008),along(.012),.0053,AMBER,n=16)
    k.shaft(along(.014),along(.042),.0068,SLATE,n=20)
    k.shaft(along(.015),along(.041),.0076,sleeve,n=24)
    k.lathe(start,axis,[(.017,.0074),(.018,.008),(.037,.008),(.038,.0074)],sleeve,seg=72,grip=.049)
    for i in (.0155,.027,.0395):k.shaft(along(i),along(i+.001),.00796,ALLOY,n=22)
    k.shaft(along(.045),end,.00525,SLATE,n=16)
    k.turn(np.zeros(3),angles,first)
    for p,*_ in k.parts[first:]:p+=center


def anchor(lib):
    k=Kit();a=np.linspace(0,TAU,49)
    # Forged foot, turned washer, bolt and exposed thread.
    radii=np.array([.93,1,1,.95])[:,None];z=np.array([0,.001,.005,.006])[:,None]
    p=np.stack([radii*(.033*cos(a)-.011),radii*.022*sin(a)*(1+.16*cos(a)),z+0*a],-1)
    sweep(k,p,BLUED,p[...,:2]*12,caps=BLUED)
    k.shaft((0,0,.0056),(0,0,.0087),.0154,SLATE,n=32)
    k.shaft((0,0,.0060),(0,0,.0090),.0145,ZINC,n=32)
    k.shaft((0,0,.0089),(0,0,.020),.0118,ALLOY,n=6)
    k.shaft((0,0,.019),(0,0,.0254),.0059,IRON,n=24)
    for h in (.0203,.0218,.0233):k.shaft((0,0,h),(0,0,h+.00083),.0065,ZINC,n=24)
    # Rolled edges around a punched attachment eye in the XZ plane.
    a=np.linspace(0,TAU,53)[:,None]
    q=np.array([0.,.04,.13,.84,.96,1.,1.,.96,.84,.13,.04,0.,0.])
    y=np.array([-.62,-.91,-1.,-1.,-.91,-.62,.62,.91,1.,1.,.91,.62,-.62])
    x=-.044+.016*cos(a)+q*(.011*cos(a)+.002)
    z=.029+.014*sin(a)+q*(.010*sin(a)-.002)
    p=np.stack([x,y*(.0038+.001*cos(a)),z],-1)
    # Parameterisation in the direction of the hole has inward normal at q=0.
    light=.76+.20*q+.26*(np.abs(y)<.7)
    sweep(k,p,BLUED,np.stack([a*.3+0*q,q*.32+y*.11+0*a],-1),np.broadcast_to(light,x.shape))
    web(k,[(-.021,0,.005),(-.026,0,.009),(-.029,0,.014),(-.031,0,.017)],Y,
        [.026,.019,.011,.007],.009,BLUED)
    web(k,[(-.034,0,.005),(-.039,0,.007),(-.046,0,.009)],Y,[.025,.015,.007],.008,BLUED)
    clip(k,(-.0994,.002,.029),body=ALLOY,sleeve=AMBER)
    k.write(lib,'SM_RockEye')


PAD=('405057',.87,0.,.99)
WEB=('262a2b',.78,0.,.98)
BOUND=('af512e',.82,0.,.98)
LOOP=('de6637',.81,0.,.99)
SEAM=('998e76',.8,0.,.97)


def line(k,path,diameter=.0106,up_axis=Z):
    # Braided kernmantle: two intermittent contrasting tracer yarns cross the
    # blue-green sheath. Use vertex pigment so the coil shares the kit shader.
    t=mesh.unit(np.gradient(path,axis=0));side=mesh.unit(np.cross(t,up_axis));up=np.cross(t,side)
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))][:,None]
    a=np.linspace(0,TAU,13)[None,:];phase=a*3+arc*193
    radial=side[:,None,:]*cos(a)[...,None]+up[:,None,:]*sin(a)[...,None]
    p=path[:,None,:]+radial*(diameter*.5*(1.+.021*sin(phase)))[...,None]
    light=.93+.085*cos(a*4-arc*297)+.09*sin(phase)+.055*cos(arc*10)
    main=srgb('337f84')*light[...,None]
    fleck=np.clip((sin(phase)+.69*cos(arc*168-2*a)-.84)*2.1,0,1)
    pigment=main+(srgb('c6c2a8')-main)*fleck[...,None]
    pigment*=1.-.77*np.clip((cos(phase)+.5*sin(arc*186)-.88)*2.6,0,1)[...,None]
    c=np.empty((*p.shape[:2],4));c[...,:3]=pigment;c[...,3]=.81
    uv=np.stack([a*.115+0*arc,arc*15+0*a],-1)
    sweep(k,p,(c.reshape(-1,4),np.tile([0.,.99],(c.size//4,1))),uv,caps=WEB)


def coil(k):
    # Five nested turns per lift, reversing the radial traverse each lift.
    # The hidden transitions are bunched below the tie-off on the uphill end.
    o=np.array([.008,-.199,0.]);row=np.arange(25);h=.01065
    radii=np.where(row//5%2==0,row%5,4-row%5)*h
    heights=.0065+row//5*.01025
    s=np.linspace(0,25,25*251+1);a=s*TAU
    j=np.minimum(s.astype(int),24);blend=np.clip((s-j-.91)/.09,0,1)
    r=np.interp(j+blend,row,radii);z=np.interp(j+blend,row,heights)
    r+=.0023*sin(2*a+.13*s)+.0027*cos(3*a-.16*s)+.0015*sin(.98*a)
    x=(.218+r)*cos(a);y=(.097+r)*sin(a)*(1.+.09*sin(a+.84))-.016*cos(a)
    z+=.0013*sin(4*a+.24*s)+.0027*(1-cos(a))*(s/25)
    z+=.0105*np.exp(-((x-.231)/.086)**6-((y+.016)/.051)**6)
    path=o+np.stack([x,y,z],-1)[:-24]
    line(k,path)
    # Five snug turns around the bundle and a tucked bight, two exposed ends.
    a=np.linspace(0,5*TAU,421);s=a/(5*TAU)
    # Flatten the turns across the crown and curl around the shoulders of the hank.
    power=(cos(a)**4+sin(a)**4)**(-.25);dy=s-.5
    wrap=o+np.stack([.239+.004*dy-.033*dy**2+(.0355+.021*dy**2)*power*cos(a),
                     -.044+.058*s,.0375+.032*power*sin(a)],1)
    line(k,wrap,up_axis=Y)
    loose=curve([path[-1],(.249,-.273,.064),(.254,-.239,.082),(.242,-.196,.081),
                 (.209,-.150,.073),(.158,-.143,.065),
                 (.112,-.163,.044),(.07,-.182,.013),(-.012,-.184,.006),(-.09,-.218,.006)],144)
    line(k,loose)
    for p,q in [(loose[-1],loose[-8]),(path[0],path[5])]:
        d=unit(q-p);k.shaft(p-.001*d,p+.026*d,.00565,WEB,n=14)
        k.shaft(p+.007*d,p+.017*d,.0059,AMBER,n=12)
    bight=curve([wrap[-1],(.283,-.178,.054),(.280,-.147,.052),(.294,-.113,.019),
                 (.328,-.130,.006),(.322,-.178,.006),(.302,-.212,.006),
                 (.282,-.240,.013),wrap[0]],104)
    line(k,bight,up_axis=Y)


def buckle(k,center,forward,across,scale=1.):
    # Double-back buckle with an inset crossbar. Forward follows the webbing.
    f=unit(forward)*scale;w=unit(across)*scale
    ring=[]
    for j in range(4):
        a=(j+.5)*pi/2
        for q in np.linspace(j*pi/2,(j+1)*pi/2,6):
            x=.007*np.sign(cos(a))+.006*cos(q)
            y=.013*np.sign(sin(a))+.006*sin(q)
            ring.append(center+x*f+y*w)
    k.cord(curve(ring+ring[:1],41,True),.0035*scale,ZINC,n=10,s=1)
    k.shaft(center-.019*w,center+.019*w,.0037*scale,IRON,n=9)


def harness(k):
    # Slumped waist and two splayed, empty thigh cups. The upper padded back
    # remains upright while the narrow ends fold towards the orange bridge.
    a=np.linspace(0,TAU,113);ca,sa=cos(a),sin(a)
    width=.076+.026*ca+.011*cos(2*a)
    waist=np.stack([.078+.113*ca+.016*sin(2*a+.67),.155+.167*sa+.009*cos(3*a),
                    width*.5+.011+.006*cos(4*a+.4)],1)
    bend=.11+.26*sin(2*a+.23)-.34*ca
    web(k,waist,Z,width,.015,PAD,bend,.027,trim='1e2324')
    normal=mesh.unit(np.cross(mesh.unit(np.gradient(waist,axis=0)),Z))
    web(k,waist+.0087*normal,Z,.032,.004,WEB,bend,.029,trim='ad5636')
    for side in (-1,1):
        # Contrast welt and stitched top edge; omit the hidden back surfaces.
        edge=waist+(Z*cos(bend)[:,None]+normal*sin(bend)[:,None])*(side*.46*width[:,None])
        k.cord(edge,.0022,BOUND,n=6,s=1)
        i=45 if side>0 else 68
        buckle(k,waist[i]+.014*normal[i],waist[i+1]-waist[i],Z)
        start=waist[i]+.016*normal[i]
        # One loose end folds down to the ledge; the other lies across the rope.
        if side>0:
            tail=curve([start,(-.056,.304,.032),(-.052,.358,.014),(-.025,.395,.003)],25)
        else:
            tail=curve([start,(-.024,.016,.051),(-.031,-.032,.074),
                        (-.02,-.082,.065),(.021,-.11,.064)],25)
        twist=side*np.minimum(1.,np.linspace(0,1.48,len(tail)))*1.46
        web(k,tail,Z,.027,.003,WEB,twist,trim='766454')
        web(k,tail[-3:],Z,.028,.0046,BOUND,twist[-3:])
        i,j=(13,34) if side>0 else (99,78)
        keeper=[waist[i],waist[i]+normal[i]*.031-Z*.017,
                waist[j]+normal[j]*.036-Z*.006,waist[j]]
        k.cord(curve(keeper,36),.00545,BOUND,n=9,s=1)
        # The outer sheath follows the full curve; expose the end sections.
        p,t,uv,aux,c=k.parts[-1];c[(uv[:,1]<4)|(uv[:,1]>31),:3]=srgb(WEB[0])
    for s in (-1,1):
        dy=.155+s*.089
        leg=np.stack([-.166+.097*ca+.013*sin(2*a+.44*s),dy+.072*sa+.009*cos(3*a),
                      .035+.006*cos(3*a+s)+.009*ca],1)
        twist=.23*cos(a+.71*s)-.24*sin(2*a)
        web(k,leg,Z,.044-.012*ca,.012,('818680',.87,0.,.99),twist,.038,trim='363b3e')
        n=mesh.unit(np.cross(mesh.unit(np.gradient(leg,axis=0)),Z))
        web(k,leg+.007*n,Z,.019,.003,WEB,twist,trim='8b6b56')
        i=31 if s>0 else 81
        buckle(k,leg[i]+.011*n[i],leg[i+1]-leg[i],Z,.76)
        # Reinforcement gusset and bridge to the central tie-in.
        path=curve([(-.063,.155,.069),(-.079,.155+s*.029,.065),
                    (-.066,dy,.070),(-.084,dy+s*.047,.064),(-.145,dy+s*.077,.046)],32)
        web(k,path,Z,.027,.006,BOUND,np.linspace(-.97*s,0,32),trim='e09561')
        elastic=curve([(.174,.155+s*.093,.027),(.072,.155+s*.142,.011),
                       (-.013,dy+s*.044,.006),(-.079,dy+s*.026,.024)],28)
        web(k,elastic,Y,.014,.002,WEB,np.linspace(.3,.75,28))
    for height in (.042,.089):
        # Folded reinforcement sleeves at both ends of the vertical tie-in.
        path=curve([(-.036,.123,.048),(-.046,.139,height),(-.055,.155,height),
                    (-.045,.173,height),(-.038,.184,.049)],18)
        web(k,path,Z,.017,.007,WEB,trim='795143')
    loop=np.stack([-.064+.024*cos(a),.155+.006*sin(2*a),.066+.046*sin(a)],1)
    web(k,loop,Y,.021,.0065,LOOP,trim='f3a277')
    # Fold-over tag with bar tacks at the spine of the pad.
    at=waist[0]
    web(k,curve([at+.010*X,at+.013*X+.048*Z,at+.055*Z,at-.012*X+.031*Z],20),Y,.037,.003,WEB)
    for z in (.016,.021,.026):
        a=at+.015*X+Z*z;k.shaft(a-.014*Y,a+.014*Y,.00088,SEAM,n=5)


def staging(lib):
    k=Kit();coil(k);harness(k)
    clip(k,(-.333,.027,.0079),(0,0,111),ALLOY,ORANGE)
    clip(k,(-.354,.147,.0083),(0,0,37),BLUED,ALLOY)
    clip(k,(-.323,.248,.0079),(0,0,276),ORANGE,ALLOY)
    # Soft rests where nylon collapses against the ledge.
    for p,*_ in k.parts:
        p[:,2]=np.logaddexp(p[:,2]*370,0.)/370
    k.write(lib,'SM_RopeBag')


def wearable(lib):
    """Rigid waist-only accessory. Shares the local origin and axes of SM_Shirt."""
    k=Kit();a=np.linspace(0,TAU,145)
    # Measured outer fold envelope around the hip joint, 15-degree intervals.
    radii=[157,159,168,175,182,196,196,194,184,167,161,156,
           160,160,159,174,187,193,192,190,191,180,168,155,157]
    r=.004+.001*CubicSpline(np.linspace(0,TAU,25),radii,bc_type='periodic')(a)
    band=np.stack([r*cos(a),r*sin(a),.055-.009*cos(a)+.002*sin(3*a)],1)
    w=.083-.021*cos(a)-.011*cos(2*a)
    outward=mesh.unit(np.cross(np.gradient(band,axis=0),Z))
    web(k,band,Z,w,.014,PAD,ripple=.014,trim='1f2629')
    # Soft lining thickens inside the rolled edges to fill the shirt folds.
    inner=k.parts[0][0].reshape(len(a),25,3)
    edge=(inner[...,2]-band[:,None,2])/w[:,None]
    allowance=.003+.025*edge**2+.002*edge
    radial=np.linalg.norm(inner[...,:2],axis=2)
    pressure=np.clip((r[:,None]+.003-radial)/.006,0.,1.)
    inner-=outward[:,None,:]*np.minimum(pressure*allowance,np.maximum(0.,radial-.1436))[...,None]
    web(k,band+outward*.0095,Z,.031,.005,WEB,trim='b16043')
    for side in (-1,1):
        edge=band+Z*(.46*side*w[:,None])
        k.cord(edge,.0023,BOUND,n=7,s=1)
        idx=12*side
        buckle(k,band[idx]+outward[idx]*.015,band[idx+1]-band[idx],Z,1.05)
        ix=np.arange(12,28)*side
        tab=band[ix]+outward[ix]*.015
        web(k,tab,Z,.026,.003,PAD,trim='242e33')
        web(k,tab[-3:],Z,.028,.005,BOUND)
        for j in (20,31,46,57):
            at=band[side*j];n=outward[side*j];f=unit(np.cross(Z,n))
            q=np.linspace(0,TAU,25)[:,None]
            web(k,at+(.01+.011*cos(q))*n+.023*sin(q)*Z,f,.014,.0025,WEB)
            for dz in (.008,.012):
                c=at+.022*n+dz*Z;k.shaft(c-.005*f,c+.005*f,.00078,SEAM,n=5)
        points=[band[side*31],band[side*31]+Y*side*.03-Z*.03,
                band[side*38]+Y*side*.028-Z*.047,
                band[side*46]+Y*side*.023-Z*.035,band[side*46]]
        k.cord(points,.0053,WEB,n=12,s=10)
        for height in (.034,.063):
            path=curve([(.159,.044*side,.046),(.174,.031*side,height),(.184,0,height)],12)
            web(k,path,Z,.017,.007,WEB,trim='aa6e4a')
    ring=np.stack([.194+.018*cos(a),.005*sin(2*a),.046+.047*sin(a)],1)
    web(k,ring,Y,.023,.006,LOOP,trim='df9a6d')
    # Narrow end through the bright tie-in. Tilt away from the thigh.
    clip(k,(.206,.002,-.033),(0,-104,0),ALLOY,ORANGE)
    k.write(lib,'SM_WaistLoop')


def build(lib):
    grain(lib)
    gate(lib)
    markers(lib)
    anchor(lib)
    staging(lib)
    wearable(lib)


if __name__=='__main__':
    import sys
    lib=Assets(sys.argv[1])
    build(lib)
    lib.commit()
