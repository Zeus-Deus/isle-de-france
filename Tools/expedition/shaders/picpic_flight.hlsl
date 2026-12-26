float3 p = Parameters.PositionPrimitiveSpace;
float3 q = p;
if(part==7)
{
    q = lerp(p,float3(Chart,Rig.x),spread);
    float2 wrist = float2(3.2*side,2.77);
    float2 fore = q.yz-wrist;
    q.yz = wrist+fore*tip.x+float2(-fore.y,fore.x)*tip.y;
    float2 shoulder = float2(.84*side,2.84);
    float2 arm = q.yz-shoulder;
    q.yz = shoulder+arm*ax.x+float2(-arm.y,arm.x)*ax.y;
}
if(part==4 || part==5)
{
    float tuck = Fan.y*(part==4 ? 1.-Rig.x : 1.);
    q.xz += float2(-.81,.87)*tuck;
}
float3 center = part==6 ? float3(-2.,0.,2.02) : float3(1.,0.,2.85);
q -= center;
q.xz = q.xz*el.x+float2(-q.z,q.x)*el.y;
q.xy = q.xy*az.x+float2(-q.y,q.x)*az.y;
q += center;
q.z -= 1.22;
q.xz = q.xz*bow.x+float2(-q.z,q.x)*bow.y;
q.z += 1.22;
return mul(q-p,GetLocalToWorld3x3(Parameters));
