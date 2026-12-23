// One grazing reflection on each meniscus, a second moving down the
// green run. The swinging cup displaces the middle of its own pond.
float3 p=Point*.01-Station;
float2 plane=float2(-.92718385*p.x-.37460659*p.y,.37460659*p.x-.92718385*p.y);
float jet=step(.89,Tag),jar=1.-step(.68,Tag);
float r=length(Seat);
float2 flow=float2(plane.x+plane.y*.7,p.z+.060*plane.y);
float2 st=lerp(Seat,flow,jet);
float4 grain=Texture2DSample(Pores,PoresSampler,st*4.12+float2(Clock*.14,Clock*.21));
float4 fine=Texture2DSample(Pores,PoresSampler,st*float2(11.62,3.7)+float2(-Clock*.073,Clock*(.19+jet*2.82)));
float lap=sin(146.*r-Clock*25.8+fine.g*.54)*exp(-10.*r);
float echo=sin(81.*r-Clock*11.4)*exp(-4.2*r);
float stir=saturate(Strike);
float2 rise=(Seat/max(.001,r))*(.36*lap+.082*echo)*stir;
float2 bump=lerp(rise+(grain.gr-.5)*(.022+.081*stir),float2(.18,.37)*(fine.gb-.5)+.19*(grain.br-.5),jet);
// Under the fall the sump is never a tidy set of rings. The walls send
// the lap back across itself, and air dragged down comes up around it.
float sump=(1.-jet)*(1.-jar);
float2 chop=Texture2DSample(Pores,PoresSampler,Seat*7.3+grain.rg*.09+float2(Clock*.37,-Clock*.29)).rg-.5;
bump+=sump*stir*exp(-4.6*r)*.58*chop;
float bubble=Texture2DSample(Pores,PoresSampler,Seat*19.+chop*.07-(Seat/max(.004,r))*Clock*.21).b;
float froth=sump*stir*saturate(exp(-31.*r)*1.15+exp(-13.*r)*smoothstep(.50,.71,bubble));
Nrm=normalize(float3(bump,1.));
Rough=.056+.05*fine.g+.04*jet+.34*froth;
Spec=.263;
// Radial clearance follows the turned profile where it cuts z=1.032.
// Once the rim has passed under, the reflection closes over it.
float lip=.091+.212*saturate(Sink);
float radius=lip<.133?lerp(.165,.177,saturate((lip-.09)/.043)):lerp(.177,.18,saturate((lip-.133)/.024));
Cover=1.-jar*(1.-step(.161,lip))*(1.-step(radius-.0035,r));
float3 deep=lerp(float3(.018,.048,.045),float3(.047,.074,.057),grain.g);
float whitening=jet*(.21+.62*smoothstep(.55,.91,fine.g+.18*grain.b))+(1.-jet)*stir*exp(-37.*r)*(.26+.6*fine.r);
return lerp(lerp(deep,float3(.36,.43,.365),saturate(whitening)),float3(.63,.68,.65),.86*froth);
