"""Offline syntax and SPIR-V validation, not a native material import."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


PREFIX='''
struct Params {float3 PositionPrimitiveSpace;float3x3 TangentToWorld;};
float3x3 GetLocalToWorld3x3(Params p){return p.TangentToWorld;}
#define Texture2DSample(t,s,u) t.Sample(s,u)
Texture2D Grit;SamplerState GritSampler;
Texture2D Fibre;SamplerState FibreSampler;
'''


def compile_nodes(root):
    mats=json.loads((root/'manifest.json').read_text())['materials']
    mat,=[m for m in mats if m['name']=='M_SandRunner']
    with tempfile.TemporaryDirectory() as work:
        for node in mat['blocks']:
            vertex=node['outputs']==['Bend']
            stage='vert' if vertex else 'frag'
            args=[]
            for k,v in node['inputs'].items():
                if v.startswith('T_'):continue
                typ='float2' if v in ('UV','UV1') else 'float3' if v=='Vertex' or v.startswith('V:') else 'float'
                args.append(typ+' '+k)
            outputs='' if vertex else ',out float3 Nrm,out float Rough,out float Spec,out float Cavity'
            code=PREFIX+';\n'.join(args)+';\nfloat3 body(Params Parameters'+outputs+') {\n'+node['code']+'\n}\n'
            code+='float4 main(float3 p:TEXCOORD0):'+('SV_Position' if vertex else 'SV_Target')+' {\n'
            code+='Params P;P.PositionPrimitiveSpace=p;P.TangentToWorld=float3x3(1,0,0,0,1,0,0,0,1);\n'
            code+=('return float4(p+body(P),1.);}' if vertex else
                   'float3 n;float r,s,c;float3 a=body(P,n,r,s,c);return float4(a*c+n*s,r);}')
            name='runner.'+stage+'.hlsl'
            (Path(work)/name).write_text(code)
            for cmd in (['glslangValidator','-D','-V','-S',stage,'-e','main',name,'-o','runner.spv'],
                        ['spirv-val','runner.spv']):
                print(' '.join(cmd),flush=True);subprocess.run(cmd,cwd=work,check=True)


if __name__=='__main__':compile_nodes(Path(sys.argv[1]))
