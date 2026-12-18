// Anodised aluminium, stainless hardware, old black rubber and waxed canvas.
// A shared chart for knots in the line, abrasions and the bead-blast finish.
float2 microUV=TUV*float2(6.65,7.04);
float4 fleck=Texture2DSample(Grain,GrainSampler,microUV);
float4 haze=Texture2DSample(Grain,GrainSampler,.089*microUV+float2(.35,.47));
float4 speck=Texture2DSample(Grain,GrainSampler,.34*microUV+.412);
float linen=smoothstep(.78,.93,Finish.y);
float aged=saturate(Finish.y*1.63);
float salt=saturate((.54*haze.g+.46*speck.b-.63)*2.1)*aged;
float damage=smoothstep(.695,.797,haze.r+.25*speck.g-.127)*aged;
float veil=Weave;
float2 normal=lerp(fleck.rg,speck.gb,.25)-.5;
float2 twist=Texture2DSample(Cloth,ClothSampler,TUV*1.2).rg*2.-1.;
Metal=saturate(Finish.x)*(1.-.37*salt);
Nrm=normalize(float3(lerp(normal*(.30*aged+.045),twist*.49,linen),1));
Rough=clamp(veil+.077*(fleck.b-.5)+.1*(haze.r-.5)+.27*salt,.113,.95);
Spec=lerp(.332,.5,Metal);
float3 pigment=Tone*(1.+(.68*haze.g+.41*speck.r+.26*fleck.g-.675)*(.10+.58*aged));
return lerp(pigment,float3(.34,.31,.25),saturate(damage*.42+.21*salt));
