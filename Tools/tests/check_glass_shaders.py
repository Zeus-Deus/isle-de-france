"""Compile both Glass Row fragment nodes offline. Not an Unreal draw."""
from pathlib import Path
import json,subprocess,sys,tempfile


def check(art):
    mats=json.loads((art/'manifest.json').read_bytes())['materials']
    for key in ('M_RowStone','M_GatherLens'):
        mat,=[m for m in mats if m['name']==key]
        block,=mat['blocks']
        data=['struct Surface {float3x3 TangentToWorld;};',
              '#define Texture2DSample(t,s,u) t.Sample(s,u)']
        for name,value in block['inputs'].items():
            if value.startswith('T_'):
                data.append('Texture2D '+name+';SamplerState '+name+'Sampler;')
            else:
                kind='float2' if value in ('UV','UV1') else 'float3' if value in ('Vertex','Original') or value.startswith('V:') else 'float'
                data.append(kind+' '+name+';')
        assert block['outputs'][:4]==['Albedo','Nrm','Rough','Spec']
        wide=block['outputs'][-1]=='Glow'
        extra='float3 Glow' if wide else 'float Cavity'
        data+=['float3 body(Surface Parameters,out float3 Nrm,out float Rough,out float Spec,out '+extra+') {',
               block['code'],'}', 'float4 main():SV_Target {',
               'Surface P;P.TangentToWorld=float3x3(1,0,0,0,1,0,0,0,1);',
               'float3 n;float r,s;'+extra+';',
               'float3 a=body(P,n,r,s,'+block['outputs'][-1]+');',
               'return float4(a+n*s+'+block['outputs'][-1]+',r);}']
        with tempfile.TemporaryDirectory() as work:
            shader=key+'.frag.hlsl'
            (Path(work)/shader).write_text('\n'.join(data))
            subprocess.run(['glslangValidator','-D','-V','-e','main','-S','frag',shader,'-o','glass.spv'],cwd=work,check=True)
            subprocess.run(['spirv-val','glass.spv'],cwd=work,check=True)


if __name__=='__main__':check(Path(sys.argv[1]))
