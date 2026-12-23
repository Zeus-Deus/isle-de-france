// Dull emulsion and a clean back. A single layer in front of real paper;
// it can reflect the lamp but cannot put light into an unlit room.
float2 st=clamp(TUV,.002,.998);
float3 film=Texture2DSample(Silver,SilverSampler,st).rgb;
float4 grain=Texture2DSample(Grain,GrainSampler,st*3.1);
float4 wipe=Texture2DSample(Grain,GrainSampler,st*.83+.12);
float2 rim=min(st,1.-st);
float tarnish=(1.-smoothstep(.0,.049,min(rim.x,rim.y)))*(.42+.51*wipe.g);
float dye=1.-saturate(dot(film,float3(.21,.72,.07)));
float dull=.035*wipe.b+.053*grain.g+tarnish*.18;
Transmit=clamp(film*float3(.88,.961,.982)*(1.-.26*tarnish),.012,.989);
Coverage=1.;
Alpha=saturate(.021+.062*dye+.16*tarnish);
Rough=.151+dull+.076*dye;
Spec=.425;
Nrm=normalize(float3((grain.rg-.5)*(.012+.026*tarnish)+(wipe.gb-.5)*.009,1.));
return lerp(float3(.042,.083,.086),float3(.073,.052,.041),tarnish);
