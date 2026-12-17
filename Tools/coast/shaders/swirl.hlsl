// Two histories of advected film, half a birth interval apart. Let the
// complete material coordinates travel with the velocity field, not just
// UVs displaced by instantaneous speed. The younger history takes over
// before the older one resets. No blending over a discontinuous frame.
float fragmentScale=max(length(ddx(xy)),length(ddy(xy)));
float2 filmDx=ddx(xy),filmDy=ddy(xy);
float rimCast=0.;
float2 toeNormal=0.;
float wetWall=0.;
[branch] if(channelWeight>.0001)
{
    float filmPhase=frac(Clock/24.)*512.;
    float2 slots=fmod(floor(filmPhase)+float2(0.,1.),512.);
    float2 fieldPoint=clamp((xy+float2(16.,5.25))*16.,.501,float2(511.499,127.499));
    float2 cellA=(float2(fmod(slots.x,16.),floor(slots.x/16.))*float2(512.,128.)+fieldPoint)/float2(8192.,4096.);
    float2 cellB=(float2(fmod(slots.y,16.),floor(slots.y/16.))*float2(512.,128.)+fieldPoint)/float2(8192.,4096.);
    float4 flow0=(Texture2DSampleLevel(FilmFlow,FilmFlowSampler,cellA,0.)-.5)*1.76;
    float4 flow1=(Texture2DSampleLevel(FilmFlow,FilmFlowSampler,cellB,0.)-.5)*1.76;
    // Avoid a half-texel lurch when a new label begins. Each active set
    // is carried right to the end of its integration window by the current.
    float2 untilBirth=fmod(slots.y+float2(0.,8.),16.);
    float4 endLabel=flow0-tideField.gbgb*(24./512.);
    float2 valid=step(.5,untilBirth);
    float4 label=lerp(flow0,lerp(endLabel,flow1,valid.xxyy),frac(filmPhase));
    float2 local=(xy+float2(16.,5.25))/float2(32.,8.);
    float4 sill=Texture2DSampleLevel(NearRock,NearRockSampler,clamp(local,.001,.999),0.);
    toeNormal=2.*sill.gb-1.;
    float press=max(0.,-dot(tideField.gb,toeNormal));
    float slip=abs(dot(tideField.gb,toeNormal.yx*float2(-1.,1.)));
    float riseOverFlow=(sill.r-.5)*.8-waveZ;
    float immersion=smoothstep(-.153,.019,riseOverFlow);
    float feeder=channelWeight*immersion*smoothstep(.103,.955,sill.a);
    float age01=frac(filmPhase/16.);
    float crossfade=smoothstep(.14,.86,abs(2.*age01-1.));
    float2 slide=toeNormal*(.021*feeder)*sin(Clock*5.2+.22*xy.x);
    float2 filmScale=float2(.574,.756);
    float2 fuv=xy*filmScale+slide+.005*(torn.rg-.5);
    // Explicit, world-footprint gradients survive both the chart wrap and
    // a divergent branch. Keep fine walls anisotropically filtered.
    float4 pieceA=Texture2DSampleGrad(Membranes,MembranesSampler,fuv+label.xy*filmScale,filmDx*filmScale,filmDy*filmScale);
    float4 pieceB=Texture2DSampleGrad(Membranes,MembranesSampler,fuv+label.zw*filmScale+float2(.662,.215),filmDx*filmScale,filmDy*filmScale);
    float4 cellsNow=lerp(pieceA,pieceB,crossfade);
    float breath=smoothstep(.29,.83,.83*cellsNow.b+.24*cellsNow.a+.22*(raft.a-.5));
    float beading=smoothstep(.48,.91,.77*cellsNow.r+.47*cellsNow.g+.21*cellsNow.a);
    float plume=smoothstep(.061,.48,.86*tideField.a+.37*linger+.91*press+.51*slip);
    wetWall=feeder*plume;
    // At low speed the film drains at the tail much faster than the bore
    // decays. Preserve little groups in open channels, not a speckled veil.
    float fresh=smoothstep(.014,.29,.88*upwash*upflow+.48*tideField.a+.54*press+.53*slip);
    float openCells=smoothstep(.32,.68,.67*cellsNow.a+.49*beading+.23*breath);
    float crust=saturate(.96*beading+.64*breath+.29*floc-.36);
    // A drained raft tears, rather than fading to grey. Large openings
    // in the upstream labelling break the continuous white edge. Tight
    // knots occupy the junctions; old pockets collapse to a few bubbles.
    float arch=smoothstep(.25,.68,.35*breath+.55*openCells+.37*beading+.21*vent-.16*raft.g);
    float knots=smoothstep(.38,.75,.49*cellsNow.r+.66*cellsNow.g+.16*pin.b);
    float advected=localSuds*(.25+.64*arch+.47*crust)*(.75+.34*fresh);
    float mass=smoothstep(.025,.43,.72*tideField.a+.25*linger+.11*churn);
    float porous=advected+mass*(.22*beading+.55*knots)*(.26+.82*breath)*(.72+.46*fresh);
    // Break the capillary crown only on the pressure side. The travel
    // from one sub-grid sill to the next depends on the local free surface.
    rimCast=wetWall*saturate(.043+.79*crust+.78*beading+.22*knots+.23*(vent-.5));
    // A second, larger group of bubbles has a shorter-lived contact
    // network. Rotate the site chart, not the velocity. Both histories
    // continue to follow the same material point at the two resolutions.
    float2x2 webRot=float2x2(.795,.607,-.607,.795);
    float2 webScale=float2(.329,.437);
    float2 web0=mul(webRot,xy+label.xy+slide)*webScale+float2(.12,.42);
    float2 web1=mul(webRot,xy+label.zw+slide)*webScale+float2(.91,.17);
    float2 webDx=mul(webRot,filmDx)*webScale,webDy=mul(webRot,filmDy)*webScale;
    float4 shell0=Texture2DSampleGrad(Membranes,MembranesSampler,web0,webDx,webDy);
    float4 shell1=Texture2DSampleGrad(Membranes,MembranesSampler,web1,webDx,webDy);
    float4 webs=lerp(shell0,shell1,crossfade);
    float rimLoad=smoothstep(.017,.218,.76*tideField.a+.27*linger+.174*churn+.41*wetWall);
    float retreatingFilm=smoothstep(.013,.39,-tideField.b)*(1.-smoothstep(.028,.12,depth));
    float burstGaps=smoothstep(.185,.53,.42*webs.b+.39*webs.a+.19*cellsNow.a-.158*retreatingFilm);
    float meniscusWeb=smoothstep(.32,.68,.67*webs.r+.34*webs.g+.21*cellsNow.r+.138*beading);
    float tornFilm=porous*(.25+.71*burstGaps)*(.39+.98*meniscusWeb);
    float strings=rimLoad*meniscusWeb*(.21+.53*burstGaps+.26*knots)*(.49+.59*fresh);
    // A front is a collection of converging clumps, not a row of individual
    // bubbles with the same opacity. At flood the larger streaks pile on
    // the up-current shoulder; during drainage only smaller knots persist.
    // The footprint is sampled in the existing two transported coordinates:
    // no third drifting UV layer, glow, or new height on the water mesh.
    float patchCore=smoothstep(.349,.68,.59*webs.b+.31*webs.a+.22*cellsNow.b-.06*webs.g);
    float packing=saturate(.64*rimLoad+.48*tumbling+.49*wetWall+.23*mass);
    float seamAir=packing*(.31+.69*fresh)*(.49+.51*upflow)*(1.-.49*retreatingFilm);
    float foldOver=seamAir*patchCore*smoothstep(.16,.66,.82*meniscusWeb+.35*beading+.29*knots+.32*breath);
    float scatter=saturate(tornFilm+strings+rimCast*(.42+.85*meniscusWeb));
    float hydrated=saturate(scatter*(.812+.33*patchCore)+foldOver*(.40+.44*crust+.17*floc));
    localSuds=lerp(localSuds,hydrated,channelWeight*(1.-smoothstep(.012,.078,fragmentScale)));
}