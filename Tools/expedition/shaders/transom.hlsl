// A second, much wider simulation than the ankle rings. Both live in
// world space. Keep the unoccupied shoreline branch identical to West Shore.
float2 vesselUV=(xy-VesselOrigin.xy)/60.;
float wakeBorder=min(min(vesselUV.x,vesselUV.y),1.-max(vesselUV.x,vesselUV.y));
float wakeLift=0.;
float2 wakeSlope=0.;
float wakeLace=0.;
[branch] if(VesselOrigin.z>.5 && wakeBorder>.001)
{
    float4 ribbon=Texture2DSampleLevel(VesselSea,VesselSeaSampler,vesselUV,0.);
    float wakeCover=smoothstep(.002,.062,wakeBorder);
    float3 trailField=(255.*ribbon.rgb-128.)*wakeCover;
    wakeLift=trailField.r/512.;
    wakeSlope=trailField.gb/187.;
    wakeLace=ribbon.a*wakeCover;
}
// Against the topsides, short ripples curl into a narrow, broken rail.
// This pressure ridge is local to the moving hull, unlike the wake it shed.
float2 fromHull=xy-HullPlace.xy;
[branch] if(HullPlace.z>.5 && dot(fromHull,fromHull)<26.)
{
    float2 sternAxis=HullAxis.xy;
    float2 thwart=float2(-sternAxis.y,sternAxis.x);
    float alongKeel=dot(fromHull,sternAxis);
    float acrossKeel=dot(fromHull,thwart);
    float entry=saturate((alongKeel-.21)/2.69);
    float wetBeam=.897-.042*smoothstep(.78,1.81,-alongKeel)-.84*entry*entry*entry;
    float flankGap=abs(acrossKeel)-wetBeam;
    float ends=smoothstep(-1.92,-1.62,alongKeel)*(1.-smoothstep(2.73,2.98,alongKeel));
    float speedBow=saturate(abs(HullAxis.z));
    float bowShape=exp(-1.47*(alongKeel-1.6)*(alongKeel-1.6));
    float clapotis=sin(10.7*alongKeel-4.3*Clock+.66*veer);
    float railFoam=ends*exp(-abs(flankGap)*12.4);
    float aheadLip=(flankGap-.162)*5.78;
    float shield=exp(-aheadLip*aheadLip)*ends*speedBow*bowShape;
    float2 beamDirection=thwart*sign(acrossKeel)+sternAxis*(.937*entry*entry);
    wakeSlope+=beamDirection*(-.115*railFoam*sign(flankGap)-.73*aheadLip*shield);
    wakeLift+=railFoam*(.008+.003*clapotis)+shield*(.066+.023*clapotis);
    wakeLace=saturate(wakeLace+railFoam*(.105+.071*clapotis+.47*speedBow)+shield*.56);
    // Deflect a high crest below the sealed sole inside the actual outline.
    float inWell=ends*(1.-smoothstep(-.31,-.015,flankGap));
    float waterStop=HullTrim.x+alongKeel*HullTrim.y+acrossKeel*HullTrim.z+.021;
    waveZ-=inWell*max(0.,waveZ+wakeLift-waterStop);
}
waveZ+=wakeLift;
