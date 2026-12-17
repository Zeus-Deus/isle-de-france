// The lamina is shaped geometry; a shadow ray sees the split in its apex.
// Fine veins and senescence follow the fold, not world-space tiling.
float4 ink=Texture2DSample(Veins,VeinsSampler,TUV);
float lamina=Botany.x;
float damage=lamina*smoothstep(.03,.46,ink.a);
float3 pigment=lerp(Tint,Tint*float3(1.39,.49,.42),damage);
pigment*=lerp(1.,.51+ink.b,lamina);
pigment+=smoothstep(.59,.84,ink.b)*lamina*float3(.025,.013,.003);
Nrm=normalize(float3((ink.rg-.5)*lamina*.86,1.));
Rough=lerp(.69,.357+.22*Botany.y+.11*damage,lamina);
Spec=lerp(.203,.348,lamina);
Cavity=lerp(.72,.93+.07*ink.b,lamina);
LightThrough=pigment*float3(.63,.81,.39)*lamina;
return pigment;
