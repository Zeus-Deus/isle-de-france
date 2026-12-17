float3 detail=Texture2DSample(Pores,PoresSampler,TUV).rgb;
float2 n=Texture2DSample(PoresN,PoresNSampler,TUV).rg*2.-1.;
float film=1.-smoothstep(.071,.192,P.z*.01);
Nrm=normalize(float3(n,.94));
Rough=lerp(Matte*detail.b,.285,film*.85);
Spec=.28;
Cavity=detail.g;
return Tone*detail.r*(1.-film*.34);
