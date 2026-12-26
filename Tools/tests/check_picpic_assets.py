"""Read an asset-only or joined library; check actual trail transforms and contact pins."""
from pathlib import Path
import sys
import json
import struct
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Tools/expedition'))
from assets import load


def field():
    data=(ROOT/'Content/Field/Spur.trail').read_bytes()
    tag,n,c,f,s,r=struct.unpack_from('<6I',data)
    assert tag==0x32524d4c
    q=np.frombuffer(data,'<f4',n*3,24).reshape(-1,3).astype(float)
    offset=24+12*n+8*c+48*f
    trees=[]
    for _ in range(s):
        name=data[offset:offset+48].rstrip(b'\0').decode()
        size=struct.unpack_from('<i',data,offset+48)[0]
        if name=='SM_Copse3Wood':
            trees.extend(np.frombuffer(data,'<f4',size*9,offset+68).reshape(-1,9))
        offset+=68+36*size
    roots=np.frombuffer(data,'<f4',r*3,offset).reshape(-1,3)
    assert offset+12*r==len(data)
    return q,np.array(trees,float),roots


def check(out):
    assert (out/'manifest.json').exists(),'missing Pic-Pic transfer'
    from picpic import forks,twist
    package=json.loads((out/'manifest.json').read_text())
    mats={m['name']:m for m in package['materials']}
    for name in ['PicPic','PicPicSpray']:
        m,=[m for m in package['meshes'] if m['name']=='SM_'+name]
        assert not m['nanite'] and not m['collision'] and m['mat']=='M_'+name
        assert mats[m['mat']]['double']
        v,f=load(out/m['file'])
        assert np.isfinite(v).all() and f.max()<len(v) and len(np.unique(f))==len(v)
        assert np.allclose(np.linalg.norm(v[:,3:6],axis=1),1.,atol=.001)
        assert np.ptp(v[f,13],axis=1).max()==0
        print(name,len(v),len(f),'extents cm',np.ptp(v[:,:3]*100,axis=0))
        assert len(f)<32000,'requires an explicit resident-proxy workshop policy'
    skin,bend=mats['M_PicPic']['blocks']
    for b in [skin,bend]:
        assert b['inputs']['Rig']=='UV1' and b['inputs']['Chart']=='UV'
        for k in ('Wing','Neck','Fan'):assert b['inputs'][k]=='V:0,0,0'
    for k in ('T_PicPicNap','T_PicPicBlade'):
        image=np.array(Image.open(out/(k+'.png')))
        assert image.shape[:2]==(512,512) and image.std()>10
    body,tri=load(out/'SM_PicPic.bin')
    p=body[:,:3]*100
    assert len(tri)<22000
    assert 9.42<np.linalg.norm(p[p[:,0].argmax()]-p[p[:,0].argmin()])<9.60
    for side in (-1,1):
        assert np.sum((body[:,13]==3*side)&(body[:,17]<.2))>30
        assert np.sum(body[:,13]==7*side)>650
    spray=v[:,:3]*100
    for (x,y,z),rot in zip(forks(),Rotation.from_euler('z',twist()[:,None],degrees=True)):
        for offset in (-8.,8.):
            pin=np.array([x,y,z])+rot.apply([0,offset,0]);d=rot.inv().apply(spray[v[:,13]==11]-pin)
            assert np.sum((abs(d[:,1])<.001)&(abs(np.hypot(d[:,0],d[:,2])-.22)<.001))>=10
    q,trees,roots=field()
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q[:,:2],axis=0),axis=1))]
    for j in (35,74):
        row=trees[j]
        _,idx=cKDTree(q[:,:2]).query(row[:2]);t=q[idx]-row[:3]
        yaw=np.arctan2(t[1],t[0]);rot=Rotation.from_euler('z',yaw)
        world=rot.apply(spray)+row[:3]
        clearance=cKDTree(q[:,:2]).query(world[:,:2])[0].min()
        print('tree',j,'station m',round(arc[idx]/100,3),'yaw',np.degrees(yaw),'tread cm',round(clearance,2),'above trail cm',np.round([world[:,2].min()-q[idx,2],world[:,2].max()-q[idx,2]],1))
        assert clearance>105 and np.min(world[:,2]-q[idx,2])>74
        assert np.linalg.norm(roots[:,:2]-row[:2],axis=1).min()<.01




def shader_check(out):
    import subprocess
    import tempfile
    materials=json.loads((out/'manifest.json').read_text())['materials']
    ctx="""
#define Texture2DSample(T,S,C) T.Sample(S,C)
struct Context { float3 PositionPrimitiveSpace; float3x3 TangentToWorld; };
float3x3 GetLocalToWorld3x3(Context P){return P.TangentToWorld;}
"""
    with tempfile.TemporaryDirectory() as work:
        for m in materials:
            if m['name'] not in ('M_PicPic','M_PicPicSpray'):continue
            for b in m['blocks']:
                vert='Bend' in b['outputs']
                stage='vert' if vert else 'frag'
                tex='Nap' if m['name']=='M_PicPic' else 'Blade'
                inputs='Context Parameters,float2 Chart,float2 Rig,float3 Wing,float3 Neck,float3 Fan'
                args='ctx,st,rig,w,n,f'
                if not vert:
                    inputs+=',float3 Tint,float Film,out float3 Nrm,out float Rough,out float Spec'
                    args+=',t.rgb,t.a,normal,r,s'
                code=ctx+f'Texture2D {tex}; SamplerState {tex}Sampler;\n'
                code+='float3 node('+inputs+'){\n'+b['code']+'\n}\n'
                code+="""float4 main(float3 p:TEXCOORD0,float2 st:TEXCOORD1,float2 rig:TEXCOORD2,
float3 w:TEXCOORD3,float3 n:TEXCOORD4,float3 f:TEXCOORD5,float4 t:COLOR0):"""
                code+='SV_Position' if vert else 'SV_Target'
                code+=' { Context ctx={p,float3x3(1,0,0,0,1,0,0,0,1)};float3 normal;float r,s;'
                code+='float3 val=node('+args+');'
                code+='return float4(val+p,1);}' if vert else 'return float4(val+normal*s,r);}'
                name=m['name']+'.'+stage+'.hlsl'
                (Path(work)/name).write_text(code)
                subprocess.run(['glslangValidator','-D','-V','-S',stage,'-e','main',name,'-o','node.spv'],cwd=work,check=True)
                subprocess.run(['spirv-val','node.spv'],cwd=work,check=True)


if __name__=='__main__':
    check(Path(sys.argv[1]))
    if '--shader' in sys.argv:shader_check(Path(sys.argv[1]))
