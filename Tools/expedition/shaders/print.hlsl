// The film sleeve is part of the world. The print has slightly more gloss
// than the rag page. No self illumination and no fixed lighting in the print.
// UV1.y: 2 bound spread, 3 back of the leaf, 4 printed face.
float incoming=step(2.5,Finish.y)*(1.-step(3.5,Finish.y));
float under=step(.5,TUV.x)*saturate(Turning)*(1.-step(2.5,Finish.y));
float turn=floor(clamp(lerp(Previous,Folio,max(incoming,under)),0.,3.)+.5);
float2 page=float2(fmod(turn,2.),floor(turn*.5));
float2 coord=.5*(page+clamp(TUV,.004,.996));
float4 paper=Texture2DSampleBias(Letters,LettersSampler,coord,-.71);
float4 stock=Texture2DSample(Grain,GrainSampler,TUV*float2(7.25,4.2));
float4 thread=Texture2DSample(Cloth,ClothSampler,TUV*float2(2.4,1.5));
float print=1.-smoothstep(.0,.012,max(abs(TUV.x-.261)-.193,abs(TUV.y-.41)-.19));
float leaf=step(1.68,Finish.y);
float linen=smoothstep(.71,.95,Finish.y)*(1.-leaf);
float2 weave=Texture2DSample(ClothN,ClothNSampler,TUV*1.6).rg*2.-1.;
float2 detail=lerp((stock.rg-.5)*.49,weave*.51,linen);
float damp=saturate(.6*stock.r+.5*stock.g-.24);
Metal=Finish.x;
Rough=clamp(Weave+.083*(stock.b-.5)-.227*print*leaf,.13,.92);
Spec=lerp(.30,.39,Metal);
Nrm=normalize(float3(detail*lerp(1.,.22,leaf),1));
Cavity=1.-.19*(1.-leaf)*damp;
float3 stain=lerp(1.,.41+1.23*thread.rgb,linen);
float3 printColor=paper.rgb*float3(.904,.919,.947)*(.80+.18*saturate(Backlight));
return lerp(Tone*stain*(.84+.32*damp),printColor,leaf);
