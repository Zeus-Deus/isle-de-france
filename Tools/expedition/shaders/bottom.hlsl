// An albedo bed, not a second representation of the water column. Let the
// Single Layer pass supply the attenuation between seabed and surface.
float2 bedXY=.01*P.xy;
float4 rubble=Texture2DSample(Field,FieldSampler,bedXY*.0187);
float2 seams=bedXY*.261+.12*rubble.gb;
float2 flats=bedXY*.653+.06*rubble.rg;
float3 washed=Texture2DSample(Grain,GrainSampler,flats).rgb;
float3 reef=Texture2DSample(Coral,CoralSampler,seams).rgb;
float2 fines=Texture2DSample(GrainN,GrainNSampler,flats).rg*2.-1.;
float2 coral=Texture2DSample(CoralN,CoralNSampler,seams).rg*2.-1.;
float cover=smoothstep(.22,.85,Tint.r+.21*(rubble.g-.46)-.42*Tint.b);
float2 facet=lerp(fines*.24,coral*.65,cover);
Nrm=normalize(float3(facet,1.));
Rough=.78+.12*rubble.b;Spec=.27;Cavity=.86+.13*rubble.r;
return lerp(washed*float3(.97,1.013,1.036),reef*float3(.245,.321,.202),cover)*(.78+.36*rubble.g);
