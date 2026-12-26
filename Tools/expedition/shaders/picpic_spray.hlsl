float3 grain = Texture2DSample(Blade,BladeSampler,Chart).rgb;
float3 rgb = Tint;
if(Rig.y==12.)
{
    rgb *= .75+.57*grain.x;
    rgb = lerp(rgb,float3(.148,.072,.022),grain.y*.78);
    float vein = Chart.y-.5;
    Nrm = normalize(float3(.047*(grain.z-.5),.18*sign(vein)*exp(-abs(vein)*18.),1.));
}
else
{
    rgb *= .59+.85*grain.z;
    Nrm = normalize(float3(.17*(grain.x-.5),.48*(grain.z-.5),1.));
}
Rough = clamp(Film+.14*(grain.z-.5),.32,.89);
Spec = .32;
return rgb;
