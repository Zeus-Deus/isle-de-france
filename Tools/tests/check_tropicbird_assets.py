"""Read back the focused bird transfer. Pass --shader for portable HLSL syntax checks."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'expedition'))
from assets import load


def compile_nodes(skin,fold):
    # Custom node signatures, not UE shader permutations.
    start = """
struct Context { float3 PositionPrimitiveSpace; float3x3 TangentToWorld; };
float3x3 GetLocalToWorld3x3(Context P){return P.TangentToWorld;}
float3 bird(Context Parameters, float2 Rig, float3 Stroke, float3 Bearing, float3 Wake"""
    vert = """) {
%s
}
float4 main(float3 p: POSITION, float2 rig:TEXCOORD0,float3 a:TEXCOORD1,float3 b:TEXCOORD2,float3 c:TEXCOORD3): SV_Position{
 Context ctx={p,float3x3(1,0,0,0,1,0,0,0,1)};
 return float4(p+bird(ctx,rig,a,b,c),1);
}"""
    frag = """,float2 Chart,float3 Tint,float Film,out float3 Nrm,out float Rough,out float Spec){
%s
}
float4 main(float2 st:TEXCOORD0,float2 rig:TEXCOORD1,float4 tint:COLOR0,float3 a:TEXCOORD2,float3 b:TEXCOORD3,float3 c:TEXCOORD4):SV_Target{
 Context ctx={a,float3x3(1,0,0,0,1,0,0,0,1)};
 float3 n;float r,s;
 float3 rgb=bird(ctx,rig,a,b,c,st,tint.rgb,tint.a,n,r,s);
 return float4(rgb+n*s,r);
}"""
    with tempfile.TemporaryDirectory() as work:
        for stage,body,node in [('vert',vert,fold),('frag',frag,skin)]:
            name='plume.'+stage+'.hlsl'
            (Path(work)/name).write_text(start+body%node['code'])
            subprocess.run(['glslangValidator','-D','-V','-S',stage,'-e','main',name,'-o','bird.spv'],cwd=work,check=True)
            subprocess.run(['spirv-val','bird.spv'],cwd=work,check=True)


def check(root,shader):
    assert (root/'manifest.json').exists(), 'no tropicbird library'
    data=json.loads((root/'manifest.json').read_text())
    item,=[m for m in data['meshes'] if m['name']=='SM_Tropicbird']
    assert not item['nanite'] and not item['collision'] and item['mat']=='M_Tropicbird'
    mat,=[m for m in data['materials'] if m['name']==item['mat']]
    assert mat['double'] and mat['instance'] and mat['kind']=='surface'
    skin,fold=mat['blocks']
    assert fold['outputs']==['Bend'] and skin['outputs']==['Albedo','Nrm','Rough','Spec']
    for node in skin,fold:
        assert node['inputs']['Rig']=='UV1'
        for k in ('Stroke','Bearing','Wake'):assert node['inputs'][k].startswith('V:')
    v,f=load(root/item['file'])
    assert np.isfinite(v).all() and len(f)<16500 and f.max()<len(v) and len(np.unique(f))==len(v)
    p=v[:,:3]*100
    x,y,z=p.T
    tri=p[f];cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    assert np.linalg.norm(cross,axis=1).min()>1e-6
    assert np.allclose(np.linalg.norm(v[:,3:6],axis=1),1.,atol=.001)
    assert 73<np.ptp(x)<78 and 91<np.ptp(y)<93 and 9<np.ptp(z)<14
    tag=v[:,13];r,g,b=v[:,14:17].T
    assert np.all(np.ptp(tag[f],axis=1)==0)
    assert (x[(r>.55)&(b<.09)]>13).sum()>38
    for side in (-1,1):
        u=side*y
        assert ((u>34)&(r<.08)).sum()>48 and ((u>6)&(u<21)&(r<.08)).sum()>40
        assert ((tag==side*7)&(x< -54)).sum()>3
        assert ((tag==side*6)&(z>0)).sum()>400
        assert ((tag==side*3)&(v[:,17]<.2)).sum()>16
    print(len(v),'vertices',len(f),'triangles; cm extents',np.ptp(p,axis=0))
    if shader:compile_nodes(skin,fold)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    cli.add_argument('--shader',action='store_true')
    args=cli.parse_args()
    check(args.out,args.shader)
