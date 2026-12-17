// Planform and wind spectrum shared by WPO, shading and the wet-sand response.
float2 xy = WorldCm.xy*.01;
float edge = Shore.x;
float front = Shore.y+edge;
float reach = .65*sin(.58*xy.x+.27*sin(xy.x*1.1)+.93*Clock)+.31*sin(.82*xy.x-1.42*Clock);
float phase = Clock*1.62-.122*xy.x+.49*sin(.283*xy.x)+.16*reach;
float runup = .064*sin(phase)+.021*sin(phase*1.79+.18*xy.x)+.009*reach;
float waveWeight = 1.-smoothstep(-2.6,.18,edge);
float veer=.71*sin(.324*xy.y+.251*xy.x+.471*Clock)+.49*cos(.601*xy.x-.12*xy.y-.63*Clock);
float waveU = .39*xy.x + 1.48*xy.y - Clock*3.46+.47*veer;
float waveV = -.88*xy.x + 2.71*xy.y - Clock*3.09-.72*veer;
float waveW = 1.88*xy.x + 3.65*xy.y - Clock*4.43+.86*veer;
float waveF = -.153*xy.x + .689*xy.y - Clock*2.08;
// Longer swell shoals on the reef. Displace the same surface the player wades
// through: no separate static horizon stripe and no camera-space white mask.
float crestPhase=.591*front-1.94*Clock+.071*xy.x+1.38*sin(.16*xy.x+.19*Clock)+.24*veer;
float shoreSet=.58+.22*sin(.113*xy.x+.47*Clock)+.2*cos(.25*xy.x-.32*Clock);
float breaker = exp(-.0068*front*front);
float farSea = 1.-smoothstep(-28.,-3.,front);
// Group velocity of interacting swells across the uneven outer lip.
// A narrow patch lifts as the set arrives, then loses support. Preserve
// both the hard shelf location and the deep blue exposed between sets.
float reefInterval=.317*xy.x+.083*front+.89*sin(.055*xy.x-.219*Clock)-.42*Clock;
float openingReef=.51+.29*sin(reefInterval)+.25*sin(.913*xy.x-.122*front+.73*Clock+.41*veer);
openingReef+=.154*cos(.15*xy.x+.14*front-.515*Clock)+.14*(shoreSet-.58);
float breakingSet=smoothstep(.369,.78,openingReef);
// Submerged saddles in the lip leave dark passes even when a large set
// breaks on both sides. Long through-cuts coexist with intermittent ones.
float reefNotch=.48+.31*sin(.14*xy.x+.57*sin(.071*xy.x)+.026*front)
    +.245*cos(.373*xy.x+.134*sin(.102*xy.x)-.052*front)
    +.092*sin(.88*xy.x-.12*front);
float lipEnergy=smoothstep(.204,.53,reefNotch+.073*(breakingSet-.5));
float factor=waveWeight*(1.0+1.91*farSea+breaker*lerp(.96,3.27,breakingSet)*(.24+.76*lipEnergy));
float heave = factor*(.019*sin(waveU)+.010*sin(waveV)+.006*sin(waveW)+.026*sin(waveF));
float cusp=pow(saturate(.5+.5*sin(crestPhase)),4.);
heave+=breaker*(.13+.34*shoreSet)*(cusp-.15)*(.527+1.04*breakingSet)*(.23+.77*lipEnergy);
// Offshore gravity waves. Three independent directions, omega=sqrt(g k).
// Group them on the ocean side of the crest instead of rippling the horizon.
float3 outgoing=float3(dot(xy,float2(.028,.062)),dot(xy,float2(-.079,.024)),dot(xy,float2(.011,.096)));
outgoing-=Clock*float3(.816926,.89998,.973613);
float envelope=smoothstep(0.,19.,-front)*(1.-smoothstep(545.,1140.,-edge));
float3 amplitude=float3(.218,.107,.116)*envelope;
float swellPacket=dot(amplitude,sin(outgoing));
float3 swellGrad=amplitude*cos(outgoing);
float swellSlopeX=dot(swellGrad,float3(.028,-.079,.011));
float swellSlopeY=dot(swellGrad,float3(.062,.024,.096));
heave+=swellPacket;
// One broken roller travels over the reef lip with the incoming set. It
// steepens on the front and lays a wake behind it. The depression on its
// far side keeps a second crest from reading as a raised shelf at rest.
float rollerRun=crestPhase-.24-.193*sin(.362*xy.x+.233*Clock)+.119*veer;
// Set-down over a transverse slot reduces the following roller. Adjacent
// ridges lift above it during the same packet. The mean level is unchanged
// offshore and in the wet strip, which are outside the breaker envelope.
float headSea=.51+.29*sin(.187*xy.x+.177*front-.437*Clock+.48*veer)
             +.235*cos(.524*xy.x-.104*front+.47*Clock)+.136*sin(.065*xy.x+.74*Clock);
float openRidge=smoothstep(.19,.796,headSea+.18*(reefNotch-.58));
float rollerWeight=breaker*lipEnergy*smoothstep(.213,.89,openingReef+.20*(shoreSet-.5))*lerp(.24,1.235,openRidge);
float crestRoll=saturate(.5+.5*sin(rollerRun));
float crestLobe=crestRoll*crestRoll*crestRoll;
float curlingMass=rollerWeight*crestLobe*crestLobe*(.72+.28*shoreSet);
float leftBehind=rollerWeight*smoothstep(-.24,.81,sin(rollerRun+1.12))*(1.-crestLobe);
heave+=.476*curlingMass-.085*rollerWeight;
float waveZ = heave+(1.-waveWeight)*runup;
// Across shore, reconstruct a shallow bore from a periodic Saint-Venant
// section. V is time (wrap); U is a cell-centred cross section (clamp).
// Offset the depth where a thin layer changes from free water to wet sand.
// Small, coast-anchored runnels refract the shoaling front. Both scales
// move more slowly than the water; no fixed edge in the camera's space.
float runnel=1.-smoothstep(.72,3.8,abs(edge));
float rillAdvance=.112*sin(4.13*xy.x+.55*sin(2.07*xy.x)+.84*Clock);
float ebbDelay=.046*sin(8.7*xy.x+.38*Clock+.62*cos(.73*Clock+3.1*xy.x));
float swashPhase=(Clock-.088*xy.x+.31*sin(.392*xy.x)+.137*reach+.133*sin(.53*xy.x-.12*Clock)+runnel*(rillAdvance+ebbDelay))/24.+.5/1024.;
float inward=.82*edge+.287+.043*reach;
float2 swashUV=float2(clamp((inward+10.)/12.,.014,.986),swashPhase);
float4 bore=Texture2DSampleLevel(Swash,SwashSampler,swashUV,0.);
float swashSpeed=(bore.g-.5)*6.4;
float swashGain=BoreMix*smoothstep(-9.,-4.8,edge)*(1.-smoothstep(1.63,2.1,edge));
float surfaceZ=((bore.r-.5)*.64-.083*(.287+.043*reach)-.0115)/.82;
// Let water split around the transformed sill, even where an offshore
// camera cannot see the landward current. The small-scale wind cascade and
// the generated slab of capillary relief ride on top of this mean surface.
float channelWeight=Crossflow*swashGain*tideChart.Weight(xy);
float4 tideField=0.;
[branch] if(channelWeight>.0001)
{
    tideField=tideChart.At(Channels,ChannelsSampler,xy,Clock);
    swashSpeed=lerp(swashSpeed,tideField.b,channelWeight);
    bore.b=lerp(bore.b,tideField.a,channelWeight);
    surfaceZ=lerp(surfaceZ,tideField.r,channelWeight);
}
// Secondary capillaries arrive on a different bearing. Their action must
// not raise a separate moving sheet landward of the bore.
surfaceZ+=heave*.172+.0025*veer*smoothstep(-.02,.054,surfaceZ-.083*edge);
waveZ=lerp(waveZ,surfaceZ,swashGain);
// Fetch-limited, dispersive waves in a periodic domain. Integer time bins
// plus a wrapped neighbour interpolate at the actual game time. Each bin
// has a guard copied from its opposite side. Never sample above mip 3.
float spectralFrame=frac(Clock*.125)*256.;
float2 tickPair=fmod(floor(spectralFrame)+float2(0.,1.),256.);
float2 tile0=(float2(fmod(tickPair.x,16.),floor(tickPair.x/16.))*256.+8.)/4096.;
float2 tile1=(float2(fmod(tickPair.y,16.),floor(tickPair.y/16.))*256.+8.)/4096.;
float frameWeight=frac(spectralFrame);
float2 windXY=xy+float2(.072*veer+.061*sin(.71*xy.x+.14*xy.y),.089*sin(.55*xy.x-.12*Clock)+.072*sin(.79*xy.y+.31*xy.x));
float2 capillaryUV=frac(windXY/3.)*(240./4096.);
float crestA=Texture2DSampleLevel(Blades,BladesSampler,tile0+capillaryUV,2.4).b;
float crestB=Texture2DSampleLevel(Blades,BladesSampler,tile1+capillaryUV,2.4).b;
float breeze=smoothstep(-.004,.095,waveZ-.083*edge)*(1.-smoothstep(7.,23.,-edge));
waveZ+=(lerp(crestA,crestB,frameWeight)-.5)*.084*breeze*Dispersion;
// Short oblique trains. The resolved trades cross the longer shoaling
// front, with wave numbers in radians per metre. The envelope vanishes
// over the dry line, at the hydraulic front and beyond the reef. Phase
// speeds follow omega^2=g*k*tanh(k*.85), before small phase refraction.
float windShear=.47*sin(dot(xy,float2(.206,-.078))-.37*Clock)+.22*cos(dot(xy,float2(-.063,.523))+.19*Clock);
float weavePhase=.51*veer+.92*windShear;
float packetDepth=waveZ-.083*edge;
float tradeOpening=smoothstep(.058,.29,packetDepth)*smoothstep(.64,3.8,-edge)*(1.-smoothstep(102.,241.,-edge));
float3 bearingA=float3(-3.4,1.68,6.3);
float3 bearingB=float3(1.9,4.93,1.1);
float3 windAngles=xy.x*bearingA+xy.y*bearingB-float3(6.17309,7.14701,7.92058)*Clock;
windAngles+=float3(weavePhase,.53*windShear,-1.28*weavePhase);
float3 tradeSet=float3(.0121,.0085,.0057)*(.82+.21*veer);
float3 swellE=float3(1.149,-.918,-.344);
float3 swellN=float3(.421,.665,1.9);
float3 lowPhase=xy.x*swellE+xy.y*swellN-float3(3.05595,2.87992,4.19184)*Clock;
lowPhase+=float3(.42*windShear+.67,.71*weavePhase+1.24,-.39*veer+2.17);
float3 lowAmplitude=float3(.021,.017,.023)*(.95-.26*windShear);
float transportBand=tradeOpening*Dispersion;
float lagoonPacket=transportBand*(dot(tradeSet,sin(windAngles))+dot(lowAmplitude,sin(lowPhase)));
float3 shortDeriv=tradeSet*cos(windAngles);
float3 pulseDeriv=lowAmplitude*cos(lowPhase);
float2 packetSlope=transportBand*float2(dot(bearingA,shortDeriv)+dot(swellE,pulseDeriv),dot(bearingB,shortDeriv)+dot(swellN,pulseDeriv));
waveZ+=lagoonPacket;
// End oblique trains.
// Surface and seabed use a common shore survey. The margin prevents a MIP
// sampled at grazing incidence from repeating the opposite end of the bay.
float2 chart=(xy+float2(64.,36.))/float2(128.,64.);
float2 margin=saturate(min(chart,1.-chart)*float2(17.,8.5));
float localArea=margin.x*margin.y;
