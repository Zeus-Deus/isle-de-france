float3 p=P*.01;
float4 noise=Texture2DSample(Breakup,BreakupSampler,p.xy*.8);
float3 rock=Texture2DSample(Basalt,BasaltSampler,TUV).rgb;
float2 n=Texture2DSample(BasaltN,BasaltNSampler,TUV).rg*2.-1.;
float4 pits=Texture2DSample(Breakup,BreakupSampler,(p.xy+p.z*float2(.58,-.34))*2.46);
// Degree of saturation, dull olive growth on the flood zone, and dry salt
// on the upper edge are three different fields, not one dark uniform line.
float phase=WeatherTime*1.62-.122*p.x+.49*sin(.283*p.x);
float rockDatum=p.z+.059*(noise.b-.5)+.071*(noise.g-.5)+.014*(pits.r-.5);
float capillary=.023*sin(phase-.61)+.011*sin(phase*1.79+.18*p.x-.72);
float film=1.-smoothstep(.073,.159,rockDatum-capillary);
// Substrate height differs on each scanned ledge. Compute actual progress
// along the shore section from its world position, never from rock UVs.
float off=p.y-(.64*sin(.163*p.x)+.29*sin(.39*p.x)+1.4*sin(.048*p.x)+.28*(cos(.071*p.x)-1.)+8.*sin(.009*p.x)*sin(.009*p.x)+.00019*p.x*p.x);
float rockReach=-.25;
float capillaryFront=-.25;
float impact=0.;
float channelWeight=Crossflow*tideChart.Weight(p.xy);
// Sample the foot of the same exposed ledge. Centred differencing on a
// dry rock returns zero flux, even while the base takes a large wave.
float2 rimUV=(p.xy+float2(16.,5.25))/float2(32.,8.);
float4 sourceCell=Texture2DSampleLevel(WetContact,WetContactSampler,clamp(rimUV,.001,.999),0.);
float2 offsetToe=(sourceCell.rg*255.-128.)/128.;
float rimRange=length(offsetToe);
float rimWeight=channelWeight*smoothstep(.02,.73,sourceCell.a);
float2 toeCoord=p.xy+lerp(float2(-.016,-.143),offsetToe,smoothstep(.03,.25,sourceCell.a));
float breakerMass=0.;
float arrivingWater=0.;
float recession=0.;
[unroll] for(int j=0;j<5;j++)
{
    float lag=.343*float(j);
    float sec=WeatherTime-lag;
    float run=.65*sin(.58*p.x+.27*sin(p.x*1.1)+.93*sec)+.31*sin(.82*p.x-1.42*sec);
    float runnel=1.-smoothstep(.72,3.8,abs(off));
    float rillAdvance=.112*sin(4.13*p.x+.55*sin(2.07*p.x)+.84*sec);
    float ebbDelay=.046*sin(8.7*p.x+.38*sec+.62*cos(.73*sec+3.1*p.x));
    float row=(sec-.088*p.x+.31*sin(.392*p.x)+.137*run+.133*sin(.53*p.x-.12*sec)+runnel*(rillAdvance+ebbDelay))/24.+.5/1024.;
    // Sample the windward toe as well as the top: the wave hits the rock
    // just offshore of a dry upper ledge, then runs up its exposed front.
    float toe=off-.44*smoothstep(-.24,1.3,off);
    float col=clamp((.82*toe+.287+.043*run+10.)/12.,.014,.986);
    float4 crest=Texture2DSampleLevel(Swash,SwashSampler,float2(col,row),0.);
    float level=((crest.r-.5)*.64-.083*(.287+.043*run)-.0115)/.82;
    float velocity=saturate((crest.g-.5)*7.4);
    [branch] if(channelWeight>.0001)
    {
        // Jets wet the windward toe first. Sample just outside this face,
        // not at the top of a dry boulder where the flux is identically zero.
        float4 toeFlow=tideChart.At(Channels,ChannelsSampler,toeCoord,sec-.106*rimRange);
        float shoreward=saturate(dot(toeFlow.gb,-offsetToe)/max(.04,rimRange));
        float mass=saturate(.89*toeFlow.a+.64*shoreward+.29*length(toeFlow.gb));
        breakerMass=max(breakerMass,max(0.,mass-lag*.58));
        if(j==0)
        {
            arrivingWater=mass;
            recession=saturate(dot(toeFlow.gb,offsetToe)/max(.04,rimRange));
        }
        float4 nearFlow=tideChart.At(Channels,ChannelsSampler,p.xy,sec);
        level=lerp(level,lerp(nearFlow.r,toeFlow.r,.48+.49*rimWeight),channelWeight);
        velocity=lerp(velocity,saturate(.74*length(toeFlow.gb)+.51*max(0.,toeFlow.b)),channelWeight);
        crest.b=lerp(crest.b,max(nearFlow.a,toeFlow.a),channelWeight);
    }
    impact=max(impact,saturate(.89*velocity+.78*crest.b-.71*lag));
    float spray=level+.23*crest.b+(.103+.043*noise.g)*velocity;
    rockReach=max(rockReach,spray-.091*lag);
    capillaryFront=max(capillaryFront,spray+.033-.041*lag);
}
// Water slaps the foot and drains quickly on the outer skin, slowly
// inside vesicles. Thin high-roughness damp areas are distinct from the
// specular wet band. Leave a dry, occasionally salt-encrusted shoulder.
// Windward jets climb the rock. Pores hold water during reversal,
// but the continuous mirror drains first, opening an irregular dry front.
float retreat=saturate((breakerMass-arrivingWater)*1.48+recession*.89)*rimWeight;
float splash=lerp(breakerMass,arrivingWater,.44)*rimWeight;
float contact=saturate(1.-smoothstep(.74,1.41,off-.25*noise.g));
rockReach+=splash*(.121+.089*pits.g);
capillaryFront+=splash*.139;
contact=lerp(contact,1.,rimWeight*.78);
float wick=1.-smoothstep(-.012,.102,rockDatum-capillaryFront+.038*(pits.r-.5));
float varnish=(1.-smoothstep(-.014,.027,rockDatum-rockReach+.033*(noise.r-.5)-impact*(.041+.071*pits.g)))*contact;
float exposure=smoothstep(-.16,.015,p.z)*(1.-smoothstep(.15,.43,p.z));
// Submerged shelf rock is permanently soaked. Only the intertidal rim
// gains and loses a film on this time scale.
float rinseMix=Rinse*exposure*smoothstep(-1.97,-.45,off)*(1.-smoothstep(1.33,1.88,off));
rinseMix=max(rinseMix,Rinse*rimWeight*exposure);
// A ledge reached on every pulse does not return to dry stone between
// crests. Let only the exposed shoulders gain a fully reflective skin.
float tidalDuty=smoothstep(.43,.98,sourceCell.b)*rimWeight;
float perennial=(1.-smoothstep(-2.31,-.42,off))*rimWeight;
rinseMix*=1.-.54*max(tidalDuty,perennial);
film=lerp(film,saturate(.31*film+.56*wick+.58*varnish),rinseMix);
float3 ash=lerp(rock,dot(rock,float3(.3,.59,.11)).xxx,.73)*float3(.79,.852,.91);
float growth=smoothstep(-.116,.035,rockDatum)*(1.-smoothstep(.108,.177,rockDatum));
growth*=smoothstep(.283,.693,.46*noise.r+.26*pits.b+.28*noise.g+.17*n.y);
float saltCrust=smoothstep(.12,.172,rockDatum)*(1.-smoothstep(.181,.267,rockDatum));
saltCrust*=smoothstep(.43,.75,pits.g*.49+pits.a*.21+noise.b*.30);
float veins=smoothstep(.59,.79,pits.r+.21*n.y);
ash*=1.02+.27*veins;
ash=lerp(ash,float3(.082,.112,.031)*(.73+.59*noise.g),growth*.74);
ash=lerp(ash,float3(.24,.23,.197),saltCrust*.41);
Nrm=normalize(float3(n*(.94-film*.13)+.061*growth*(pits.rg-.5),1));
Rough=lerp(.84-.14*noise.b,.161+.181*noise.g+.103*growth,film);
Spec=lerp(.267,.312,film);
Rough=lerp(Rough,.087+.064*pits.g,rinseMix*varnish);
Spec+=.072*rinseMix*varnish;
// Water temporarily fills the pits; the thin film above the normal high
// water mark drains through them before the darker porous rock dries out.
float beadDry=saturate(.07+.73*retreat+.28*(pits.r-.5));
float spraySkin=rinseMix*varnish*(.22+.78*max(impact,breakerMass))*(1.-beadDry);
film*=1.-beadDry*.47*rinseMix*rimWeight;
Rough=lerp(Rough,.43+.19*pits.b,retreat*rinseMix);
float returningEdge=rinseMix*rimWeight*varnish*smoothstep(.07,.55,breakerMass)*(1.-retreat);
Rough=lerp(Rough,.059+.045*pits.r,returningEdge);
Spec=lerp(Spec,.48,returningEdge);
ash*=1.-.33*rinseMix*wick*(.4+.6*rimWeight);
Nrm=normalize(lerp(Nrm,float3(0.,0.,1.),saturate(spraySkin*.72+.24*returningEdge)));
ash*=1.-(.116*wick+.213*varnish)*rinseMix-.196*spraySkin;
return ash*lerp(1.,.617,film)*(.84+.32*noise.r);
