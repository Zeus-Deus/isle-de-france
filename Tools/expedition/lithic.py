"""Weathered, jointed outcrops and actual loose material for the spur.
Use a closed radial surface clipped against changing sets of fracture planes.
Microfacet response comes from the same oxidised material as the tread.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import ConvexHull
from scipy.ndimage import map_coordinates
from assets import Assets,block,mesh
from hardware import Kit,srgb
from library import shader

ROOT=Path(__file__).parent

def shell(k):
    g=(np.sqrt(5)+1.)*.5
    vertices=mesh.unit(np.vstack([np.roll(np.array([[0.,i,j*g] for i in (-1,1)for j in (-1,1)]),d,axis=1) for d in range(3)]))
    t=ConvexHull(vertices).simplices.copy()
    v=vertices[t];rev=np.linalg.det(v)<0;t[rev]=t[rev,::-1]
    for _ in range(k):
        edges=np.stack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],1).reshape(-1,2)
        edges,index=np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True);x,y,z=(len(vertices)+index).reshape(-1,3).T
        vertices=np.vstack([vertices,mesh.unit(vertices[edges].sum(1))]);i,j,k=t.T
        t=np.vstack([np.c_[i,x,z],np.c_[x,j,y],np.c_[z,y,k],np.c_[x,y,z]])
    return vertices,t

def ridged(r,axis,point):
    grid=r.standard_normal((67,67,67)).astype('f')
    def band(s):return map_coordinates(grid,(point*s).T+r.uniform(0,66,(3,1)),order=3,prefilter=False,mode='grid-wrap')
    n=band(1.62);n1=band(6.7);n2=band(17.3);n3=band(43.1)
    q=point@axis+.052*n+.013*n1
    joint=np.zeros(len(q));mineral=np.zeros(len(q));spall=np.zeros(len(q))
    for _ in range(6):
        bound=r.uniform(-.88,.97);d=q-bound
        gate=np.clip((n*.77+n1*.61+.47),.034,1.18)
        joint+=np.exp(-(d/r.uniform(.018,.049))**2)*gate
        mineral+=r.uniform(-.11,.16)*np.tanh(d/.033)
    for _ in range(12):
        target=r.normal(size=3);target/=np.linalg.norm(target)
        d=(point-target)*r.uniform(.61,1.32,3);q2=np.sum(d*d,1)*r.uniform(20.,88.)
        spall+=np.exp(-q2)*np.minimum(.1,.074+.028*n)
    return np.clip(.109*n+.049*n1+.018*n2+.0068*n3-.035*joint-spall,-.19,.166),joint,np.clip(.42+.343*n+.167*n1+mineral,.03,1.),n2

def joints(lib):
    v,t=shell(5)
    axes=[(.79,.76,.44),(.42,.63,.684),(.71,.55,.72),(.91,.42,.562),(.85,.518,.44),(.512,.49,.963),(.63,.51,.788)]
    for i,base in enumerate(axes):
        r=np.random.default_rng(5500+i)
        a=np.vstack([np.eye(3),-np.eye(3)])+r.normal(0,.153,(6,3));planes=mesh.unit(np.vstack([a,r.normal(0,1,(14,3))]))
        weight=np.r_[r.uniform(.72,.975,6),r.uniform(.79,1.14,14)]
        ratios=v@planes.T/weight[None,:]
        # A soft maximum only on the last centimetre: retain edges and break
        # a few faces back past the primary joint.
        tight=np.max(ratios,axis=1);radius=1./(tight+.032*np.log(np.exp((ratios-tight[:,None])*31.25).sum(1)))
        unit=v*radius[:,None];axis=mesh.unit(np.array([[r.uniform(-.25,.25),r.uniform(-.13,.19),1.]]))[0]
        relief,crack,value,flake=ridged(r,axis,unit);p=unit*(1.+relief[:,None])*base
        a,b,c=np.moveaxis(p[t],1,0);face=mesh.unit(np.cross(b-a,c-a));nor=mesh.unit(mesh.accum(len(p),t,face));weather=np.clip(.39+.28*nor[:,2]+.39*value-.12*crack,0.,1.)
        c=np.stack([np.clip(.319+.47*value+.22*flake-.14*crack,.08,.936),weather,np.clip(.88-.46*crack-.61*abs(relief)+.052*flake,.12,.98),.5+.25*weather],1)
        uv=np.stack([unit[:,0]+.59*unit[:,1],unit[:,2]-.22*unit[:,0]+.39*unit[:,1]],1)
        lib.add('SM_Skarn%d'%i,'M_Rindstone',p,t,uv,np.c_[weather,value],c,nanite=True)

def chips(lib):
    v,t=shell(1)
    for k in range(3):
        r=np.random.default_rng(5052+k);parts=Kit()
        for _ in range([9,14,7][k]):
            uv=v*r.uniform(.713,1.17,(len(v),1));size=r.uniform(.006,.026)
            if k==2:size*=1.24
            p=uv*size*r.uniform([.59,.48,.41],[1.41,.84,.83],(1,3))+np.r_[r.normal(0,.085,2),size*.03]
            tone=np.clip(r.uniform(.25,.68)+uv[:,2]*.217+r.normal(0.,.062,len(v)),.124,.98)
            c=np.c_[tone,tone*.94,tone,.83*tone];parts.add(p,t,(c,np.c_[tone,tone*.91]),uv=np.c_[uv[:,0]+.41*uv[:,2],uv[:,1]-.31*uv[:,2]])
        parts.write(lib,f'SM_Pumice{k}','M_Rindstone',nanite=True)

def fibre(lib):
    for i in range(3):
        rng=np.random.default_rng(1134+i);k=Kit();brown=('836043',.82,0.,.82)
        for branch in range([4,3,7][i]):
            a=rng.uniform(-.6,.6)+rng.choice((0.,2.6));d=np.array([np.cos(a),np.sin(a),0.]);h=np.array([-d[1],d[0],0.]);r=rng.uniform(.0034,.0096);length=rng.uniform(.16,.59);o=np.r_[rng.uniform(-.16,.19,2),rng.uniform(-.0038,.0038)]
            path=[o+length*u*d+h*rng.normal(0,.014)+[0.,0.,rng.uniform(-.004,.012)] for u in np.linspace(-.48,.5,6)]
            k.cord(path,np.linspace(r,.55*r,16),brown,n=6,s=3)
            for j in (2,4):
                b=path[j]+h*rng.uniform(-.142,.133)+d*rng.uniform(.051,.092)
                k.cord([path[j],.5*(path[j]+b)+[.012,.013,.006],b+[0.,0.,rng.uniform(.004,.033)]],r*.473,('503926',.89,0.,.83),n=5,s=3)
        k.write(lib,f'SM_Brush{i}')
        hay=Kit()
        for a in range([78,131,105][i]):
            rot=rng.uniform(0.,6.283);d=np.array([np.cos(rot),np.sin(rot),0]);h=np.array([-d[1],d[0],0]);full=rng.uniform(.064,.31)*[1.16,1.49,.62][i]
            x=np.r_[rng.normal(0,.082,2),-.037];bend=rng.uniform(.083,.184)*[1.,1.22,.91][i];rise=rng.uniform(.74,1.57)
            p,j=np.meshgrid(np.linspace(0,1,6),[-1.,0.,1.],indexing='ij');a0=rng.uniform(-.5,.57);dr=.0018+.0036*rng.random()
            dir0=h*np.cos(a0)+np.array([.0,.0,1.])*np.sin(a0)
            form=x+d*(p**1.31*bend)[...,None]+(dr*j*np.maximum(.04,1.-p**1.7))[...,None]*dir0+[0,0,1.]*(full*(rise*p-p**3*bend*2.7)+(.001-.0008*np.abs(j))*(1-p))[...,None]
            tone=srgb(str(rng.choice(['92703e','a4864a','9a964c','866634','767330','68662c','b99854','8c7237'])))
            colour=tone*(.12+1.05*np.sqrt(p))[:,:,None]*(1.+j*.18)[...,None];c=np.concatenate([colour,(p*p)[...,None]],axis=2)
            hay.add(form,mesh.grid(*j.shape),(c.reshape(-1,4),np.zeros((j.size,2))),np.stack([j*.12,p*.7],-1))
        hay.write(lib,f'SM_Hay{i}','M_DrySheaf')

def materials(lib):
    lib.material('M_Rindstone',block('Leached basalt / lichen / iron',(ROOT/'shaders/rindstone.hlsl').read_text(),'Albedo Nrm Rough Spec Cavity',World='Original',Weather='UV1',Tint='Vertex',Lava='T_Dolerite',LavaN='T_DoleriteN',ScaleMap='T_Seam',ScaleN='T_SeamN',Ash='T_Patch'),instance=True,nanite=True)
    lib.material('M_DrySheaf',block('After the rains','''
float4 veins=Texture2DSample(Grass,GrassSampler,TUV*float2(6.,1.));
float4 sun=Texture2DSample(Grass,GrassSampler,World.xy*.0014+World.z*.004);
float3 pigment=Tint*(.794+.46*veins.g)*lerp(float3(.67,.89,.73),float3(1.17,.82,.64),sun.r);
LightThrough=pigment*.351;
Cavity=.46+.47*Windage;
Nrm=normalize(float3((veins.gr-.5)*.25,1.));Rough=.83;Spec=.23;
return pigment;''','Albedo Nrm Rough Spec Cavity LightThrough',Tint='Vertex',World='Original',TUV='UV',Grass='T_Patch',Windage='Alpha'),block('Flex roots pinned',shader('gust'),'Bend',P='Original',Windage='Alpha',TimeSec='Time',Flex='S:3.72'),kind='leaves',double=True,instance=True)

def build(lib):
    materials(lib);joints(lib);chips(lib);fibre(lib)

if __name__=='__main__':
    out=Assets(sys.argv[1]);build(out);out.commit()
