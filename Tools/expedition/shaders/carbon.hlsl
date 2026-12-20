// An actual strip through the rollers: wind the old leaf out at the top,
// show the next below it. All the contrast is borrowed from the room.
float face=step(1.9,Finish.y);
float2 page=saturate(TUV);float advance=page.y+saturate(Feed);
float leafNo=clamp(floor(lerp(LastLeaf,Leaf,step(1.,advance))+.5),0.,23.);
float2 at=float2(fmod(leafNo,4.),floor(leafNo/4.));
float2 paperUV=float2(page.x,advance-step(1.,advance));
float2 st=(at+clamp(paperUV,.006,.994))*float2(.25,.1640625);
float3 letters=Texture2DSampleBias(PaperRoll,PaperRollSampler,st,-.47).rgb;
float2 rim=min(page,1.-page);
float contact=1.-smoothstep(.0,.034,rim.y);
float4 grain=Texture2DSample(Grain,GrainSampler,TUV*float2(6.7,4.38));
float4 salt=Texture2DSample(Grain,GrainSampler,TUV*.51+.33);
float scratch=smoothstep(.71,.81,grain.r*.7+salt.g*.3);
float3 shell=Tone*(.89+.19*grain.g+.11*salt.g)+scratch*Finish.x*.15;
float3 printDye=letters*(1.-.39*contact)*(.957+grain.b*.045);
// A moving brass finger rests under the chosen half on the two-name form.
float2 tick=abs(page-float2(.5+sign(Select)*.237,.916));
float pointer=(1.-smoothstep(.0,.004,max(tick.x-.194,tick.y-.008)))*abs(Select);
printDye=lerp(printDye,float3(.42,.163,.044),pointer);
Metal=lerp(Finish.x,pointer,face);
Rough=lerp(clamp(Weave+.065*(grain.b-.5),.18,.88),.69+.057*salt.b-.34*pointer,face);
Spec=lerp(.38,.21,face);
Cavity=1.-.24*contact*face;
Nrm=normalize(float3((grain.rg-.5)*lerp(.132,.022,face),1));
return lerp(shell,printDye,face);
