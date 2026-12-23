// Clear water. What shows is the stone behind it, bent and darkened, the
// lamps on its skin, and air where it has been struck. No body colour.
// Seat: metres run, metres across. Film: bead phase, margin (1 middle, 0 the
// contact line, -1 the end of the damp). Churn: where the run is beaten.
float pace=lerp(1.,.74,step(.5,Side));
float across=Seat.y,along=-Seat.x;
float bead=step(.0001,Film.x);
float3 p=Point*.01-Station;
float2 plane=float2(-.92718385*p.x-.37460659*p.y,.37460659*p.x-.92718385*p.y);
float4 cord=Texture2DSample(Pores,PoresSampler,float2(across*9.3,along*1.12+Clock*1.31*pace));
float4 skein=Texture2DSample(Pores,PoresSampler,float2(across*21.7,along*2.85+Clock*2.64*pace)+cord.rg*.031);
float4 still=Texture2DSample(Pores,PoresSampler,plane*5.3+p.z*2.1);
float3 axis=Parameters.TangentToWorld[2];
float lying=smoothstep(.55,.88,axis.z)*(1.-bead);
// Red marks water carried by stone, over the lips as well as on the flat.
float bed=saturate(Bed.r)*(1.-bead);
// The edge of a sheet is never a line. Let it wander, and open holes where
// the fall has thinned out.
float ragged=.62*(cord.g-.5)+.38*(skein.b-.5);
float water=max(bead,smoothstep(-.03,.16,Film.y+.55*ragged));
float damp=bed*smoothstep(-1.02,-.12,Film.y+.62*(still.g-.5)+.24*(still.b-.5));
float churn=saturate(Churn);
float lace=Texture2DSample(Pores,PoresSampler,plane*31.+float2(Clock*.9,cord.r*.3)).g;
float air=water*saturate(churn*smoothstep(.47,.74,.36*skein.g+.27*cord.b+.37*lace+.10*churn));
air=max(air,bead*.22);
// Capillary rings stand upstream of the thick water round the impact.
float2 out2=float2(105.936-plane.x,across);
float reach=length(out2);
float rings=lying*(1.-step(.5,Side))*step(1.40,p.z)*exp(-31.*reach);
float ring=rings*sin(390.*reach-Clock*34.+2.6*cord.g);
// X runs with the water, Y across it. Cords are long, so they tilt Y most.
float2 lean=float2(.20*(cord.r-.5)+.26*(skein.b-.5),.74*(cord.g-.5)+.52*(skein.r-.5));
lean=lean*water*(1.-.55*lying)+.5*ring*out2/max(.002,reach)+.5*air*(skein.rg-.5);
Nrm=normalize(float3(lean,1.));
float3 bent=normalize(mul(Nrm,Parameters.TangentToWorld));
float facing=saturate(abs(dot(bent,normalize(Parameters.CameraVector))));
float rim=pow(1.-facing,1.9)*(1.-lying)*(1.-.6*bed)*water;
// Wet stone is darker than dry stone; clear water over it hardly is.
float3 soak=lerp(float3(1.,1.,1.),float3(.77,.755,.735),damp);
float3 clear=lerp(float3(.955,.98,.972),float3(.36,.44,.43),rim);
Transmit=lerp(clear*soak,float3(.76,.79,.785),.7*air);
Coverage=saturate(max(water,.55*damp));
float glint=smoothstep(.55,.78,.6*skein.r+.4*cord.g)*(1.-lying)*water;
Alpha=saturate(.012+.50*air+.26*rim+.30*glint);
Rough=lerp(.19,.045,water)+.24*air;
Spec=.255;
Parallax=mul(bent-axis,(float3x3)View.TranslatedWorldToView).xy*float2(.016,-.016)*water*(1.-.8*lying)*(1.-air);
return lerp(float3(.42,.47,.46),float3(.66,.69,.68),saturate(air+.8*glint));
