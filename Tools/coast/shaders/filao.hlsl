float4 leaf=Texture2DSample(Foliage,FoliageSampler,TUV);
float sunbleach=.5+.3*sin(P.x*.018+P.y*.017-P.z*.031)+.19*sin(P.y*.034+P.x*.041);
float3 age=lerp(float3(.91,.97,.95),float3(1.48,.84,.68),Tint.b);
float3 c=leaf.rgb*age*lerp(.69,1.36,Tint.r)*lerp(.77,1.,Tint.g)*(.90+.17*sunbleach);
// At close range the atlas uses its physical clip threshold. Once the
// separations in a tuft are too small to resolve they should shade as a
// group. Use the narrow footprint (not the long one at grazing angles)
// so a tilted sprig doesn't turn back into a solid strip.
float2 dax=ddx(TUV)*4096.;
float2 day=ddy(TUV)*4096.;
float minorFoot=abs(dax.x*day.y-day.x*dax.y)*rsqrt(max(.0001,max(dot(dax,dax),dot(day,day))));
float unresolved=smoothstep(18.,58.,minorFoot);
// Shade the leeward core of each bunch more than the exposed tips.
// This restores the grouped middle distance without widening single needles.
float sheltered=1.-smoothstep(.42,.93,Tint.g);
// At distance a low-opacity hole inside a sheltered tuft is not open
// sky. Resolve the visible outer strands at the normal clip threshold,
// but retain the occlusion of neighbours in the core beyond mip five.
float core=smoothstep(.145,.277,leaf.a)*smoothstep(29.,55.,minorFoot);
Cover=saturate(leaf.a*(1.+(.442+.183*sheltered)*unresolved+(.108+.082*sheltered)*core));
// Exposed new tips scatter more skylight than dried and sheltered shoots.
float tips=saturate(.64*Tint.g+.43*Tint.r-.61*Tint.b);
LightThrough=c*lerp(float3(.71,.81,.56),float3(1.13,1.10,.88),tips);
Spec=.197;
Rough=.713;
Cavity=Tint.g;
return c;
