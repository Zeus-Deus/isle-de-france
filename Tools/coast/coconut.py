"""Hand-built Cocos nucifera accents for the inland canopy, with articulated pinnae."""
from pathlib import Path
import sys
import numpy as np
import mesh,acquire
from library import block,shader
from PIL import Image

Z=np.array([0.,0.,1.])

def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-10)


class Batch:
    def __init__(self):self.parts=[];self.n=0
    def add(self,p,t,uv,c):
        n=len(p);self.parts.append((p,t+self.n,uv,np.broadcast_to(c,(n,4))));self.n+=n
    def tube(self,curve,r,segments,tint,repeat):
        dirs=unit(np.gradient(curve,axis=0))
        v0=unit(np.cross(dirs,np.array([1.,0.,.04])))
        v1=np.cross(dirs,v0)
        q=np.linspace(0,1,segments+1);theta=2*np.pi*q
        w=1.+.037*np.cos(5*theta)+.024*np.sin(7*theta)+.015*np.cos(11*theta)
        ring=(v0[:,None,:]*np.cos(theta)[None,:,None]+v1[:,None,:]*np.sin(theta)[None,:,None])*w[None,:,None]*np.asarray(r)[:,None,None]
        cloud=(curve[:,None,:]+ring).reshape(-1,3)
        v=np.cumsum(np.linalg.norm(np.diff(curve,axis=0,prepend=curve[:1]),axis=1))/repeat
        uv=np.array(np.meshgrid(q,-v)).reshape(2,-1).T
        self.add(cloud,mesh.grid(len(curve),len(q))[:,[0,2,1]],uv,tint)
    def export(self,f):
        p,t,uv,c=[np.vstack(x) for x in zip(*self.parts)];print(f.name,mesh.encode(f,p,t,uv=uv,c=c),flush=True)


def palm(d,i,height,lean,width,nfronds):
    rng=np.random.default_rng(591+130*i)
    # Keep the trunk, rachis and attachment pattern stable as the ends fray.
    edge=np.random.default_rng(30337+47*i)
    t=np.linspace(-.04,1,151);trunk=Batch();leaves=Batch()
    trail=np.stack([.21*np.sin(t*5)+.73*t,-lean*(t+.14*np.sin(3.2*t)+.07*np.sin(4.6*t)),height*t],axis=1)
    r=width*(1.-.35*t+.74*np.exp(-t*18)+.21*np.exp(-((t-.976)/.045)**2)+.048*np.cos(t*121.)+.032*rng.normal(size=len(t)))
    trunk.tube(trail,r,15,[.83,.81,.76,.98],1.22)
    base=trail[-1]
    for j in range(nfronds):
        k=j/(nfronds-1)
        az=j*2.399963+rng.normal(0,.19);
        rad=np.array([np.cos(az),np.sin(az),0]);side=np.cross(Z,rad)
        a0=1.42-.97*k+rng.normal(0,.09);curl=.5+1.93*k+rng.normal(0,.18)
        extent=(2.84+2.25*np.sin(np.pi*k))*(1+rng.normal(0,.118))
        lateral=rng.normal(.22,.15)*np.sign(np.sin(az))
        def axis(f):
            a=a0-curl*f
            return (base+rad*.095+Z*(.27-.62*k)+(rad*(np.sin(a0)-np.sin(a))+Z*(np.cos(a)-np.cos(a0)))*extent/curl+side*f**2*lateral)
        pf=np.linspace(0.,1.,18);rachis=np.array([axis(v) for v in pf]);tip=np.maximum(.003,(.054-.051*pf)**1.1)
        tint=np.array([.245,.315,.054,1.])*(.55+.45*rng.random())
        if k>.82 and rng.random()<.66:tint=np.array([.313,.171,.055,1.])
        tint[3]=.81
        spine=np.tile(tint,(len(pf),6,1));spine[:,:,3]=.08+.57*pf[:,None]
        leaves.tube(rachis,tip,5,spine.reshape(-1,4),1.)
        # Each pinna is a bent, slightly folded strip. Vary paired attachment, inclinations,
        # breaks, width, colour and wind load so no two feather edges coincide.
        color=np.array([.095,.148,.026])*(1.22-k*.48)*rng.uniform(.77,1.21)
        if k>.78 and rng.random()<.78:color=np.array([.19,.113,.038])*rng.uniform(.5,1.08)
        for sign in (-1,1):
            num=int(np.clip(extent*16.8,48,92))
            # Keep the final petiole attachment inside the tip envelope, even
            # when the spacing jitter pushes its neighbour beyond the rachis.
            v=np.clip(np.linspace(.142,.991,num)+rng.normal(0,.0028,num),.12,.997)
            # A damaged stretch of rachis, not independent speckling of holes.
            gap=rng.uniform(.31,.91);lost=(np.abs(v-gap)<.031)&(k>.68)
            v=v[(rng.random(num)>.022+.065*k)&~lost]
            count=len(v); aa=a0-curl*v; L=np.cos(aa)[:,None]*rad+np.sin(aa)[:,None]*Z; up=np.cos(aa)[:,None]*Z-np.sin(aa)[:,None]*rad
            core=np.array([axis(f) for f in v]);length=np.clip(.99*np.sin((v+.012)*3.11)**.54,.07,1.06)*rng.uniform(.74,1.13,count)
            if k>.69:length*=np.where(rng.uniform(size=count)<.08,rng.uniform(.24,.69,count),1.)
            slope=sign*side[None,:]+L*(.33+.65*v[:,None])+up*rng.normal(.21,.17,(count,1))
            bend=rng.uniform(.36,1.14,(count,1))*(.55+.7*k)
            width0=rng.uniform(.0124,.0214,count)
            spiral=rng.normal(.0,.32,(count,1))+.26*np.sin(9.*v[:,None]+az)
            torn=rng.uniform(.021,.083,(count,1))*np.where(k>.73,1.3,1.)
            exposure=np.sin(5.3*az+12.4*v[:,None])*.045+k*.062
            width5=np.clip(edge.normal(.514,.107,(count,1))-exposure,.28,.84)
            width4=.696+.38*(width5-.49)+edge.normal(0.,.022,(count,1))
            # A narrow split continues either side of the midrib. Leave
            # younger blades more intact; only one vane at a time loses length.
            notch=edge.uniform(.002,.016,(count,1))**1.14*np.where(k>.63,1.91,.96)
            notch*=edge.random((count,1))>.32
            # Use millimetres, not a percent of blade length, for torn ends.
            # In particular, the most bent leading edges travel farther per
            # parametric step. Limit the advancing vane by its own final width.
            velocity=length[:,None]*np.linalg.norm(unit(slope)-Z*bend*1.4+L*.26,axis=1)[:,None]
            notch=np.minimum(notch,.54*width0[:,None]*width5/np.maximum(velocity,.01))
            sideLost=edge.choice([-1,1],(count,1))
            torn*=edge.uniform(.46,.93,(count,1))
            fold=rng.uniform(.149,.362,(count,1))
            coords=[];uv=[];vc=[]
            var=rng.uniform(.76,1.24,(count,1));varcol=color[None,:]*var
            for u in (0.,.131,.332,.569,.755,.884,1.):
                # Angular tip notches and a centre fold catch thin rim light.
                for r in (-1,0,1):
                    tipU=u-torn if u==1 and r==0 else np.full((count,1),u)
                    if u==1 and r:tipU-=notch*(r==sideLost)
                    point=core+length[:,None]*(unit(slope)*tipU-Z*bend*tipU**2*.70+L*.13*tipU**2)
                    taper=.132 if u>.95 else width5 if u>.86 else width4 if u>.74 else .93 if u>.55 else 1.
                    w=width0[:,None]*(.86+.27*np.sin(u*3.65))*taper
                    turn=spiral*(u+.22)+.27*np.sin(v*41.+u*2.)[:,None]
                    sideAxis=L*np.cos(turn)+up*np.sin(turn)
                    ridge=up*np.cos(turn)-L*np.sin(turn)
                    coords.append(point+w*(r*sideAxis+ridge*(1.-abs(r))*fold))
                    uv.append(np.column_stack((u*np.ones(count),.5+.5*r*np.ones(count))))
                    vc.append(np.column_stack((varcol*(1.+.17*u+.135*(1.-abs(r))),.08+v*.57+u*.34)))
            tris=mesh.grid(7,3)[:,::-1]
            if sign<0:tris=tris[:,::-1]
            idx=(tris[None,:,:]+np.arange(count)[:,None,None]*21).reshape(-1,3)
            leaves.add(np.stack(coords,axis=1).reshape(-1,3),idx,np.stack(uv,axis=1).reshape(-1,2),np.stack(vc,axis=1).reshape(-1,4))
        # Fibrous flared stubs from broken old leaf bases clustered under the crown.
        p0=base-Z*rng.uniform(.28,1.2)
        trunk.tube(np.vstack((p0,p0+rad*.2+Z*.16,p0+rad*rng.uniform(.2,.48)+Z*rng.uniform(.15,.55))),[.119,.09,.04],7,[.55,.47,.29,1.],.8)
    trunk.export(d/f'SM_Palmwood{i}.bin');leaves.export(d/f'SM_Fronds{i}.bin')


def build(d,source):
    src=source/'palm_tree_bark'
    acquire.poly(source,'palm_tree_bark','2k','Diffuse nor_dx arm')
    Image.open(src/'Diffuse.jpg').save(d/'T_Palm.png',compress_level=2)
    Image.open(src/'nor_dx.jpg').save(d/'T_PalmN.png',compress_level=2)
    for i,params in enumerate([(10.4,4.7,.19,27),(14.6,2.4,.225,32),(8.,1.3,.16,23)]): palm(d,i,*params)


def materials(lib):
    lib.texture('T_Palm');lib.texture('T_PalmN','normal')
    lib.material('M_Palmwood',block('Salt bleached nodes','''float2 n=Texture2DSample(WoodN,WoodNSampler,TUV).xy*2.-1.;
Nrm=normalize(float3(n*.83,1));Rough=.78;Spec=.235;
return Texture2DSample(Wood,WoodSampler,TUV).rgb*Tint;''','Albedo Nrm Rough Spec',TUV='UV',Tint='Vertex',Wood='T_Palm',WoodN='T_PalmN'),instance=True)
    lib.material('M_Pinnae',block('Pinnae / fibre and transmission','''float rib=1.-smoothstep(.0,.058,abs(TUV.y-.5));
float freckle=sin(TUV.x*23.+6.*Tint.r)+.25*sin(37.*TUV.y);
float chlorosis=smoothstep(.87,1.18,TUV.x+.116*freckle);
float var=.847+.168*rib+.034*freckle;
float3 mixed=Tint*var*lerp(float3(.79,.901,.91),float3(1.34,.73,.53),chlorosis);
LightThrough=mixed*float3(.68,.81,.39)*(1.-.49*rib);Spec=.234;Rough=.56+.17*chlorosis;
return mixed;''','Albedo LightThrough Spec Rough',TUV='UV',Tint='Vertex'),block('Wind load',shader('gust'),'Bend',P='Original',Windage='Alpha',TimeSec='Time',Flex='S:5.1'),kind='leaves',mask=False,double=True,instance=True)
    for i in range(3):
        lib.mesh(f'SM_Palmwood{i}','M_Palmwood',False,True);lib.mesh(f'SM_Fronds{i}','M_Pinnae')

if __name__=='__main__':
    d=Path(sys.argv[1]);build(d/'compiled',d/'source')
