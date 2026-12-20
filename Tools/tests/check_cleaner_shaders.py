"""Compile both custom-expression bodies offline, not an engine shader test."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile


VERTEX = """
float3x3 GetLocalToWorld3x3(float3x3 frame) { return frame; }
float3 swim(float2 Rig,float Stroke,float Effort,float3x3 Parameters)
{
%s
}
float4 main(float3 p: POSITION, float2 uv: TEXCOORD0, float2 pair: TEXCOORD1) : SV_Position
{
    return float4(p+swim(uv,pair.x,pair.y,float3x3(1,0,0,0,1,0,0,0,1)),1.);
}
"""
PIXEL = """
float3 skin(float2 Chart,float2 Rig,float3 Tissue,float Film,
            out float3 Nrm,out float Rough,out float Spec)
{
%s
}
float4 main(float2 st: TEXCOORD0, float2 uv: TEXCOORD1, float4 tint: COLOR0) : SV_Target
{
    float3 n; float r,s;
    float3 pigment = skin(st,uv,tint.rgb,tint.a,n,r,s);
    return float4(pigment+n*s,r);
}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('art',type=Path)
    book = json.loads((parser.parse_args().art/'manifest.json').read_text())
    mat, = [m for m in book['materials'] if m['name']=='M_Cleaner']
    skin,bend = mat['blocks']
    with tempfile.TemporaryDirectory() as work:
        for stage,body,node in [('vert',VERTEX,bend),('frag',PIXEL,skin)]:
            name = 'cleaner.'+stage+'.hlsl'
            (Path(work)/name).write_text(body % node['code'])
            subprocess.run(['glslangValidator','-D','-V','-S',stage,'-e','main',name,'-o','cleaner.spv'],
                           cwd=work,check=True)
            subprocess.run(['spirv-val','cleaner.spv'],cwd=work,check=True)


if __name__=='__main__':
    main()
