// The facial dye and the relief share a padded atlas. Neighbour samples use
// the same derivatives so seams do not choose a different mip on a turn.
float3 pigment=Texture2DSample(Dye,DyeSampler,Seat).rgb;
float2 stepUV=float2(1./2048.,0.);
float3 x=Texture2DSample(Dye,DyeSampler,Seat+stepUV.xy).rgb;
float3 y=Texture2DSample(Dye,DyeSampler,Seat+stepUV.yx).rgb;
float3 lum=float3(.2126,.7152,.0722);
float value=dot(lum,pigment);
float2 grain=float2(value-dot(lum,x),value-dot(lum,y));
float band=floor(Loom.y+.5);
float skin=1.-step(.5,band),eye=1.-step(.5,abs(band-5.));
// Hard fittings include brass studs and a fired turquoise cuff weight.
float metal=(1.-step(.5,abs(band-4.)))*step(Body.b,Body.r);
float twill=1.-step(.5,abs(band-2.));
float rope=step(6.5,band);
float wax=twill*step(.5,Seat.y)*step(Seat.x,.5);
float damp=saturate(Wet)*wax*smoothstep(.72,.93,Seat.y);
// Keep pigment in the iris on a smooth cornea. The rest of the wet
// highlights have to come from the actual apertures or a passing lamp.
float strength=(1.-eye)*(.25+.68*twill+.36*rope-.11*skin);
Nrm=normalize(float3(clamp(grain*strength,-.27,.27),1.));
Rough=clamp(Loom.x+(1.-eye)*(.7-value)*.09-damp*.23,.13,.9);
Spec=lerp(.36,.51,eye)+.11*damp;
Metal=metal*.72;
return saturate(Body*pigment*(1.-damp*.28));
