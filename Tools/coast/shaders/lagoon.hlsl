// Foam follows wave height and a wind-advected, breaking cap. The exposed lip drains,
// leaving a thin specular film on the actual sand (M_Calcite uses the same phase).
float2 s0 = xy*float2(.21,.32)+Clock*float2(.012,-.094);
float2 s1 = mul(float2x2(.75,.661,-.661,.75),xy)*.42+Clock*float2(.054,-.082);
float4 a = Texture2DSample(Chop,ChopSampler,s0);
float4 b = Texture2DSample(Chop,ChopSampler,s1+.034*a.xy);
float4 detail = Texture2DSample(Chop,ChopSampler,.99*xy+float2(-.031,-.109)*Clock);
float4 slow = Texture2DSample(Chop,ChopSampler,.036*xy+float2(.003,-.012)*Clock);
float2 grad = factor*(float2(.39,1.48)*.019*cos(waveU)+float2(-.88,2.71)*.010*cos(waveV)+float2(1.88,3.65)*.006*cos(waveW)+float2(-.153,.689)*.026*cos(waveF));
// Resolve slope on a length comparable with a small wind ripple, not one
// quantized texel. At eye height this catches streaks on the advancing face.
float boreL=Texture2DSampleLevel(Swash,SwashSampler,swashUV-float2(.0046,0.),0.).r;
float boreR=Texture2DSampleLevel(Swash,SwashSampler,swashUV+float2(.0046,0.),0.).r;
float face=clamp((boreR-boreL)*(.64/.1104),-.425,.15);
float fold=.104*cos(xy.x*.163)+.113*cos(xy.x*.39)+.067*cos(.048*xy.x)-.020*sin(.071*xy.x)+.072*sin(.018*xy.x)+.00038*xy.x;
float bend=runnel*(.46*cos(4.13*xy.x+.55*sin(2.07*xy.x)+.84*Clock)+.38*cos(8.7*xy.x+.38*Clock+.62*cos(.73*Clock+3.1*xy.x)));
grad=lerp(grad,grad*.172+float2(-fold+.067-.093*cos(.392*xy.x)-.68*bend,1.)*face,swashGain);
[branch] if(channelWeight>.0001)
{
    // Sample the surface on *both* axes. Normals and illumination must
    // turn with the flow, not keep reflecting a straight cross section.
    float2 dp=float2(.086,0.);
    float2 rise;
    rise.x=tideChart.At(Channels,ChannelsSampler,xy+dp,Clock).r-tideChart.At(Channels,ChannelsSampler,xy-dp,Clock).r;
    rise.y=tideChart.At(Channels,ChannelsSampler,xy+dp.yx,Clock).r-tideChart.At(Channels,ChannelsSampler,xy-dp.yx,Clock).r;
    float2 slope2=clamp(rise/.172,-.46,.46);
    grad=lerp(grad,slope2,channelWeight*.93);
    face=lerp(face,slope2.y,channelWeight);
}
float2 waveSlope = (a.xy-.5)*.49+mul(float2x2(.75,-.661,.661,.75),b.xy-.5)*.32+(detail.xy-.5)*.14;
float pixelWave=80.*max(length(ddx(windXY)),length(ddy(windXY)));
float slopeLOD=clamp(log2(max(.01,pixelWave))-.39,0.,2.85);
float2 sA=Texture2DSampleLevel(Blades,BladesSampler,tile0+capillaryUV,slopeLOD).rg;
float2 sB=Texture2DSampleLevel(Blades,BladesSampler,tile1+capillaryUV,slopeLOD).rg;
float2 spectralSlope=(lerp(sA,sB,frameWeight)-.5)*.76;
// @crossingTrain
float sheltered=smoothstep(.04,.77,slow.b+.18*sin(.26*xy.x-.41*xy.y+.39*Clock));
// Across-wind chop diffracts inshore. Resolve its cross-slope separately
// instead of allowing the longer swash component to dictate every crest.
// A gust leaves irregular, quieter patches behind it. The shortest
// capillaries settle first; don't damp the advancing wave, the step
// solution, the long group or the breaking reef to get clear shallows.
float lightAir=smoothstep(-.46,.53,-windShear+.53*(slow.g-.5)+.22*veer);
float glassPatch=lightAir*smoothstep(1.37,3.54,-edge)*(1.-smoothstep(13.,33.,-edge));
float2 seaState=1.07*spectralSlope*(1.-.225*glassPatch)+.577*swellSlope*(1.-.16*glassPatch)+.236*waveSlope;
float2 diffusor=float2(-swellSlope.y+.37*spectralSlope.x,.48*swellSlope.x);
seaState+=diffusor*tradeOpening*(.69+.33*sheltered);
// Exchange slope energy in narrow groups. Flat pools remain between
// them; the advancing rim, ankle fans and distant reef keep their shape.
seaState=seaState*sqrt(max(.28,1.-.56*bankMix*bankMix))+bankSlope*(1.17*bankMix);
waveSlope=lerp(waveSlope,seaState*(.80+.42*sheltered),Dispersion*(1.-smoothstep(18.,52.,pixelWave)));
float sandbar=smoothstep(.15,.83,slow.w+.14*(a.b-.5));
grad+=waveSlope*(.32+.55*waveWeight+.19*farSea)*lerp(.55,1.18,sandbar)+.125*(slow.rg-.5);
grad+=breaker*float2(.21,1.)*shoreSet*1.35*(.527+1.04*breakingSet)*(.23+.77*lipEnergy)*cos(crestPhase)*pow(saturate(.5+.5*sin(crestPhase)),3.);
grad+=float2(swellSlopeX,swellSlopeY)+stepSlope;
// Analytic slope of the raised lobe in the shared vertex profile.
float rollerPitch=1.428*rollerWeight*crestLobe*crestRoll*crestRoll*cos(rollerRun)*(.72+.28*shoreSet);
grad+=rollerPitch*float2(.071+.221*cos(.16*xy.x+.19*Clock)-.070*cos(.362*xy.x+.233*Clock),.591);
grad+=packetSlope;
// Subpixel wind ripples otherwise vanish when looking almost along the sea.
// The unresolved long crests are still wider than the fine-wave footprint.
grad+=float2(.58*packetSlope.x,.26*packetSlope.y)*(.63+.52*sandbar);
// Store four independent world-space landings, not one endlessly following
// the camera. Primary pressure ring and short capillary tail hit the same fan.
float4 survey=Texture2DSample(Drift,DriftSampler,clamp(chart,.002,.998))*localArea;
float3 contacts[4]={Ripple,RippleB,RippleC,RippleD};
float active=0.;
[unroll] for(int stepIndex=0;stepIndex<4;stepIndex++)
{
    float2 hitXY=xy-contacts[stepIndex].xy;
    float age=clamp(Clock-contacts[stepIndex].z,0.,10.);
    float radius=length(hitXY);
    float ring=radius-.83*age-.033;
    float secondRing=radius-.57*age+.034;
    float Wake=(1.-smoothstep(.05,1.38,age))*smoothstep(.0,.053,age);
    float first=exp(-ring*ring*39.),second=exp(-secondRing*secondRing*75.);
    grad+=hitXY/max(.02,radius)*Wake*(sin(ring*51.)*first*.152+.072*sin(secondRing*83.)*second);
    active+=Wake*(.87*first+.35*second);
}
active=saturate(active);
float2 drift=float2(.012*Clock,-.51*waveZ-.018*Clock);
// Transport the cell pattern with the flow. Two time windows take turns
// resetting offshore so a reversing current cannot stretch pores indefinitely.
float ageA=frac(Clock*.66+xy.x*.029),ageB=frac(ageA+.5);
float2 transfer=float2(.061*swashSpeed,-.82*swashSpeed)*swashGain;
transfer=lerp(transfer,-tideField.gb*float2(.85,.96),channelWeight);
float phaseWeight=abs(2.*ageA-1.);
float4 cells = Texture2DSample(Films,FilmsSampler,xy*float2(.72,.86)+drift+.04*b.xy);
float2 cellUV=xy*float2(.72,.86)+.42*drift+.04*b.xy;
float4 spunA=Texture2DSample(Films,FilmsSampler,cellUV+transfer*(ageA-.5));
float4 spunB=Texture2DSample(Films,FilmsSampler,cellUV+transfer*(ageB-.5));
cells=lerp(cells,lerp(spunA,spunB,phaseWeight),swashGain);
float4 torn = Texture2DSample(Films,FilmsSampler,xy*float2(.14,.41)-float2(.018,.056)*Clock+.052*cells.ra);
float4 pin = Texture2DSample(Films,FilmsSampler,xy*1.94+drift*1.72+.013*a.rg);
float depth = waveZ-.083*edge-.007*sin(1.92*xy.x-.41*xy.y)*sin(2.23*xy.y+.24*xy.x)-.004*cos(3.55*xy.x+1.33*xy.y)*sin(3.7*xy.y);
float rim = 1.-smoothstep(.001,.043+.033*torn.r,abs(depth+.012-.026*cells.r));
float seam = (1.-smoothstep(.002,.012,abs(depth-.006-.007*(pin.r-.5))))*smoothstep(.13,.75,torn.r);
float bubbles = saturate(.53*cells.r+.42*cells.b-.39*cells.g+.21*cells.a+.16*pin.r-.11*pin.g);
float lace = saturate((bubbles+torn.r*.42-.47)*3.3);
float residue=(1.-smoothstep(.032,.16,depth))*smoothstep(.54,.72,cells.r*.6+.4*torn.r)*(.21+.7*cells.b+.13*pin.b);
float ribbon=1.-smoothstep(.001,.036,abs(depth-.049-.028*torn.g-.031*torn.r));
float pore=smoothstep(.22,.74,.38*cells.g+.81*torn.b+.39*pin.b);
float shoreContact=smoothstep(.04,.40,survey.g)*(1.-smoothstep(.55,.95,survey.g));
float surge=smoothstep(-.46,.75,cos(phase)+.39*torn.r);
float eddy=shoreContact*(.21+.62*surge)*smoothstep(.35,.76,cells.r+.27*torn.r-.15*cells.g+.34*pore);
float edgeFoam=saturate(rim*lace*(.57+.32*cos(phase))+.38*seam+residue*.88+eddy+.67*ribbon*pore*surge);
float upflow=smoothstep(-.14,.42,swashSpeed);
float structure=saturate(.17+.85*lace+.38*pore+.35*pin.b-.39*pin.g);
// Occluded facets sit in the darker underside of a curling wave. Break
// the film here first, scattering isolated bubbles ahead of the white crest.
float loss=saturate(.33+.79*torn.r+.34*cells.r-.58*cells.g+.39*pin.b);
structure*=lerp(1.,loss,Dispersion);
float frothShade=.56+.44*smoothstep(-.11,.16,spectralSlope.y);
float breaking=smoothstep(.04,.44,bore.b)*(.64+.46*structure);
float upwash=1.-smoothstep(.004,.033+.028*torn.g,abs(depth-.010-.018*(cells.r-.5)));
float churn=upwash*(.082+.84*upflow)*structure+.42*seam+.39*ribbon*pore*upflow;
float floaters=residue*(.24+.52*upflow)+.67*eddy;
edgeFoam=lerp(edgeFoam,saturate(breaking*structure+churn+floaters),swashGain);
edgeFoam*=lerp(1.,frothShade*smoothstep(-.003,.009,depth),swashGain*Dispersion);
// Below two centimetres the sheet loses its smooth air/water interface to
// entrained sand and capillary wavelets. Break up both the specular edge
// and the flat Fresnel band on the leading slope. Never paint the beach.
float liftFilm=swashGain*(1.-smoothstep(.006,.026+.018*torn.g,depth));
float fringe=liftFilm*saturate(.31+.82*upflow+.29*breaking);
float fizzes=saturate(.23+.82*pin.b+.47*pin.a+.38*torn.r-.64*pin.g-.13*cells.g);
// A depth-averaged bore is a shock, not a perfect sloping mirror. Near
// breaking, the aerated roller reflects a wide distribution of normals.
float tumbling=swashGain*smoothstep(.096,.23,-face)*smoothstep(.068,.27,bore.b)*(1.-smoothstep(.034,.12,depth));
grad=lerp(grad,grad*.21+.69*spectralSlope+.27*(pin.ra-.5),tumbling);
edgeFoam=saturate(edgeFoam+.36*fringe*fizzes+tumbling*(.17+.46*fizzes+.19*pore));
// Drainage opens clear cells in the roller and leaves short-lived webs
// behind it. Advect the sheet with the signed water velocity rather than
// sliding it at a constant speed. Stagger two windows to hide the resets.
float2 shearUV=xy*float2(.61,.79)+float2(.012,-.016)*Clock;
shearUV+=float2(.014*(a.r-.5),.034*(a.g-.5))+.021*(torn.ra-.5);
float2 carry=transfer*float2(.97,.79);
float4 raft1=Texture2DSample(Rafts,RaftsSampler,shearUV+carry*(ageA-.5));
float4 raft2=Texture2DSample(Rafts,RaftsSampler,shearUV+carry*(ageB-.5)+float2(.372,.167));
float4 raft=lerp(raft1,raft2,phaseWeight);
float strands=max(raft.r,.79*raft.g)+.22*pin.b-.13*pin.g;
float floc=smoothstep(.22,.80,.62*raft.b+.44*raft.a+.34*(torn.r-.5));
float frothMass=saturate(.77*breaking+.59*churn+.51*eddy+.47*tumbling);
// Flattening an entire breaking patch to one opaque cap makes a white
// strip. Let a web hydrate along its edges and then drain into small knots.
// A slower pattern separates rafts even where flow accelerates too fast to
// keep the fine bubble walls resolved at grazing incidence.
float4 washout=Texture2DSample(Rafts,RaftsSampler,shearUV*.71+.036*float2(-Clock,.43*Clock)+.022*torn.gb);
float vent=smoothstep(.251,.67,.73*washout.b+.27*washout.a+.19*(pin.b-.5));
float net=smoothstep(.49,.89,strands+.39*floc+.30*frothMass-.07*washout.g);
float ravel=.058+.84*net*lerp(.41,1.,vent)+.29*floc*(1.-.5*raft.a);
// Sample the profile a third of a second earlier at the upstream point.
// Foam has a wake: do not clear every cell as the crest starts to recede.
float2 wakeUV=swashUV-float2(swashSpeed*.024,.35/24.);
wakeUV.x=clamp(wakeUV.x,.002,.998);
float linger=Texture2DSampleLevel(Swash,SwashSampler,wakeUV,0.).b;
[branch] if(channelWeight>.0001)
{
    float4 upstream=tideChart.At(Channels,ChannelsSampler,xy-tideField.gb*.31,Clock-.35);
    linger=lerp(linger,upstream.a,channelWeight);
}
float residualRaft=smoothstep(.013,.23,max(bore.b,.72*linger))*(.084+.67*floc)*net*(.46+.54*vent);
float localSuds=saturate(edgeFoam*ravel+.37*residualRaft+.26*upwash*net*floc*(.44+.56*vent));
// Convergent jets and the return flow at the rocks shear the aerated film.
// Give the bubbles a finite wake without a continuous contour round the rock.
float eddyTrail=channelWeight*smoothstep(.045,.41,.69*tideField.a+.48*linger);
eddyTrail*=saturate(.19+.86*shoreContact+.61*abs(tideField.g)+.37*abs(tideField.b));
localSuds=saturate(localSuds+eddyTrail*(.066+.51*net+.31*floc)*(.36+.71*fizzes));
// @foamFlow
float isForeshore=swashGain*(1.-smoothstep(.15,.43,depth));
edgeFoam=AirCap*lerp(edgeFoam,localSuds*smoothstep(-.005,.008,depth),isForeshore);
// Rims tip into the sun but dissipate on submerged faces. Their short
// contact shadow attenuates only the bed, never the reflected sky.
grad+=float2(raft.r-.24,raft.g-.36)*(.103*isForeshore*edgeFoam);
grad+=fringe*(.109*(pin.ba-.5)+.086*float2(cells.g-.5,torn.r-.5));
// Only the actively disturbed side of a rock churns in the return flow.
grad+=wetWall*AirCap*isForeshore*(.083*toeNormal+.11*(pin.rg-.5));
// Centimetre-scale capillary faces on the draining bore. The longest
// crests advect with the current. Their cross-section is steeper on the
// pressure side; leave the small still basins between broken wavelets.
float runway=smoothstep(.001,.017,depth)*(1.-smoothstep(.082,.201,depth));
float current=saturate(abs(tideField.b)*.84+length(tideField.gb)*.37+.49*churn);
float foldEnergy=runway*isForeshore*(.23+.77*current)*(.28+.72*lightAir);
float2 chopFace=1.53*spectralSlope+.66*swellSlope+.202*(detail.rg-.5);
float steep=smoothstep(.013,.109,abs(chopFace.y)+abs(chopFace.x)*.33);
grad+=chopFace*foldEnergy*(.85+1.12*steep)*(1.-.81*edgeFoam);
Nrm=normalize(float3(-grad,1.));
float cap = smoothstep(.08,.54,cusp+.28*(slow.w-.5));
float channels=.5+.24*sin(.039*xy.x+.5)+.19*sin(.091*xy.x+.1*Clock)+.07*sin(.46*xy.x-.31*Clock);
float brokenWave=smoothstep(.34,.74,shoreSet+.27*(a.b-.5))*smoothstep(.119,.42,channels);
float wake=exp(-.009*(front-8.)*(front-8.))*.32*smoothstep(.4,.64,slow.w);
// Incoming sets meet the irregular reef at different instants. A crest
// can fold only on the shoaling side. Its own derivative drives steepness;
// an older foam patch remains offset inshore of the next breaking segment.
float steepness=(.13+.34*shoreSet)*breaker*1.182*pow(saturate(.5+.5*sin(crestPhase)),3.)*abs(cos(crestPhase));
float crossPhase=xy.x*.498+front*.135-Clock*.894+.67*veer;
float packetGroup=.5+.24*sin(.317*xy.x+.153*front-.52*Clock)+.21*cos(crossPhase)+.08*sin(xy.x*1.19-Clock*.54);
float rapid=smoothstep(.016,.117,steepness+.028*veer);
float sectionLive=smoothstep(.267,.61,packetGroup+.19*rapid);
float surf = saturate(smoothstep(.16,.76,breaker)*cap*brokenWave*sectionLive*(.28+1.64*rapid)+wake*brokenWave*sectionLive*.73);
// Third and fifth crests do not all roll over at the same place. Keep
// isolated, broken-out shoaling faces between larger surges.
float ledgeCurl=smoothstep(.17,.61,breaker)*smoothstep(.59,.82,packetGroup)*rapid;
float whiteFingers=rapid*breaker*smoothstep(.19,.62,cap)*smoothstep(.48,.84,openingReef);
surf=saturate(surf*(.11+1.27*breakingSet)+.87*ledgeCurl*smoothstep(.08,.84,cusp)*breakingSet+.87*whiteFingers);
// The outer shoulder of a passing packet leaves isolated, off-axis flecks.
// Weight by actual crest height and slope; no screen-space horizon mask.
float shoulder=smoothstep(.212,.396,swellPacket)*smoothstep(-.012,.011,-swellSlopeY);
float outerFroth=shoulder*smoothstep(-.29,.94,sin(xy.x*.18-xy.y*.076-.27*Clock)+.38*veer);
surf=saturate(surf*lipEnergy+.086*outerFroth);
// The rear film is dimmer and disintegrates into short transverse rafts.
// The channel interruptions and oblique roll move at separate speeds.
float decohere=smoothstep(.21,.76,.49+.21*sin(.217*xy.x-.38*Clock+.093*front)+.23*cos(.413*xy.x+.22*Clock-.18*front)+.16*veer);
float afterWash=leftBehind*decohere*smoothstep(.18,.58,slow.b+.24*(b.b-.5));
float rollingCap=smoothstep(.146,.87,curlingMass)*(.36+.64*sectionLive);
// A fan of draining foam is broken up by the cross-current, not a row of
// uniform solid white strokes. Leave the low troughs blue between openings.
float brash=smoothstep(.24,.76,.53+.26*sin(1.02*xy.x+.43*front-.91*Clock)+.21*cos(.676*xy.x+.604*Clock-.821*front)+.15*veer);
surf*=1.-.61*breaker*(1.-openRidge)*brash;
surf=saturate(surf+(.784*rollingCap+.215*afterWash)*(1.-surf)*(.43+.57*brash));
// Backwash through the reef cuts small gaps across otherwise broad patches.
// Their transverse spacing is set in metres. Advect an uneven return stream
// more slowly than the roller and leave its tall, overturning tip intact.
float gapPosition=xy.x+.072*front+.29*veer+.49*sin(.369*xy.x-.264*Clock);
float backRip=.49+.238*cos(1.86*gapPosition+.82*Clock)+.246*sin(.841*gapPosition-.417*Clock+.41*veer);
float splitAir=smoothstep(.636,.831,backRip)*smoothstep(.067,.51,breaker);
surf*=1.-.917*splitAir*(1.-.54*smoothstep(.39,.922,curlingMass));
// Collapse the weak veil between peaks into the breaking tips. Behind
// the rollover there are deeper blue openings, with occasional bright
// rafts on the shoulder. Keep the total capped by local bubbly coverage.
float plunging=smoothstep(.12,.79,curlingMass+.33*rollingCap+.19*cap);
float plumeLobe=smoothstep(.14,.66,surf+.15*plunging);
float spillContrast=lerp(.635,1.197,plumeLobe);
surf=saturate(surf*lerp(1.,spillContrast,smoothstep(.062,.36,breaker)));
float4 shoeSpindrift=Texture2DSample(Rafts,RaftsSampler,xy*float2(1.11,1.43)+.019*Clock+.015*pin.rg);
float aerated=AirCap*saturate(airAtShoe)*saturate(.21+.46*pin.b+.70*shoeSpindrift.r+.39*shoeSpindrift.g-.34*shoeSpindrift.a);
float foam=saturate(edgeFoam*(1.-.49*toeShade)+surf*1.44+active*(.23*cells.b+.093*pore)+aerated);
// Broken crests catch direct western light. Represent multiple scattering in
// the thin aerated cap over the reef only, never on a camera-dependent strip.
float bubblesLit=lerp(384.,1470.,channelWeight*isForeshore)*edgeFoam*edgeFoam;
// Stack bright spray chiefly at the overturn. A spent raft is thin and
// loses scattering path length quickly, even in the same direct light.
float crestPath=lerp(.845,1.216,smoothstep(.183,.77,surf+.29*plunging));
Glow=SolarGain*float3(1.,.959,.86)*(24600.*surf*crestPath+bubblesLit);
Glow+=SolarGain*AirCap*rimCast*edgeFoam*float3(1680.,1540.,1350.);
Glow+=SolarGain*aerated*aerated*float3(1570.,1590.,1540.);
float sandplume=exp(-pow(abs((xy.x+185.+23.*sin(-.035*edge))*.015),2.))*smoothstep(-2.,60.,-front);
float pool=smoothstep(1.87,15.,-edge+1.24*slow.z-.60+.95*survey.b);
float clear=1.-farSea;
// SLW's coefficients use the engine's centimetres. Start with short warm
// paths over calcite and let the growing light path carry the hue offshore.
// Separate the short path through water over carbonate sand from the
// long diagonal path into the blue basin. Suspended grains in the mixing
// zone scatter the blue-green end more than water over the high bank.
float crossing=smoothstep(.233,.532,depth)*(1.-smoothstep(13.,28.,-edge));
float3 nearScatter=lerp(float3(.000093,.000347,.000357),float3(.000125,.001483,.00155),pool);
nearScatter*=lerp(float3(1.,1.,1.),float3(.72,1.48,1.27),crossing);
float3 nearAbsorb=lerp(float3(.00754,.00123,.00076),float3(.00452,.00079,.00056),pool);
nearAbsorb*=lerp(float3(1.,1.,1.),float3(1.65,.907,.995),crossing);
nearScatter*=lerp(float3(1.,1.,1.),float3(.67,.793,.731),survey.b);
// Clear settled water over a sheltered bed. Aeration and bed disturbance
// keep the thin swash scattering; long optical paths offshore retain the
// coloured volume and suspended sediment. Do not change the surface alpha.
float suspended=saturate(.91*churn+.41*abs(swashSpeed)*swashGain+.52*edgeFoam+.36*airAtShoe);
float settling=(1.-suspended)*smoothstep(.115,.224,depth)*(1.-smoothstep(.62,1.14,depth))*(1.-smoothstep(8.,14.,-edge));
nearScatter*=lerp(float3(1.,1.,1.),float3(.691,.782,.837),settling*(.74+.26*lightAir));
Scatter=lerp(float3(.000008,.000113,.000812),nearScatter,clear)*(.84+.32*slow.z)+sandplume*float3(.00054,.00118,.0012);
Absorb=lerp(float3(.0081,.0032,.001315),nearAbsorb,clear);
Phase=.065;
Bottom=float3(.98,.998,1.)*(1.-.061*toeShade);
Rough=lerp(lerp(.092,.166,smoothstep(14.,180.,-edge))+.215*farSea+.024*(b.w-.5)+.076*shoreContact,.46,foam);
Rough+=tradeOpening*(1.-foam)*lerp(-.016,.031,smoothstep(7.,46.,-edge));
Rough=lerp(Rough,.316+.091*pore,max(liftFilm*.72,tumbling));
Spec=lerp(.251-.085*farSea,.31,foam);
// The submerged stone lip is not milky spray. Between successive
// groups, its strongly absorbing water is visible in the trough.
float drownedLip=smoothstep(.07,.84,breaker)*(1.-breakingSet*lipEnergy)*(1.-foam);
Alpha=lerp(.004+.308*farSea+.29*drownedLip,.99,foam);
// Snell refraction to the local sloping bed. A constant screen displacement
// would sample deep water even below a few cm of swash. The camera's world
// ray and the refracted ray intersect the same local water plane. SLW still
// resolves the underlying scene depth, occlusion and attenuation at that UV.
float3 surfaceHit=float3(xy,waveZ)-Observer*.01;
float3 inRay=normalize(surfaceHit);
float3 through=refract(inRay,Nrm,1./1.333);
float meanSlope=.083*(through.y-fold*through.x);
float travel=clamp(depth/max(.27,meanSlope-through.z),0.,1.95);
// At grazing angles a point well offshore can land on an exposed sill
// when projected back into the camera. Test the line from this water
// fragment to the returning ray's water-plane intercept in the *surveyed*
// coordinates of the actual transformed rocks. Shorten the column before
// projection instead of dragging the air-side silhouette into the lagoon.
float3 testHit=surfaceHit+travel*through;
float2 planeSample=testHit.xy*(surfaceHit.z/min(-.015,testHit.z));
float2 footprint=(planeSample-surfaceHit.xy)/float2(128.,64.);
float ridge=survey.g;
[branch] if(localArea>.001 && travel>.015 && -edge<21.)
{
    [unroll] for(int ix=1;ix<=5;++ix)
    {
        float2 probe=chart+footprint*(float(ix)*.2);
        float ledge=Texture2DSampleLevel(Drift,DriftSampler,clamp(probe,.002,.998),1.25).g;
        ridge=max(ridge,ledge);
    }
}
float occlusion=smoothstep(.058,.49,ridge)*localArea;
travel*=1.-occlusion*.995;
float3 bedHit=surfaceHit+travel*through;
// SLW estimates the incoming segment from the *view* depth. The solar
// path refracts independently, so the bottom under a low sun stays cool.
// The engine fades this term out as the film thins. Keep the true bed
// texture (including rocks and the projected caustic), not a paint layer.
float sinWater=cos(Incidence)/1.333;
float extraSolar=max(0.,depth)*(rsqrt(max(.05,1.-sinWater*sinWater))-1.);
Bottom*=exp(-min(.58,extraSolar)*lerp(float3(1.24,.355,.215),float3(1.56,.337,.211),crossing)*clear);
Bottom*=1.-.24*isForeshore*frothMass*(1.-net)*AirCap;
float2 solarDestination=xy+travel*through.xy;
float solarDepth=depth;
float solarSlope=sinWater*rsqrt(max(.05,1.-sinWater*sinWater));
// @solarBundle
// At shallow depths the volume term fades out within 50 cm of the bed.
// A small residual belongs here, for submerged cloth and stones as well.
Bottom*=1.+(BeamDensity-1.)*saturate(.17*SolarGain)*(1.-foam)*(1.-occlusion)*float3(1.,.945,.84);

float3 surfV=TransformWorldVectorToView(surfaceHit);
float3 bedV=TransformWorldVectorToView(bedHit);
// SLW samples a refracted depth but reconstructs the light path with the
// original screen coordinate. At grazing angles that coordinate lies well
// above the receiver. Restore the missing water segment in centimetres,
// bounded by the local bed and leaving the sky reflection untouched.
float visibleColumn=max(0.,bedV.z-surfV.z);
float verticalSpan=visibleColumn*max(0.,-inRay.z)*length(surfV)/max(.01,surfV.z);
float lostPath=max(0.,min(depth,1.15)-verticalSpan)+max(0.,travel-visibleColumn);
float shallowGlass=clear*smoothstep(.02,.14,depth)*(1.-smoothstep(8.,19.,-edge))*(1.-occlusion);
Bottom*=exp(-100.*Absorb*min(.85,lostPath)*shallowGlass*BendRay);
float2 projected=bedV.xy/max(.06,bedV.z)-surfV.xy/max(.06,surfV.z);
// Undo the resolution-dependent strength of UE 5.9's 2D distortion input.
// Field-of-view correction, aspect and Y flip are applied by the engine.
float2 unscaled=ResolvedView.ViewSizeAndInvSize.xy/max(.01,ResolvedView.ViewResolutionFraction);
float2 rays=.5*projected/(.00023*4.*unscaled);
float visible=smoothstep(.011,.09,-inRay.z)*(1.-smoothstep(8.,21.,-edge));
// The undistorted scene only exists inside the current viewport. Limit
// the outgoing ray before UE clamps the sample to an edge texel. Fade
// by projected travel (not a fixed border width) and leave inward rays.
float2 viewUV=GetViewportUV(Parameters);
float2 deltaUV=.5*projected*float2(ResolvedView.ViewToClip[0][0],-ResolvedView.ViewToClip[1][1]);
float2 available=lerp(viewUV,1.-viewUV,step(0.,deltaUV));
float2 slack=max(0.,available-1.6*ResolvedView.ViewSizeAndInvSize.zw)/max(abs(deltaUV),.00001);
float permit=smoothstep(.22,2.16,min(slack.x,slack.y));
Parallax=rays*visible*(1.-.91*foam)*(1.-liftFilm)*BendRay*permit;
float3 column=lerp(float3(.012,.036,.056),float3(.0006,.019,.283),farSea);
column=lerp(column,float3(.196,.16,.11),liftFilm*.82);
return lerp(column,float3(.87,.916,.928),sqrt(foam));
