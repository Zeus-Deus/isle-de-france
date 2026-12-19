"""Authored dry-garden masonry, beds, channel and two reusable handles.

The slice is small by design: a return landing, a working water line and a
reversible bypass. Meshes are metre-space and imported by the existing UE 5.9
asset recipe; runtime state lives in FDryGarden.
"""
from pathlib import Path
import sys
import numpy as np
from assets import Assets, mesh, block


DRY_SHADER = r'''
float3 p=Point*.01;
float4 pore=Texture2DSample(Pores,PoresSampler,p.xz*.73+p.xy*.19);
float family=saturate(Tag);
float soil=step(.78,family);
float wet=saturate(Flow)*(1.-.24*soil);
float salt=saturate(Salt)*soil;
float3 basalt=Source.rgb*(.83+.24*pore.r+.08*sin(p.x*7.+p.y*3.));
float3 earth=lerp(float3(.16,.075,.031),float3(.39,.205,.074),pore.g);
float3 c=lerp(basalt,earth,soil);
c=lerp(c,c*float3(.36,.57,.67)+float3(.015,.035,.048),wet);
c=lerp(c,float3(.64,.53,.30),salt*.63);
Nrm=normalize(float3((pore.rg-.5)*(.19+.12*soil),1.));
Rough=lerp(.72,.34,wet)+.08*soil;
Spec=lerp(.18,.42,wet);
Cavity=.62+.28*pore.b;
return c;
'''


def box(parts, centre, size, colour, family):
    c=np.asarray(centre,float);s=np.asarray(size,float)*.5
    corners=np.array([[x,y,z] for z in (-s[2],s[2]) for y in (-s[1],s[1]) for x in (-s[0],s[0])])+c
    faces=np.array([[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]])
    normals=np.array([[-1,0,0],[1,0,0],[0,-1,0],[0,1,0],[0,0,-1],[0,0,1]],float)
    verts=[];tris=[];uv=[];cols=[];ns=[]
    for i,face in enumerate(faces):
        start=len(verts); verts.extend(corners[face]);
        tris.extend([[start,start+1,start+2],[start,start+2,start+3]])
        uv.extend([[0,0],[1,0],[1,1],[0,1]])
        cols.extend([[*colour,family]]*4);ns.extend([normals[i]]*4)
    parts.append((np.asarray(verts),np.asarray(tris),np.asarray(uv),np.asarray(cols),np.asarray(ns)))


def cylinder(parts, centre, radius, height, colour, family, sides=20):
    cx,cy,cz=centre;a=np.arange(sides)*2*np.pi/sides
    ring=np.c_[cx+radius*np.cos(a),cy+radius*np.sin(a),np.full(sides,cz)]
    top=ring.copy();top[:,2]+=height
    verts=[];tris=[];uv=[];cols=[];ns=[]
    for i in range(sides):
        j=(i+1)%sides;start=len(verts)
        verts.extend([ring[i],ring[j],top[j],top[i]])
        n=np.array([np.cos((a[i]+a[j])/2),np.sin((a[i]+a[j])/2),0.])
        tris.extend([[start,start+1,start+2],[start,start+2,start+3]])
        uv.extend([[0,0],[1,0],[1,1],[0,1]]);cols.extend([[*colour,family]]*4);ns.extend([n]*4)
    parts.append((np.asarray(verts),np.asarray(tris),np.asarray(uv),np.asarray(cols),np.asarray(ns)))


def emit(lib,name,parts,material='M_DryGarden'):
    v=np.concatenate([p[0] for p in parts]);t=[];off=0
    for p in parts:t.append(p[1]+off);off+=len(p[0])
    lib.add(name,material,v,np.concatenate(t),uv=np.concatenate([p[2] for p in parts]),
            c=np.concatenate([p[3] for p in parts]),n=np.concatenate([p[4] for p in parts]),
            nanite=False,collision=False)


def build(lib):
    # The coast bundle already owns T_Patch when this recipe is merged into
    # the production compiled manifest. Keep the recipe standalone as well.
    if 'T_Patch' not in lib.textures:
        lib.texture('T_Patch','data')
    lib.material('M_DryGarden',block('Basalt / soil / waterline with salt memory',DRY_SHADER,
        'Albedo Nrm Rough Spec Cavity',Point='Original',Source='Vertex',Tag='Alpha',
        Pores='T_Patch',Flow='Dynamic:Flow',Salt='Dynamic:Salt'))

    parts=[]
    box(parts,(0,0,0),(14.6,9.4,.34),(.24,.18,.12),.12)
    box(parts,(0,4.35,1.05),(14.6,.38,2.1),(.19,.15,.11),.08)
    box(parts,(-6.9,0,1.0),(.38,8.7,2.0),(.20,.15,.10),.09)
    box(parts,(6.9,0,.78),(.38,8.7,1.55),(.22,.16,.11),.10)
    # Two raised growing beds leave a readable service lane between them.
    box(parts,(-3.35,-2.35,.48),(4.1,2.6,.62),(.20,.10,.045),.93)
    box(parts,(-3.35,2.25,.48),(4.1,2.6,.62),(.20,.10,.045),.93)
    box(parts,(3.45,2.22,.42),(3.8,2.3,.50),(.24,.12,.05),.94)
    emit(lib,'SM_DryGardenBody',parts)

    parts=[]
    box(parts,(1.25,0,.24),(11.3,.72,.10),(.36,.27,.15),.62)
    box(parts,(1.25,-.67,.43),(11.3,.18,.42),(.18,.14,.10),.08)
    box(parts,(1.25,.67,.43),(11.3,.18,.42),(.18,.14,.10),.08)
    emit(lib,'SM_DryGardenChannel',parts)

    parts=[]
    box(parts,(1.25,0,.315),(10.9,.34,.018),(.12,.20,.25),.80)
    emit(lib,'SM_DryGardenFlow',parts)

    parts=[]
    box(parts,(-3.35,-2.35,.815),(3.5,1.8,.026),(.38,.19,.05),.96)
    box(parts,(-3.35,2.25,.815),(3.5,1.8,.026),(.38,.19,.05),.96)
    box(parts,(3.45,2.22,.675),(3.1,1.6,.026),(.38,.19,.05),.96)
    emit(lib,'SM_DryGardenSalt',parts)

    parts=[]
    cylinder(parts,(0,0,0),.24,.15,(.21,.16,.11),.10)
    box(parts,(0,.02,.72),(.18,.16,1.25),(.43,.29,.12),.53)
    cylinder(parts,(0,.02,1.35),.12,.08,(.39,.24,.09),.55,16)
    emit(lib,'SM_DryGardenHandle',parts)


if __name__=='__main__':
    if len(sys.argv) not in (2,3):raise SystemExit('usage: drygarden.py OUTPUT [EXISTING_MANIFEST_DIR]')
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=len(sys.argv)==3)
    lib=Assets(out)
    if len(sys.argv)==3:lib.join(Path(sys.argv[2]))
    build(lib);lib.commit()
