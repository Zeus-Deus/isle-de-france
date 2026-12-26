float3x3 basis = GetLocalToWorld3x3(Parameters);
float3x3 frame = Parameters.TangentToWorld;
float3 color = Tint;
float2 st = part==7 ? float2(Tint.r,2.*Tint.g-1.) : Chart;
float3 fibres = Texture2DSample(Nap,NapSampler,st).rgb-.5;
float2 detail = 0.;
if(part==1)
{
    color *= 1.+.49*fibres.r;
    detail = fibres.gb*.38;
}
if(part>=6)
{
    float shaft = 1.-smoothstep(.012,.087,abs(st.y));
    float wear = smoothstep(.49,1.,abs(st.y))+.45*smoothstep(.86,1.,st.x);
    float relief = sin((st.x*47.-abs(st.y)*3.2)*6.28318);
    if(part==7)color = float3(.246,.208,.168)*Tint.b*Tint.b*1.27;
    color *= 1.+.64*wear+.23*shaft+.18*fibres.g+.029*relief;
    detail = float2(.048*relief,.131*st.y+.078*fibres.g);
}
float3 q = mul(basis,mul(normalize(float3(detail,1.)),frame));
if(part==7)
{
    q = normalize(lerp(q,float3(.08,-.09*side,1.),spread));
    q.yz = q.yz*tip.x+float2(-q.z,q.y)*tip.y;
    q.yz = q.yz*ax.x+float2(-q.z,q.y)*ax.y;
}
q.xz = q.xz*el.x+float2(-q.z,q.x)*el.y;
q.xy = q.xy*az.x+float2(-q.y,q.x)*az.y;
q.xz = q.xz*bow.x+float2(-q.z,q.x)*bow.y;
Nrm = normalize(mul(frame,mul(q,basis)));
Rough = clamp(Film+.046*fibres.b,.075,.88);
Spec = part==3 ? .49 : .275;
return saturate(color);
