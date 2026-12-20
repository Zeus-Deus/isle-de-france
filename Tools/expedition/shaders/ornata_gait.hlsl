// Primitive space cm -> drawing mm. Positive Lookout turns towards local +Y.
float3 p = Parameters.PositionPrimitiveSpace * 10.0;
float look = clamp(Lookout,-1.0,1.0);
float walk = saturate(Stride);
float3 delta = float3(0.,0.,0.);
float wave = sin(Cycle-.093*p.x);
if (Rig.y > 1.5)
{
    // Opposite diagonals land half a cycle apart. During stance cancel a
    // uniform +12 mm/cycle of root travel; a smooth return keeps C1 contact.
    float u = frac(Cycle*.15915494309 + (Rig.x < 0.0 ? .5 : 0.0));
    float recovery = saturate((u-.55)/.45);
    float arch = 4.*recovery*(1.-recovery);
    float stepX = 12.*(.275-u+recovery*recovery*(3.-2.*recovery));
    float planted = abs(Rig.x);
    delta.x = stepX*planted;
    delta.y = .76*wave*(1.-planted) + sign(p.y)*.65*arch*planted;
    delta.z = (1.72*arch*arch+.21*abs(wave)*(1.-planted))*planted;
    delta *= walk;
}
else
{
    // Rib expansion and a faster swallow under the chin; don't lift the feet.
    float ribs = 1.-smoothstep(3.,14.,abs(p.x-.5));
    float throat = (1.-smoothstep(1.,6.,abs(p.x-16.2)))*(1.-smoothstep(3.,6.,p.z));
    delta.y = .033*p.y*sin(Breath)*ribs;
    delta.z = .025*(p.z-4.)*sin(Breath)*ribs-.33*throat*sin(Breath*2.+.73);
    // The mask reaches full strength behind both eyes. Keep the muzzle rigid.
    float yaw = .255*look*Rig.x;
    // At full reach the lower lip passes through the prey's height,
    // never through the timber. Both eyes rotate with the cranium.
    float snap = saturate(Strike);
    float nod = .241*snap*Rig.x;
    float2 neck = p.xz-float2(11.9,6.);
    float2 dip = neck*(cos(nod)-1.)+float2(neck.y,-neck.x)*sin(nod);
    delta.xz += dip;
    float2 q = p.xy+float2(dip.x,0.)-float2(15.,0.);
    delta.xy += q*(cos(yaw)-1.)+float2(-q.y,q.x)*sin(yaw);
    delta.z += (1.-snap)*Rig.x*(p.x-15.)*(.029*abs(look)+.007*sin(Breath+.35));
    float tail = smoothstep(17.,78.,-p.x);
    delta.y += tail*(2.15*sin(.50*Breath+.085*p.x)+1.85*look);
    delta.y += walk*((1.-smoothstep(12.,23.,p.x))*.76*wave+tail*2.35*sin(Cycle+.115*p.x));
    delta.z += walk*(1.-smoothstep(13.,20.,abs(p.x)))*.18*wave*wave;
}
return mul(delta*.1,GetLocalToWorld3x3(Parameters));
