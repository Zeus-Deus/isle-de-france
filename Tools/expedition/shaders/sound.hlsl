// Physical structure remains in the seabed. The sediment occupies the upper
// part of the column, advected away from land. A transverse depression in
// the plume is uncovered intermittently. There is no view or objective gate.
float2 chute=xy-float2(-445.,-761.);
float2 streamUV=float2(chute.x+.231*chute.y,chute.y);
// Silt hangs in clouds: nothing in it is finer than half a metre. A drift
// that turns faster than one metre per metre folds the chart over itself and
// draws rings like wood grain, so bend it with long waves only. Ease between
// texels, which are wide here, and give way to the usual mips far off.
float2 eddyUV=streamUV*float2(.0091,.0036)+float2(.0007,.0094)*Clock;
float2 meander=float2(3.1*sin(.071*streamUV.y+1.3*sin(.043*streamUV.x)+.05*Clock),
                      4.2*sin(.057*streamUV.x-.9*sin(.031*streamUV.y)-.04*Clock));
float2 fallUV=(streamUV+meander)*float2(.064,.012)+float2(-.007,.056)*Clock;
float2 siltStep=max(abs(ddx(streamUV)),abs(ddy(streamUV)));
float eddyLod=max(5.,log2(max(1.,1024.*max(siltStep.x*.0091,siltStep.y*.0036))));
float fallLod=max(6.,log2(max(1.,2048.*max(siltStep.x*.064,siltStep.y*.012))));
float2 eddyCell=eddyUV*32.+.5,fallCell=fallUV*32.+.5;
float2 eddyIn=frac(eddyCell),fallIn=frac(fallCell);
eddyUV=(floor(eddyCell)+eddyIn*eddyIn*(3.-2.*eddyIn)-.5)/32.;
fallUV=(floor(fallCell)+fallIn*fallIn*(3.-2.*fallIn)-.5)/32.;
float4 eddies=Texture2DSampleLevel(Films,FilmsSampler,eddyUV,eddyLod);
float4 falls=Texture2DSampleLevel(Rafts,RaftsSampler,fallUV,fallLod);
float stripes=sin(.178*streamUV.x+.023*streamUV.y+3.6*eddies.r+1.6*falls.g+.07*Clock);
float sediment=columnMap.a*saturate(.72+.21*stripes+.49*(falls.b-.23)+.44*(eddies.r-.37));
float2 cut=float2(dot(chute,float2(.998,.063)),dot(chute,float2(-.063,.998)));
float transverse=abs(cut.y+.011*cut.x*cut.x+6.6*(falls.r-.51)+4.8*(eddies.g-.39));
float shoulderWidth=13.8+3.1*stripes+1.93*sin(.21*cut.x+.4);
float mouth=(1.-smoothstep(27.,36.,abs(cut.x)+5.*(falls.b-.5)))*(1.-smoothstep(shoulderWidth,shoulderWidth+8.,transverse));
float shoulderSilt=smoothstep(17.,21.,transverse)*(1.-smoothstep(25.,37.,transverse))*(1.-smoothstep(23.,44.,abs(cut.x)));
float breach=mouth*Flush;
sediment=saturate(sediment*(1.-breach)+Flush*.42*shoulderSilt);
float weed=smoothstep(.19,.89,columnMap.b+.163*(gale.a-.5)+.086*(b.r-.5));
float drowned=smoothstep(2.3,17.,realDepth);
float3 milk=float3(.000159,.00184,.00211);
float3 brush=float3(.000054,.00061,.00048);
float3 bluePool=float3(.000009,.000214,.00047);
float3 beam=lerp(lerp(milk,brush,weed),bluePool,drowned);
beam=lerp(beam,float3(.000008,.000157,.000763),deepOcean);
float3 dye=lerp(float3(.0057,.00067,.00043),float3(.0081,.00121,.00151),weed);
dye=lerp(dye,float3(.0099,.00311,.00116),drowned);
beam*=.86+.25*wideSea.b+.061*slow.z;
float suspension=smoothstep(.021,.99,sediment);
beam=lerp(beam,float3(.00126,.00363,.00347),suspension);
dye=lerp(dye,float3(.00301,.00107,.00087),suspension);
beam=lerp(beam,float3(.000006,.000093,.000497),breach);
dye=lerp(dye,float3(.0129,.00436,.00137),breach);
Scatter=lerp(Scatter,beam,atSea);
Absorb=lerp(Absorb,dye,atSea);
Bottom=lerp(Bottom,lerp(float3(1.,1.,.98),float3(.47,.52,.48),weed)*(.95-.61*drowned),atSea);
float frothing=saturate(foam*1.14);
float3 bankBlue=lerp(float3(.017,.168,.192),float3(.012,.091,.073),weed);
bankBlue=lerp(bankBlue,float3(.003,.021,.078),drowned);
bankBlue=lerp(bankBlue,float3(.0005,.028,.204),deepOcean);
bankBlue=lerp(bankBlue,float3(.263,.46,.412),suspension);
bankBlue=lerp(bankBlue,float3(.0007,.021,.131),breach);
column=lerp(column,bankBlue,atSea);
Alpha=lerp(Alpha,lerp(.098+.151*deepOcean+.23*suspension+.21*breach,.985,frothing),atSea);
// Integrate each train over its projected footprint. One pixel near the
// horizon can span several whole crests along the view ray, but only a
// fraction of the wavelength across it. Sample unwrapped phase gradients.
float shelfLod=atSea*smoothstep(.34,2.1,pixelWave*.0125);
// Foam coverage is not a normal map. Remove each field's DC component
// before using its variation as small-scale surface relief. Otherwise a
// filtered pixel still sees a permanent tilt towards the sun.
float2 relief=.089*(wideSea.xy-.5)+.176*(gale.rg-float2(.22205,.36631))+.077*(backwash.br-float2(.52984,.50112));
float2 buckling=xy+float2(12.,17.)*(wideSea.xy-.5)+1.2*(gale.gb-.5);
float3 winds=buckling.x*float3(.027,-.116,.061)+buckling.y*float3(.147,.061,.041)-Clock*float3(1.21,1.134,.846);
float3 dxTrain=ddx(winds),dyTrain=ddy(winds);
// Spread directional energy over a short fan. A single infinite crest
// nearly parallel to a grazing ray can otherwise survive as a spoke even
// after its neighbours have completely averaged out.
float2 footprintX=ddx(xy),footprintY=ddy(xy);
float fetched=dot(footprintX,footprintX)+dot(footprintY,footprintY);
float3 visibleTrain=exp2(-.147*(dxTrain*dxTrain+dyTrain*dyTrain)-.00149*fetched);
float3 sweeps=cos(winds)*visibleTrain*float3(.022,.014,.017)*(.66+wideSea.g);
relief+=float2(dot(sweeps,float3(.181,-.884,.830)),dot(sweeps,float3(.984,.465,.558)));
// Long gusts still darken open water when individual facets are subpixel.
float2 seaReach=mul(float2x2(.881,.473,-.473,.881),xy)*float2(.00133,.00079);
float4 catspaw=Texture2DSample(Chop,ChopSampler,seaReach+Clock*float2(-.00087,-.00126)+.027*wideSea.gb);
// Ripples disappear long before the metre-scale wave trains. A box-filter
// study of the baked wind fields puts 72% of the combined variance in this
// shorter band. Fit its lost power to the actual metre-space footprint.
float shortLoss=1.-rcp(1.+pow(max(1.e-6,fetched)*8.225,.8125));
float longLoss=1.-dot(visibleTrain*visibleTrain,float3(.43,.27,.30));
float unresolved=max(1.e-6,lerp(longLoss,shortLoss,.72));
relief+=.049*(catspaw.rg-.5)*(1.-visibleTrain.z);
// At low elevations the back of a wave is largely invisible. Weight
// subpixel slopes by projected area. This approximation to the visible
// first moment rotates with the observer, not the sun or the foam map.
float unresolvedSigma=.079*sqrt(unresolved);
float variance=unresolvedSigma*unresolvedSigma;
relief+=inRay.xy*variance*rsqrt(inRay.z*inRay.z+.65*variance);
Nrm=normalize(lerp(Nrm,float3(-relief,1.),shelfLod*.97));
// SLW uses perceptual roughness. Combine the unresolved wave variance
// with the fine wind response in squared microfacet width, not as a
// constant highlight on the horizon. Foam has its own diffuse lobe.
float capillary=.076+.023*drowned+.051*wideSea.a;
float alpha2=capillary*capillary;
// Match the second moment of a GGX lobe truncated at a unit slope. The
// long tails would spread the same central width too far over the lagoon.
float seaWidth=sqrt(sqrt(alpha2*alpha2+variance*(.27+.20*catspaw.a)));
Rough=lerp(Rough,lerp(seaWidth,.48,frothing),atSea);
// Approximate the second camera's polarising screen on reflected light
// alone. Orthogonal at Brewster's angle, retaining glints at grazing angles.
float cosine=saturate(dot(-inRay,Nrm));
float transmitted=sqrt(1.-(1.-cosine*cosine)/1.77689);
float rs=(cosine-1.333*transmitted)/(cosine+1.333*transmitted);
float rp=(1.333*cosine-transmitted)/(1.333*cosine+transmitted);
float analyser=lerp(1.,.71*2.*rp*rp/max(.0001,rp*rp+rs*rs),Analyser);
// Compute the masking correction against the plane, not the already
// biased visible normal. UE's dielectric F90 term treats sub-2% F0 as
// shadowing. A resolved crest needs no correction. Bruneton et al., Eq. 26.
float grazing=saturate(1.+inRay.z);
float planeFresnel=.0204+.9796*pow(grazing,5.);
float effectiveFresnel=.0204+.9796*pow(grazing,5.*exp(-2.69*unresolvedSigma))
                       /(1.+22.7*unresolvedSigma*sqrt(unresolvedSigma));
float shadowing=lerp(1.,saturate(effectiveFresnel/planeFresnel),shelfLod);
// SLW shades an isotropic GGX lobe. Its slope tails can reflect the sun
// from waves several standard deviations steeper than the filtered field.
// Limit the solar part by the density of those half-vector slopes. Sky and
// sun share the same specular pin; estimate their shares before applying
// the bound. Keep the sky response away from the specular direction.
float3 toLight=float3(-sunDirection*cos(Incidence),sin(Incidence));
// Low light goes in through the faces turned towards it, so the lit water
// just under the skin carries the ripples too, where the sky's reflection is
// faint or in shade. At a low angle one looks along the skin and sees sky,
// so there it is only a trace.
float facing=clamp(dot(Nrm,toLight)/(Nrm.z*max(.12,toLight.z)),.25,2.25);
Scatter*=lerp(1.,facing,FaceLight*atSea*(1.-frothing)*lerp(.3,1.,smoothstep(.2,.62,-inRay.z)));
float3 wh=normalize(toLight-inRay);
float nh=max(.01,dot(wh,Nrm));
float tangent2=clamp(1./(nh*nh)-1.,0.,16.);
float ggWidth=seaWidth*seaWidth;
float ggPower=ggWidth*ggWidth;
float sumSlope=tangent2+ggPower;
float tailDensity=ggPower/(3.141593*sumSlope*sumSlope);
float sigma2=variance+alpha2*alpha2;
float slopeDensity=exp(-.5*tangent2/sigma2)/(6.283185*sigma2);
float solarShare=tailDensity/(tailDensity+.024);
float glint=lerp(1.,saturate(slopeDensity/tailDensity),solarShare);
shadowing*=lerp(1.,glint,shelfLod);
float clearSpec=lerp(.125,.167,deepOcean)*analyser*shadowing;
Spec=lerp(Spec,lerp(clearSpec,.303,frothing),atSea);
Glow+=SolarGain*float3(8730.,8610.,8130.)*wakeSkin*(.44+.56*laceTip);
Rough=lerp(Rough,.49,wakeSkin);
Scatter+=float3(.00079,.00161,.00155)*wakeLace;
Alpha=lerp(Alpha,.954,wakeSkin);
// With the eye a hand's breadth above the water, each ripple mirrors a sliver
// of sky or of the needle trees, and they cut the hands beneath into rags.
// Soften and thin the mirror within arm's reach of a swimmer. Standing in
// the shallows or on deck, or from below, it stays as it was.
float eyeOver=-surfaceHit.z;
float swimmersReach=saturate(20.*eyeOver)*(1.-smoothstep(.36,.85,eyeOver))*(1.-smoothstep(.7,2.6,length(surfaceHit)));
Rough=max(Rough,SoftNear*swimmersReach);
Spec*=1.-FaintNear*swimmersReach;
// The engine scatters sunlight once, so water in a shadow has only the sky and
// turns to flat ink. Light also wanders in sideways from the lit sea around
// it. Add that wandering light everywhere; in the sun it is a small part.
float3 dims=max(1.e-5,Scatter+Absorb);
float column0=max(depth,atSea*realDepth);
// Only the water in front of what is seen can glow. A hand just under the
// surface has next to none before it, whatever the depth of the bed.
[branch] if(surfV.z>.02 && surfV.z<7.)
{
    float2 seenUV=.5*float2(ResolvedView.ViewToClip[0][0],-ResolvedView.ViewToClip[1][1])*projected;
    float inFront=.01*MaterialExpressionSceneDepthWithoutWater(ViewportUVToBufferUV(straightUV),1.e8)-surfV.z;
    float carriedOut=visible*(1.-.91*foam)*(1.-liftFilm)*BendRay*permit*ownThick*saturate(inFront/.30);
    float behindIt=.01*MaterialExpressionSceneDepthWithoutWater(ViewportUVToBufferUV(saturate(straightUV+seenUV*carriedOut)),1.e8)-surfV.z;
    // The engine shows the unshifted view where the shifted one is nearer.
    inFront=max(0.,behindIt>0.?behindIt:inFront)*length(surfV)/surfV.z;
    column0=lerp(min(column0,inFront),column0,smoothstep(4.,7.,surfV.z));
}
float3 wander=(Scatter/dims)*(1.-exp(-200.*column0*dims));
Glow+=ShadeFill*SolarGain*float3(520.,508.,476.)*wander*saturate(1.-foam)*saturate(1.-wakeSkin);
return lerp(column,float3(.87,.916,.928),sqrt(foam));
