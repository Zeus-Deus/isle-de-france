// Default-lit dielectric; highlights come from the scene, never the atlas.
float3 color = Texture2DSample(Pigment,PigmentSampler,Chart).rgb;
float3 detail = Texture2DSample(Relief,ReliefSampler,Chart).rgb;
float3 grain = normalize(float3(2.*detail.rg-1.,1.));
// Match pitch then yaw in the moving skull, including mirrored UVs.
float head = Rig.y < 1.5 ? Rig.x : 0.;
float dip = .241*saturate(Strike)*head;
float3 lateral = GetLocalToWorld3x3(Parameters)[1];
float3x3 frame = Parameters.TangentToWorld;
float handed = sign(dot(cross(frame[0],frame[1]),frame[2]));
float3 side = handed*normalize(mul(frame,lateral));
grain = grain*cos(dip)+cross(side,grain)*sin(dip)+side*dot(side,grain)*(1.-cos(dip));
float angle = .255*clamp(Lookout,-1.,1.)*head;
float3 up = normalize(2.*Axis.rgb-1.);
Nrm = grain*cos(angle)+cross(up,grain)*sin(angle)+up*dot(up,grain)*(1.-cos(angle));
Rough = clamp(detail.b,.105,.79);
Spec = lerp(.44,.33,smoothstep(.15,.43,Rough));
Cavity = saturate(Access);
return color;
