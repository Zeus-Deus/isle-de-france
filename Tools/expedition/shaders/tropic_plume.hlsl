float3x3 basis = GetLocalToWorld3x3(Parameters);
float3x3 frame = Parameters.TangentToWorld;
float3 rgb = Tint;
float nap = 0.;
if(tract==1)
{
    float width = .91*smoothstep(6.6,10.3,Chart.x)*(1.-.72*smoothstep(12.,14.,Chart.x));
    float eye = abs(Chart.y-3.13-.097*(Chart.x-11.));
    float stripe = smoothstep(.08,.27,width)*(1.-smoothstep(width-.07,width+.07,eye));
    rgb = lerp(rgb,float3(.008,.009,.014),stripe);
}
if(tract==5 || tract==9)
{
    // One diagonal crossing both the leading edge and shingled coverts.
    float upper = tract==9 ? 1. : smoothstep(-.05,.23,Chart.y);
    float offset = Chart.x-.52*reach+5.6;
    float width = 2.03*smoothstep(3.9,9.,reach)*(1.-smoothstep(18.,23.5,reach));
    float band = upper*smoothstep(.03,.38,width)*(1.-smoothstep(width-.19,width+.08,abs(offset)));
    rgb = lerp(rgb,float3(.012,.014,.021),band);
}
if(tract>=6)
{
    float quill = 1.-smoothstep(.012,.065,abs(Chart.y));
    float barb = 6.2831853*((tract==9 ? 2. : 56.)*Chart.x-3.8*abs(Chart.y));
    float sheen = sin(barb)*.021;
    nap = .067*sign(Chart.y)*(1.-quill)+sheen;
    rgb *= 1.+sheen+.09*quill;
}
float3 q = mul(basis,mul(normalize(float3(0.,nap,1.)),frame));
q.xz = q.xz*wy.x+float2(-q.z,q.x)*wy.y;
q.xy = q.xy*az.x+float2(-q.y,q.x)*az.y;
q.yz = q.yz*wx.x+float2(-q.z,q.y)*wx.y;
q.yz = q.yz*ax.x+float2(-q.z,q.y)*ax.y;
Nrm = normalize(mul(frame,mul(q,basis)));
Rough = clamp(Film,.07,.87);
Spec = lerp(.5,.27,smoothstep(.12,.59,Film));
return min(.89,rgb);
