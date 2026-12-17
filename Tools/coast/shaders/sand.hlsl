// Calcareous grains, compressed tracks and recent wash share world coordinates with the
// physical berm. Small local tangles settle differently from the open, wind-swept strand.
float height = WorldCm.z*.01;
// A moving sole lip uses the same absolute grain field as the strand. Its
// UVs are shoe-local, so recover its distance to the coast here. The lip
// withdraws in wet sand before a free sheet of water overtakes the sole.
if(Shore.y<0.)
    edge=xy.y-(.64*sin(.163*xy.x)+.29*sin(.39*xy.x)+1.4*sin(.048*xy.x)+.28*(cos(.071*xy.x)-1.)+8.*sin(.009*xy.x)*sin(.009*xy.x)+.00019*xy.x*xy.x);
float4 patch = Texture2DSample(Splotch,SplotchSampler,xy*.073);
float4 veg = Texture2DSample(Splotch,SplotchSampler,xy*.24+float2(.12,.07));
float4 placement = Texture2DSample(Drift,DriftSampler,clamp(chart,.002,.998))*localArea;
float fleck=placement.r;
float salt=placement.g;
float grove=placement.a;
float2 printUV=(xy+float2(20.,3.))/float2(48.,12.);
float4 footprint=Texture2DSample(OldPrint,OldPrintSampler,clamp(printUV,.0006,.9994));
float2 warp=(patch.rg-.5)*.117+(veg.rg-.5)*.014;
float2 g = xy*.48+float2(.031,-.018)*patch.r+warp;
float2 u = mul(float2x2(.83,-.558,.558,.83),xy)*.568+.021*patch.gb;
float2 v = xy*float2(.48,.51)+.018*veg.rg-.53*warp.yx;
float2 w = mul(float2x2(.421,.907,-.907,.421),xy)*.778+.024*patch.rb;
float3 fine = Texture2DSample(Grain,GrainSampler,g).rgb;
float3 broken = Texture2DSample(Chips,ChipsSampler,u).rgb;
float3 compact = Texture2DSample(Tidal,TidalSampler,v).rgb;
float3 reef = Texture2DSample(Shard,ShardSampler,u*.42).rgb;
float3 crossgrain=Texture2DSample(Grain,GrainSampler,w).rgb;
float2 nDry=Texture2DSample(GrainN,GrainNSampler,g).rg*2.-1.;
float2 nTiny=Texture2DSample(GrainN,GrainNSampler,w).rg*2.-1.;
float2 nCoarse=Texture2DSample(ChipsN,ChipsNSampler,u).rg*2.-1.;
float2 nSilk=Texture2DSample(TidalN,TidalNSampler,v).rg*2.-1.;
float2 nReef=Texture2DSample(ShardN,ShardNSampler,u*.42).rg*2.-1.;
float tide = height + (patch.g-.5)*.054+(veg.b-.5)*.032-.062*salt-.014*fleck;
float moist = 1.-smoothstep(.069,.196,tide);
// Sample the continuous swash phase several instants into its past. A film
// remains behind a retreating crest; it breaks into rivulets then loses gloss.
// Unlike a scrolling dry/wet blend, the front never precedes the waterline.
float retained=runup;
float flood=surfaceZ;
float filmLife=0.;
[unroll] for(int j=1;j<=6;j++)
{
    float lag=.414*float(j);
    float oldTime=Clock-lag;
    float oldReach=.65*sin(.58*xy.x+.27*sin(xy.x*1.1)+.93*oldTime)+.31*sin(.82*xy.x-1.42*oldTime);
    float oldPhase=phase-lag*1.62+.16*(oldReach-reach);
    float preceding=.064*sin(oldPhase)+.021*sin(oldPhase*1.79+.18*xy.x)+.009*oldReach;
    retained=max(retained,preceding-.019*lag);
    float oldRill=.112*sin(4.13*xy.x+.55*sin(2.07*xy.x)+.84*oldTime)+.046*sin(8.7*xy.x+.38*oldTime+.62*cos(.73*oldTime+3.1*xy.x));
    float oldPhaseSeconds=oldTime-.088*xy.x+.31*sin(.392*xy.x)+.137*oldReach+.133*sin(.53*xy.x-.12*oldTime)+runnel*oldRill;
    float2 historyUV=float2(clamp((.82*edge+.287+.043*oldReach+10.)/12.,.014,.986),oldPhaseSeconds/24.+.5/1024.);
    float oldHeight=Texture2DSampleLevel(Swash,SwashSampler,historyUV,0.).r;
    float oldLevel=((oldHeight-.5)*.64-.083*(.287+.043*oldReach)-.0115)/.82;
    [branch] if(channelWeight>.0001)
        oldLevel=lerp(oldLevel,tideChart.At(Channels,ChannelsSampler,xy,oldTime).r,channelWeight);
    // A front can run several centimetres up a slope while the local water
    // is only a few millimetres deep. Remember crossing time, not just height.
    float inundated=smoothstep(-.003,.005,oldLevel-height+.003*(veg.r-.5));
    filmLife=max(filmLife,inundated*exp(-lag*.43));
    flood=max(flood,oldLevel-.0033*lag);
}
runup=lerp(runup,waveZ,swashGain);
retained=lerp(retained,flood,swashGain);
float backwash=lerp(runup,retained,WetHistory);
float drain=(veg.g-.5)*.021+(veg.a-.5)*.009+.011*(patch.g-.5);
float fresh=1.-smoothstep(.006,.061,height-backwash+drain-.021*salt);
float here=smoothstep(-.003,.004,waveZ-height+.24*drain);
float film=WetHistory*filmLife*(.84+.16*lerp(bore.a,filmLife,channelWeight));
fresh=lerp(fresh,max(here,saturate(1.37*film)),swashGain);
float glisten=saturate((backwash-runup)*9.9)*fresh;
float submerged = 1.-smoothstep(-.097,-.006,height);
float tideline = 1.-smoothstep(.009,.058,abs(tide-.183+.052*(patch.b-.5)));
float litter = smoothstep(5.4,12.,edge+3.8*(patch.r-.5)+1.4*veg.r);
float rubble = smoothstep(.34,.62,patch.g*.45+patch.r*.30+veg.g*.25)*smoothstep(1.6,18.,-edge);
float catchment=saturate(.91*fleck+.33*tideline+.63*salt+.21*grove);
float mix = saturate(.017+.143*litter+.087*(patch.b-.5)+.109*(veg.g-.5)+.415*catchment);
float3 bone=lerp(fine,crossgrain,.42+.32*(patch.r-.5))*float3(1.074,1.128,1.251);
// The wind has winnowed the lighter grains on the dry side. Leave chips,
// darker reef rubble, the tidal band and old impressions in their real beds.
float pale=(1.-smoothstep(.115,.84,catchment))*(1.-moist)*(1.-litter);
bone*=lerp(1.,float3(1.075,1.13,1.18),pale);
float3 base = lerp(bone,broken,mix);
float shell=smoothstep(.55,.89,catchment+.17*(veg.a-.5)+.27*(patch.b-.5));
base=lerp(base,reef*float3(1.23,1.28,1.25),.59*shell);
base = lerp(base,compact*float3(.88,.97,1.078),moist*.874);
base*=1.-.086*salt-.072*fresh+.088*glisten;
// Longer optical paths between saturated grains suppress diffuse return,
// independently of the short-lived specular sheet at the top.
base*=lerp(float3(1.,1.,1.),float3(.664,.622,.579),swashGain*max(film,here)*(1.-submerged));
base *= lerp(.92,1.057,patch.g)*lerp(.911,1.089,veg.a);
base *= lerp(1.,float3(.65,.585,.54)*(1.+.62*(veg.b-.5)),litter);
base *= lerp(1.,float3(.73,.65,.56),grove);
// Branchlets below the loose litter. Dry and submerged parts of the survey
// share the blue channel but cannot overlap. Roots and low vegetation define
// the catches. Preserve pale, blown-through patches and gaps between needles.
float needlebeds=smoothstep(5.25,7.28,edge)*placement.b;
float2 dryUV=xy/1.22+.026*veg.rg+.041*patch.ba;
float2 turnUV=mul(float2x2(.606,-.795,.795,.606),dryUV*.794)+.34;
float4 matA=Texture2DSample(Thatch,ThatchSampler,dryUV);
float4 matB=Texture2DSample(Thatch,ThatchSampler,turnUV);
float moss=saturate(needlebeds*(.87+.34*veg.r));
float matCover=saturate(1.43*moss*(matA.a+(1.-matA.a)*matB.a));
float tint=lerp(matB.b,matA.b,saturate(matA.a*1.6));
float3 needles=lerp(float3(.041,.019,.008),float3(.387,.221,.092),tint*tint);
float3 duff=lerp(float3(.38,.275,.184),float3(.77,.68,.57),veg.g);
base*=lerp(1.,duff,moss);
base=lerp(base,needles*(.89+.38*patch.r),matCover);
// Small, wind-softened slip faces on the berm. The two samples carry
// height and slope, not baked light. The material normal below enters
// the same moving sun, canopy shadow and Lumen response as the rest.
float drySkin=smoothstep(.82,2.38,edge)*(1.-max(moist,fresh))*(1.-.84*matCover);
drySkin*=LeeGain*(1.-.77*footprint.a)*(1.-.26*shell);
float2 talusUV=(xy+.062*(veg.rb-.5)+.22*(patch.ba-.5))/4.608;
float2x2 driftRotate=float2x2(.807,.591,-.591,.807);
float4 slipA=Texture2DSample(Crumble,CrumbleSampler,talusUV);
float4 slipB=Texture2DSample(Crumble,CrumbleSampler,mul(driftRotate,xy)*.308+.022*veg.ab);
float leeSide=smoothstep(.18,.81,patch.a*.48+veg.g*.44+.23*slipB.b);
float2 reliefXY=lerp(slipA.rg-.5,mul(slipB.rg-.5,driftRotate),.16+.63*leeSide);
float lowPatch=dot(float2(slipA.b,slipB.b)-.5,float2(.67,.33));
float looseShell=max(slipA.a,slipB.a*.69);
// Below the backshore the calcite is sorted and less churned. Preserve
// quiet patches amid skittered windfalls, even in a close downward view.
float pocket=smoothstep(.21,.76,.53*veg.r+.21*patch.b+.29*slipA.b);
float ragged=(.40+.63*pocket)*drySkin*(.79+.21*smoothstep(3.6,8.3,edge));
// Calcite chips, grey volcanic grains and broken bits of dry blade. A chip
// carries the local colour of its fracture, not a specular painted glint.
float grade=saturate(.64*veg.r+.24*slipB.b+.18*patch.g+.43*lowPatch);
float3 stain=lerp(float3(.164,.109,.073),float3(.91,.814,.666),smoothstep(.362,.622,grade));
// Subtle broad sides to the slumped pockets, still smoother in the
// sheltered half. Do not recover contrast by sharpening individual grains.
base*=lerp(1.,float3(1.042,1.029,.982)*(1.+lowPatch*.456),drySkin);
base=lerp(base,stain,saturate(looseShell*ragged*.793));
float bottomCover=saturate(placement.b+.22*salt);
// Calcite beside a pore of water has less optical contrast than the
// same grain in air. Do not light the submerged beach as a second free
// surface: rough, water-filled sand has a much weaker broad reflection.
float gritMix=saturate(.16+.48*placement.r+.28*(veg.a-.5)+.19*bottomCover);
float3 fawn=lerp(bone,broken*float3(.983,1.079,1.143),gritMix);
float clearBed=1.-smoothstep(.178,.418,waveZ-height);
float3 limestone=fawn*lerp(float3(.785,.962,.987),float3(.915,.952,.907),clearBed);
float3 bed=lerp(limestone,reef*float3(.68,.863,.831),rubble*.56+.17*salt);
bed=lerp(bed,reef*float3(.252,.516,.344),bottomCover*.84);
base = lerp(base,bed,submerged);
base *= 1.-footprint.b*.124-.015*footprint.a;
// Both wave groups are sampled in their own frames. The crossed field
// already has the sun rotated into wave space at generation, so light
// still arrives from world west. No drifting screen-space caustic mask.
// The same spectral wave phases drive focusing and surface reflection.
// Reverse the mean Snell path for the real depth and the changing sun.
// The atlas contains local deviations projected to a 35 cm receiver.
float rayAngle=cos(Incidence)/1.333;
float sunProjection=rayAngle*rsqrt(max(.01,1.-rayAngle*rayAngle));
float2 entering=windXY-float2(.069756,.997564)*sunProjection*max(0.,waveZ-height);
// Linearize refraction about the unperturbed solar direction. The
// oblique, low-frequency swell tilts the small lens independently of the
// observer. Where the water shoals, the optical displacement contracts.
float prismDepth=max(0.,waveZ-height);
// Track the long, oblique family as well as the short capillary field.
// Backtrack to the second lens at the water, not to the pixel on the bed.
float2 solarEntryXY=xy-float2(.069756,.997564)*sunProjection*prismDepth;
float slopeLOD=clamp(log2(max(.01,80.*max(length(ddx(solarEntryXY)),length(ddy(solarEntryXY)))))-.39,0.,2.85);
// @crossingTrain
// In the wind-cut patches, break the run of long folds by tracing back
// over the same short wave normals. Limit this small-angle displacement
// to the shallow receiver; never translate the ground with the lens.
float2 beamWarp=(packetSlope+.53*swellSlope*breeze+.61*bankSlope*bankMix)*float2(.54,1.04)*min(1.42,prismDepth);
entering+=beamWarp;
float2 rayUV=frac(entering/3.)*(240./4096.);
float focusLOD=clamp(log2(max(.01,80.*max(length(ddx(xy)),length(ddy(xy)))))-.13,0.,2.9);
float eA=Texture2DSampleLevel(Blades,BladesSampler,tile0+rayUV,focusLOD).a;
float eB=Texture2DSampleLevel(Blades,BladesSampler,tile1+rayUV,focusLOD).a;
// Refract the short, transverse family at its own wavelength and four
// receiver depths. RGB,A are square-root beam densities, not colours.
// Interpolate energy, not its encoding; the peaks travel as the sheet
// moves over the bottom. The fixed azimuth has been transformed to the
// rotated basis during splatting. Short and long lenses share the flux.
float bankRadius=clamp(slopeLOD+.39,0.,2.8);
float4 pocketA=Texture2DSampleLevel(Focus,FocusSampler,bankA,bankRadius);
float4 pocketB=Texture2DSampleLevel(Focus,FocusSampler,bankB,bankRadius);
float4 beamSet=lerp(pocketA*pocketA,pocketB*pocketB,frac(bankTime))*10.5625;
float3 planeWeights=smoothstep(float3(.13,.30,.56),float3(.30,.56,.90),prismDepth.xxx);
float bankFlux=beamSet.r+dot(beamSet.gba-beamSet.rgb,planeWeights);
// The transverse sheet contributes more where its oblique ripples stand
// steeply across a passing front. Keep the two incoming weights normalized.
float transverseFocus=smoothstep(.011,.069,abs(bankSlope.x)+.31*abs(bankSlope.y));
float fluxShare=.698*bankMix;
fluxShare*=lerp(.96,1.31,transverseFocus);
float longFlux=lerp(eA*eA,eB*eB,frameWeight)*8.41;
float focusing=lerp(longFlux,bankFlux,fluxShare);
// In the crossing packet, converging folds can meet instead of cancelling
// out in the arithmetic mean. Model that part of the footprint as sequential
// magnification along independent axes. Both projected fields have unit mean.
// This is an approximation, not a second sun or a second light budget.
// In a handspan of water there is too little propagation length for the
// two foci to coincide. Farther out, compression is strongest in the short
// converging faces. Let a quieter pool persist behind each passing packet.
float convergence=smoothstep(.15,.344,prismDepth);
float beamOverlap=.374*bankMix;
float foldArrival=smoothstep(-.076,.046,-dot(shortDeriv,bearingB)-.028*windShear);
beamOverlap*=lerp(.48,1.,convergence)*lerp(.92,1.31,foldArrival);
focusing=lerp(focusing,longFlux*bankFlux,beamOverlap);
// Keep the bright tail of focussed rays, and spread it over fewer grains
// than in the balance of a broken cloud. Limit excess energy at depth.
// Let light collect into a narrower fold without lifting the whole bed.
// Dispersion is carried by energy, not by the encoded square root of flux.
// Long crests and troughs are not equally good lenses. Apply the envelope
// to contrast about the local mean, not to the constant skylight term.
float groupWave=.54*sin(lowPhase.z)+.31*sin(lowPhase.y)+.22*cos(lowPhase.x)+.31*windShear;
float lensGate=smoothstep(-.40,.515,groupWave+.59*(comb-.5)+.295*sin(windAngles.z));
// Small, steep wavelets focus sooner than the oblique swell. In ankle
// water the two families already overlap, even in the lee of a long crest.
// Keep a narrow, wavering stroke between the occasional hot crossings.
float littleLens=smoothstep(.084,.169,prismDepth)*(1.-smoothstep(.277,.472,prismDepth));
float shortFocus=smoothstep(.011,.074,abs(dot(bankSlope,float2(.67,-.74))));
float fineWave=littleLens*(.56+.44*shortFocus)*(.69+.31*bankMix);
float groupContrast=lerp(.235,1.59,lensGate);
groupContrast=lerp(groupContrast,1.325,.66*fineWave);
float quietPath=smoothstep(.062,.269,prismDepth)*(1.-smoothstep(.76,1.74,prismDepth));
float brightFork=lerp(.432,.702,quietPath);
float concentrated=clamp(.094+brightFork*(focusing-lerp(.711,.957,quietPath)),.011,1.69);
// Avoid clipping the centre of a high-flux lobe to a broad flat disk.
// A continuous shoulder preserves the peak and subdues its fuzzy skirts.
float fineExcess=max(0.,focusing-1.23);
float pencil=.034+2.17*(1.-exp2(-.57*fineExcess*fineExcess));
concentrated=lerp(concentrated,pencil,.81*fineWave);
concentrated=max(.009,.239+(concentrated-.239)*lerp(1.,groupContrast,quietPath));
float rayGain=Dispersion*smoothstep(.052,.274,prismDepth)*(1.-smoothstep(.418,1.35,prismDepth));
float caustic=lerp(.24,.014+.963*concentrated,Dispersion);
float blend=smoothstep(.011,.15,waveZ-height)*(1.-smoothstep(.85,3.8,-height));
float2 solarDestination=xy;
float solarDepth=waveZ-height;
float solarSlope=sunProjection;
// @solarBundle
// Apply the change in beam area to the irradiated quartz grains, not
// to the screen. The refracted eye will see the resulting caustic once.
float irradianceRatio=1.+(BeamDensity-1.)*blend*saturate(SolarGain)*FocusAmount;
float focus=pow(max(0.,caustic-.155),1.31);
float sharpened=max(.52,.979+.932*(caustic-.067));
base *= lerp(1.,lerp(.96+.69*caustic,sharpened,rayGain),blend*FocusAmount);
// Analytic contribution of a solar caustic: scale with the live light. Do not
// bake the moving surface into static lightmaps or into the screen image.
float3 nearLight=lerp(float3(1.13,1.035,.946),float3(1.194,1.024,.866),clearBed);
Glow = blend*base*nearLight*(468.+(4330.+879.*rayGain)*focus*FocusAmount)*SolarGain*irradianceRatio;
base*=lerp(1.,irradianceRatio,.52);
float2 coarse=mul(float2x2(.83,.558,-.558,.83),nCoarse);
float2 tiny=mul(float2x2(.421,-.907,.907,.421),nTiny);
// Milled shell flour is rough on the sub-mm scale. Retain the actual
// high-frequency slopes of the reference instead of large donor ripples.
float2 n=nDry*.222+tiny*.154+coarse*(.063+.363*mix)+nSilk*.251;
n+=ragged*((.833+.064*pocket)*reliefXY+.115*nDry+.083*tiny);
n=lerp(n,nReef*.68+n*.58,.56*shell);
float2 crossFibre=mul(float2x2(.606,.795,-.795,.606),matB.rg-.5);
n+=moss*(.92*(matA.rg-.5)+.78*crossFibre*(1.-matA.a));
n=lerp(n,nSilk*.63+tiny*.055,moist);
n=lerp(n,nDry*.124+nReef*(.24*rubble+.42*bottomCover),submerged);
n*=1.-.88*fresh*(1.-submerged);
// Advancing and retreating water leave uneven films on the sloping bank.
// A returning tongue is still attached to the grains. Resolve the isolated
// high-slope facets at a moving meniscus; spare the still and submerged bed.
float drains=channelWeight*max(0.,-tideField.b);
float runoff=film*(1.-here)*(1.-submerged)*saturate(.6+drains*1.3);
float clotted=smoothstep(.28,.65,.38*veg.g+.24*compact.r+.56*crossgrain.r+.2*patch.g);
float glissade=runoff*smoothstep(-.004,.016,height-waveZ)*(1.-smoothstep(.047,.1,height-waveZ));
n+=glissade*(.26+.78*clotted)*(.182*nDry+.243*tiny+.22*nCoarse+.088*nReef);
n=n*(1.-.46*footprint.a)+(footprint.rg-.5)*float2(.545,-.545)*saturate(footprint.a*4.);
// A pressure trough hugs the scanned boulder. Broken shell lodges on
// the outer shoulder; light comes from real surface slopes. Keep the
// submerged chart unchanged; the moving wash eats through the dry ridge.
float2 stoneCoord=clamp((xy+float2(16.,6.))/float2(32.,16.),.0004,.9996);
float4 lodged=Texture2DSample(Lodgement,LodgementSampler,stoneCoord);
float collar=lodged.a*(1.-.86*submerged)*(1.-.73*footprint.a);
float2 collarSlope=(lodged.rg*2.-1.)*float2(-1.,1.);
float powder=smoothstep(.56,.85,lodged.b+.19*(slipB.b-.5));
float rimStain=1.-smoothstep(.06,.68,lodged.b);
// Don't compound the same dark contact in normals, the grain colour and AO.
// Grains on the leeward slope also carry shell pigment between larger chips.
float occluded=collar*rimStain*rimStain*.56;
float shoulderGrains=powder*looseShell;
n+=collar*(collarSlope*.392+.036*nReef*powder);
base*=1.+collar*float3(.061,.049,.034)*powder-occluded*float3(.28,.306,.333);
base=lerp(base,stain*(.96+.34*lodged.b),collar*shoulderGrains*.18);
// A cell contains the last foot transform, never a coarse image of the shoe.
// Local offsets share a 1/512 m origin on both sides of each 1/16 m border.
float2 tile=(xy+float2(64.,8.))*16.;
float2 col=floor(tile);
float2 derivX=ddx(xy),derivY=ddy(xy);
float mip=max(0.,log2(max(.0001,1600.*max(length(derivX),length(derivY)))));
float imprint=0.;
[branch] if(LiveGround>.5 && all(col>=0.) && all(col<float2(2048.,512.)))
{
    float4 cell=round(Impressions.Load(int3(int2(col),0))*255.);
    [branch] if(cell.a>.5)
    {
        float2 offset=(cell.rg-128.+(frac(tile)-.5)*32.)/512.;
        float fwd=cell.b*(6.28318530718/256.);
        float2 along=float2(cos(fwd),sin(fwd));
        float2 right=float2(-along.y,along.x)*(cell.a>128.?1.:-1.);
        float2 uvS=float2(.5+dot(offset,right)/.16,.5-dot(offset,along)/.32);
        float4 mark=Texture2DSampleLevel(Sole,SoleSampler,clamp(uvS,.003,.997),mip);
        float visibility=smoothstep(.03,.132,height)*(1.-smoothstep(8.,13.,edge))*(1.-smoothstep(3.,6.,mip));
        visibility*=all(abs(uvS-.5)<.5)?1.:0.;
        imprint=visibility*mark.b;
        n=lerp(n,.67*n,mark.a*visibility)+.87*mark.a*visibility*((mark.r-.5)*right-(mark.g-.5)*along);
        base*=1.-imprint*.202;
    }
}
// Transient compression of loose dry grains by the sole, independent of
// retained tread. When the toe lifts, only the previous impression remains.
float loaded=0.;
[branch] if(SoleAzimuth.z>.5 && height>.025 && (all(abs(xy-LeftPlant.xy)<.25) || all(abs(xy-RightPlant.xy)<.25)))
{
    float3 shoes[2]={LeftPlant,RightPlant};
    [unroll] for(int foot=0;foot<2;foot++)
    {
        float2 offset=xy-shoes[foot].xy;
        float load=(1.-smoothstep(.007,.032,abs(height-shoes[foot].z)))*smoothstep(.025,.103,height)*(1.-.70*salt);
        [branch] if(dot(offset,offset)<.059 && load>.001)
        {
            float2 axis=float2(cos(SoleAzimuth[foot]),sin(SoleAzimuth[foot]));
            float2 side=float2(-axis.y,axis.x)*(foot==0?-1.:1.);
            float along=dot(offset,axis)-.066;
            float lateral=dot(offset,side)-.004*cos(along*19.);
            float tip=clamp(along,-.097,.092);
            float2 outward=axis*(along-tip)+side*lateral;
            float dist=length(outward);
            float radius=.041+.012*smoothstep(-.018,.069,tip);
            float margin=dist-radius+.003*(veg.a-.5)+.0018*(nDry.y-.5);
            float seat=(1.-smoothstep(-.004,.016,margin))*load;
            float rolloff=(margin-.007)*115.;
            float rim=exp(-rolloff*rolloff);
            n+=outward/max(.004,dist)*(.29*rolloff*rim*load);
            base*=1.-.345*seat+.043*rim*load;
            loaded=max(loaded,seat);
        }
    }
}
Nrm=normalize(float3(n,1.));
Rough=lerp(lerp(.845-.105*mix,.445,moist),.074+.128*veg.g-.038*glisten,fresh*(1.-submerged));
Rough=lerp(Rough,.48,imprint*.68);
float under=smoothstep(.002,.049,waveZ-height)*submerged;
Rough=lerp(Rough,.67+.10*(veg.b-.5),under);
Spec=lerp(lerp(.239,.298,fresh),.061,under);
Cavity=lerp(1.,.80+.20*veg.b,litter)*(1.-.17*footprint.b)*(1.-.27*imprint);
Cavity*=(1.-.16*moss+.052*matCover)*(1.-.5*loaded);
Cavity*=1.-saturate(-lowPatch*1.36)*ragged*.46;
Cavity*=1.-.46*occluded;
return saturate(base);
