// RangeZ is the axial scene depth in cm, not the length of the dive ray.
// HDR input stays pre-exposed. Only incoming sky and new path radiance
// require exposure. A dry pixel is returned unchanged.
float2 screen=GetViewportUV(Parameters);
float2 focal=float2(ResolvedView.ViewToClip[0][0],ResolvedView.ViewToClip[1][1]);
// Off centre while more is drawn below the picture than is shown.
float2 centre=float2(ResolvedView.ViewToClipNoAA[2][0],ResolvedView.ViewToClipNoAA[2][1]);
float2 screenRay=((screen-.5)*float2(2.,-2.)-centre)/focal;
float3 axis=ResolvedView.ViewForward;
float3 east=ResolvedView.ViewRight;
float3 north=ResolvedView.ViewUp;
float3 trace=normalize(axis+east*screenRay.x+north*screenRay.y);
float3 sun=normalize(Sunward);
float3 here=LensPosition.xyz;
float covered=saturate(Enclosure.x);
float pool=saturate(Enclosure.y);
float nearWorks=saturate(Enclosure.z);
float innerWindow=covered*pool;
float height=WakeLevel.x-here.z;
float incline=trace.z-dot(trace.xy,WakeLevel.yz);
// An aperture, not a global fade. The last part of the window to clear
// is at its lower rim. Use the same tangent plane as the swimming eye.
float2 pane=here.xy+.108*trace.xy;
float2 rimUV=mul(float2x2(.84,-.54,.54,.84),pane);
float eddy=.0047*sin(78.*rimUV.x+19.*rimUV.y+3.16*Clock)
          +.0031*sin(46.*rimUV.y-31.*rimUV.x-.91*Clock)+.0023*cos(174.*rimUV.y+133.*rimUV.x+5.9*Clock);
float aperture=height-.108*incline+eddy;
float meniscus=(1.-smoothstep(.0,.018,abs(aperture)))*(1.-smoothstep(.078,.110,abs(height)));
float toBody=clamp(.01*RangeZ.r/max(.24,dot(trace,axis)),.018,140.);
float2 gbufferUV=ViewportUVToSceneTextureUV(screen,PPI_SceneDepth);
float shading=SceneTextureLookup(gbufferUV,PPI_ShadingModelID,false).r;
float crestHit=abs(shading-SHADINGMODELID_SINGLELAYERWATER)<.25?1.:0.;
float3 physicalHit=here+trace*toBody;
// The front surface can pass behind the near plane before the whole
// glass leaves the wave. In those pixels Air is the *bare* bed, not a
// dry view through rendered water. Keep its full optical return. Never
// apply this correction to the hull, our hands or a real water face.
float waterBehind=(1.-crestHit)*(1.-covered)*smoothstep(1.3,3.8,toBody)
    *smoothstep(.15,.64,WakeLevel.x-physicalHit.z)*smoothstep(-.110,-.049,height);
float wet=max(waterBehind,smoothstep(-.031,.034,aperture))*Optical.y*smoothstep(-.116,-.090,height);
[branch] if(wet<.00001)return Air.rgb;
float zEye=max(.012,height);
// The pupil's tangent plane only describes the near ripple. Extending its
// slope to the horizon can put a strip of sky *behind* the first wave.
// Use mean sea at range; the first real intersection with a crest wins.
float planeRange=zEye/max(.0001,trace.z);
float toRoof=min(140.,zEye/max(.0001,lerp(incline,trace.z,smoothstep(.11,.82,planeRange))));
float rim=smoothstep(-.11,.07,physicalHit.z+12.50*innerWindow)*smoothstep(.48,1.12,toBody);
float exits=max(crestHit,max(smoothstep(-.017,.023,trace.z)*smoothstep(-.065,.044,toBody-toRoof),rim));
// There is no open surface in the covered street. The first independent
// waterline starts on the far side of the light trap.
exits*=1.-covered*(1.-pool);
toRoof=lerp(toRoof,min(toRoof,toBody),crestHit);
float pathLength=lerp(toBody,min(toBody,toRoof),exits);
float3 hit=here+trace*pathLength;
float3 halfway=here+.5*pathLength*trace;
float depth=max(0.,-hit.z);
float3 waterSun=float3(sun.xy/1.333,sqrt(1.-dot(sun.xy,sun.xy)/(1.333*1.333)));
float2 drift=float2(.028,-.081)*Clock;
// The atlas marks where the bank exports sand, not the concentration
// along the entire ray. Integrate equal fractions of optical distance,
// so the sample spacing converges when the bottom falls out of view.
float4 column=0.;
float2 freight=0.;
float sedimentMass=0.,openWater=0.,curl=0.;
float reach=1.-exp(-.099*pathLength);
[unroll] for(int parcel=0;parcel<4;parcel++)
{
    float centre=-log(1.-reach*((float(parcel)+.5)*.25))/.099;
    float3 wetSample=here+trace*centre;
    float2 tideUV=(wetSample.xy+float2(2048.,1792.))/float2(4096.,2048.);
    float4 cell=Texture2DSampleLevel(Chart,ChartSampler,saturate(tideUV),.46+.039*centre);
    float basin=smoothstep(8.,27.,29.*cell.r*cell.r);
    float2 meander=Texture2DSampleLevel(FilmFlow,FilmFlowSampler,.017*wetSample.xy+drift*.032,2.1+.071*centre).rg-.5;
    float roll=Texture2DSampleLevel(Rafts,RaftsSampler,float2(.033,.016)*wetSample.xy+.083*meander-drift*.19+.032*wetSample.z,2.7+.13*centre).g;
    float scour=smoothstep(.17,.8,roll);
    sedimentMass+=.25*cell.a*(.12+.88*basin)*(.22+.78*scour);
    column+=.25*cell;
    freight+=.25*meander;
    openWater+=.25*basin;
    curl+=.25*scour;
}
float suspended=saturate(sedimentMass*(1.-covered));
// Sand released at the free lip. Integrate two streaked gravity currents
// in the world frame, clipped to the actual receiver. Keep fine slip and
// slow entrained silt moving at different rates; no camera-facing quads.
float fallingSand=0.,raceWash=0.;
float2x2 weirAxes=float2x2(-.92718385,-.37460659,.37460659,-.92718385);
float3 origin=float3(mul(weirAxes,here.xy+float2(544.,785.)),here.z+12.5);
float3 course=float3(mul(weirAxes,trace.xy),trace.z);
float dropOff=nearWorks*smoothstep(7.,13.,-here.z)*smoothstep(-27.,-15.,origin.x)
    *(1.-smoothstep(-1.,7.,origin.x))*(1.-smoothstep(8.,18.,abs(origin.y)));
// Test the *ray*, not the observer. From behind the lock we can still
// see the lit sediment through the mouth. The moving lip itself is
// outside the roof; a shorter ray into a jamb cannot intersect it.
float sandRange=0.,sandDepth=0.;
float width=min(pathLength,28.);
[branch] if(nearWorks>.001 && min(origin.x,origin.x+width*course.x)<-1.)
{
    float flowStep=width/16.;
    [loop] for(int sheet=0;sheet<16;sheet++)
    {
        float at=(float(sheet)+.5)*flowStep;
        float3 v=origin+at*course;
        float h=-v.z;
        float flight=max(0.,h-2.95);
        float reachX=-7.55-2.06*sqrt(.13+flight)-.175*flight;
        float2 ribbon=float2(v.y+.29*v.x,v.z+Clock*1.17);
        float2 whorl=Texture2DSampleLevel(Granules,GranulesSampler,ribbon*float2(.21,.092),2.2+.07*at).rg-.5;
        float2 breaks=Texture2DSampleLevel(Rafts,RaftsSampler,ribbon*float2(.15,.021)+whorl*.053,2.4+.081*at).rg;
        float lane=v.y+.14*flight+.88*whorl.x+.24*sin(.77*h+Clock*.49);
        float sides=exp(-pow(abs(lane-4.9)/(1.11+.072*flight),2.))+.72*exp(-pow(abs(lane+5.25)/(1.50+.041*flight),2.));
        float thin=.47*exp(-pow(abs(lane-.98)/.74,2.));
        float slab=(v.x-reachX+1.47*whorl.y-.26*sin(lane*2.7))/(1.48+.135*flight);
        float pour=smoothstep(1.53,3.38,h)*(1.-smoothstep(21.,45.,h));
        float veil=exp(-slab*slab)*pour*(sides+thin);
        float crest=exp(-pow(abs(v.z+2.99+.39*sin(v.y*.73))/.62,2.))*smoothstep(-10.,-7.5,v.x)*(1.-smoothstep(-6.5,-1.7,v.x));
        // Bed-load slips through slots in the lip. The fine threads
        // accelerate out of the lip while the suspended flank lags.
        float2 streamUV=float2(lane+.12*whorl.y,sqrt(.46+flight)-Clock*.7);
        float2 strands=Texture2DSampleLevel(Granules,GranulesSampler,streamUV*float2(.85,.31),1.85+.11*at).gb;
        float tow=smoothstep(.33,.64,.59*strands.x+.41*breaks.g);
        float suspendedLoad=(.26+.73*tow+.61*pow(strands.y,2.))*(.39+1.1*breaks.g);
        // The narrow strands move with the grain front, not with the
        // slower lateral eddies. Let the individual fans break apart.
        suspendedLoad*=lerp(.45,1.43,smoothstep(.25,.68,.67*strands.y+.33*breaks.r));
        // A rolling flank entrains clear water and folds it back into
        // the settling core. The slower, coarser shear breaks vertical
        // bands without tying their phase to the camera or frame rate.
        float2 slipUV=float2(v.y+.21*v.x+.49*whorl.y,v.z+Clock*.84+.68*whorl.x);
        float2 tumble=Texture2DSampleLevel(Granules,GranulesSampler,slipUV*float2(.33,.24),2.7+.13*at).rg;
        suspendedLoad*=lerp(.32,1.64,smoothstep(.29,.71,.67*tumble.r+.33*tumble.g));
        float loadAt=(veil+.82*crest*(sides+thin))*suspendedLoad*flowStep*exp(-.047*at);
        loadAt*=1.-smoothstep(-2.2,-1.,v.x);
        fallingSand+=loadAt;
        sandRange+=loadAt*at;
        sandDepth+=loadAt*max(0.,12.5-v.z);
    }
    float invMass=1./max(.0001,fallingSand);
    sandRange*=invMass;
    sandDepth*=invMass;
    fallingSand=nearWorks*(1.-exp(-1.04*fallingSand));
}
// A brief transverse discharge in the street. Scour stops at the changed
// liner; the far side remains settled. The next surge peels towards -X.
[branch] if(covered>.001 && origin.x>14. && origin.x<59.)
{
    [unroll] for(int bedCell=0;bedCell<6;bedCell++)
    {
        float t=(float(bedCell)+.5)*min(9.,pathLength)/6.;
        float3 v=origin+course*t;
        float bay=(v.x-31.8)/9.6;
        float key=floor(bay+.42);
        float phase0=frac(Clock*.081+.32*key);
        float draw=(bay-key)*9.6+phase0*3.1;
        float rev=1.-2.*frac(.5*abs(key))*2.;
        float slot=smoothstep(.04,.31,phase0)*(1.-smoothstep(.58,.88,phase0));
        float2 lace=Texture2DSampleLevel(Rafts,RaftsSampler,float2(v.x+Clock*.34,v.y-v.z)*.22,2.42+.13*t).rg;
        float above=v.z+2.32+.14*(rev*v.y-1.6)+.14*(lace.r-.5);
        float run=exp(-above*above*10.4-abs(draw-.76)*.79-abs(rev*v.y-1.45)*1.45);
        raceWash+=float(key>=0. && key<3.)*run*slot*lace.g*min(9.,pathLength)/6.;
    }
    raceWash=saturate(raceWash);
}
suspended=saturate(suspended+.15*fallingSand+.32*raceWash);
float clearBlue=lerp(openWater,1.,.51*smoothstep(11.,42.,pathLength));
// Two separate optical paths: colour absorbed along the light's way down
// and along the viewer's way back. The coefficients of the scattered term
// are NOT the ones that govern direct transmission.
float3 waterK=lerp(float3(.235,.069,.056),float3(.249,.066,.039),clearBlue);
float3 returnK=lerp(float3(.249,.113,.101),float3(.286,.095,.075),clearBlue);
returnK+=suspended*float3(.162,.233,.251);
returnK=lerp(returnK,float3(.152,.091,.077)+suspended*.14,covered*.86);
float3 transmit=exp(-pathLength*returnK);
float3 down=exp(-waterK*depth/max(.6,waterSun.z));
float3 sunlit=exp(-waterK*max(.0,-halfway.z));
float solar=pow(saturate(dot(trace,waterSun)),16.);
float3 mist=lerp(float3(239.,991.,1124.),float3(27.,343.,713.),clearBlue);
mist=lerp(mist,float3(510.,1154.,1032.),suspended*.84);
float3 veilK=lerp(float3(.143,.114,.139),float3(.096,.081,.090),clearBlue)+suspended*.171;
// Integrate exp(-K*s) * downwelling(eye.z + s*ray.z) along the
// column. A midpoint sample would darken the *near* haze in long,
// downward rays, leaving a black shelf just below the horizon.
float3 topLight=exp(-waterK*max(.0,-here.z));
float3 endLight=exp(-waterK*max(.0,-hit.z)-veilK*pathLength);
float3 extinction=veilK-waterK*trace.z;
float3 integral=(topLight-endLight)*extinction/max(.00000001,extinction*extinction);
float3 midLight=sunlit*exp(-veilK*pathLength*.5)*pathLength;
float3 veiling=mist*veilK*lerp(midLight,max(0.,integral),smoothstep(.0005,.003,abs(extinction)));
float3 skyFill=float3(.063,.117,.144)*exp(-depth*float3(.155,.057,.032));
float hdr=View.PreExposure*SkyPower;
float3 received=Air.rgb;
// Small, isolated bending at the wet edge. Reproject only inside the
// moving meniscus; don't distort the whole frame when the port dries.
[branch] if(meniscus>.0001)
{
    float2 slip=float2(eddy*.79,.0085*sin(26.*rimUV.x+1.6*Clock)+.96*aperture);
    float2 displaced=clamp(screen+slip*meniscus,.001,.999);
    float2 lensUV=ViewportUVToSceneTextureUV(displaced,PPI_PostProcessInput0);
    received=lerp(received,SceneTextureLookup(lensUV,PPI_PostProcessInput0,true).rgb,meniscus);
}
// Looking DOWN from air into the pool, SingleLayerWater has already
// refracted and integrated the submerged floor. It isn't the underside
// of the roof. Applying internal reflection here blacks out the lower
// window until the water mesh passes behind the 3 cm near plane.
float entering=innerWindow*crestHit*(1.-smoothstep(-.13,-.012,incline))
              *(1.-smoothstep(-.005,.024,height));
float3 floodedPane=received;
// The fast receiver, refracted backwards to a wave entry point. The
// pressure bank is sampled in its own moving basis at measured depths.
float2 at=hit.xy+waterSun.xy*depth/waterSun.z;
float2x2 heading=float2x2(.469472,-.882948,.882948,.469472);
float2 bxy=mul(heading,at+float2(1.46,3.98));
bxy+=.047*sin(float2(.944*bxy.y-1.42*bxy.x,1.08*bxy.x+.26*bxy.y)+float2(.26,-.33)*Clock);
float2 offset=frac(bxy*.46)*(240./4096.);
float frame=frac(.1468418*Clock+.791)*256.;
float2 pair=fmod(floor(frame)+float2(0.,1.),256.);
float2 uvA=(float2(fmod(pair.x,16.),floor(pair.x/16.))*256.+8.)/4096.+offset;
float2 uvB=(float2(fmod(pair.y,16.),floor(pair.y/16.))*256.+8.)/4096.+offset;
float lod=clamp(log2(max(.01,pathLength*165.*View.ViewSizeAndInvSize.z))+.22,.14,2.7);
float4 one=Texture2DSampleLevel(Focus,FocusSampler,uvA,lod);
float4 two=Texture2DSampleLevel(Focus,FocusSampler,uvB,lod);
float4 caustic=10.5625*lerp(one*one,two*two,frac(frame));
float3 dials=smoothstep(float3(.13,.30,.56),float3(.30,.56,.90),depth.xxx);
float flux=caustic.r+dot(caustic.gba-caustic.rgb,dials);
// The inshore near bed already has its own focused irradiance.
float outer=smoothstep(5.,17.,-here.y)+.05;
float focusAmount=saturate(outer)*.66*smoothstep(.09,.43,depth)*exp(-.105*depth-.023*pathLength);
float sunlight=lerp(1.,clamp(.32+.68*flux,.39,3.6),focusAmount);
// Recover some lower-hemisphere irradiance at short range. In the
// shallows the returning field is warmer than the open water behind it.
// The above-water key strikes nearly tangentially. Fill the missing
// refracted lobe on upward faces in proportion to *their own* diffuse
// reflectance. Do not lift black rubber or the underside of a shelf.
float3 pigment=SceneTextureLookup(gbufferUV,PPI_DiffuseColor,false).rgb;
float3 receiver=SceneTextureLookup(gbufferUV,PPI_WorldNormal,false).xyz;
float facet=saturate(dot(receiver,waterSun));
float3 fluxBed=hdr*(float3(63.,82.,73.)+pigment*float3(2580.,2140.,1710.)*(.18+.82*facet))
               *down*(.52+.44*clamp(flux,.26,2.9));
// Separate the share of the already shaded receiver lit from the hand.
// The hand light takes the short path. It neither passes through the
// moving surface nor picks up its caustics. Never draw a decal on a miss.
// Light falls away behind the sill before the swimmer crosses it. A ray
// into the passage has a sunlit part and a shaded part. The reveal blocks
// the bed return first; sunlight in front of it still lights the pour.
float3 portHit=origin+course*pathLength;
float portal=nearWorks*(1.-smoothstep(3.9,5.7,abs(portHit.y)))
    *smoothstep(-2.2,-.4,-portHit.z+5.25)*smoothstep(6.,11.,-here.z);
float soffit=max(covered,portal*smoothstep(-5.4,-1.7,portHit.x));
float portalLength=max(0.,-4.1-origin.x)/max(.001,course.x);
float portalRay=soffit*smoothstep(.03,.31,course.x)*exp(-.151*portalLength);
float3 streetLight=lerp(float3(.69,.77,.81),float3(.78,.89,.87),pool);
float3 solarPass=lerp(sunlight*(down*float3(.97,.98,1.01)+skyFill),streetLight,soffit);
// Form the projected intensity from the same aperture and normalised
// flux as the physical spot. Work light keeps its soft shoulder in silt.
float beamGain=.005478105/max(.005478105,1.-Optical.x);
float fogEdge=Optical.x-.0025219;
float3 lampShare=0.;
[branch] if(Optical.z>.001 && exits<.5)
{
    float3 lampStep=hit-LampStart.xyz;
    float lampDistance=max(.018,length(lampStep));
    float3 lampDir=lampStep/lampDistance;
    float aim=saturate((dot(lampDir,LampRay.xyz)-Optical.x)/max(.0039,.99844076-Optical.x));
    float pointIrradiance=62173.*beamGain*Optical.z*aim*aim*saturate(-dot(receiver,lampDir))/max(.022,lampDistance*lampDistance);
    float3 incident=View.PreExposure*pointIrradiance*.31831*pigment*float3(1.,.947,.836);
    // At full occlusion this term can only re-weight the radiance the
    // movable, shadow-casting lamp actually put into the viewport.
    float3 bound=min(incident,received);
    lampShare=bound*(exp(-waterK*lampDistance)-solarPass);
}
received=received*solarPass+lampShare;
received+=fluxBed*exp(-.055*pathLength)*smoothstep(.13,.74,depth)*(1.-exits)*(1.-soffit);
// Look through a rippling surface, or into its mirror from the outside of
// Snell's window. Fresnel's critical angle is evaluated about each facet.
[branch] if(exits>.001 && innerWindow<.001)
{
    float2 xy=here.xy+trace.xy*toRoof;
    float veer=.71*sin(.324*xy.y+.251*xy.x+.471*Clock)+.49*cos(.601*xy.x-.12*xy.y-.63*Clock);
    float2 windXY=xy+float2(.072*veer+.061*sin(.71*xy.x+.14*xy.y),.089*sin(.55*xy.x-.12*Clock)+.072*sin(.79*xy.y+.31*xy.x));
    float phase=frac(Clock*.125)*256.;
    float2 ticks=fmod(floor(phase)+float2(0.,1.),256.);
    float2 tc=frac(windXY/3.)*(240./4096.);
    float2 a0=(float2(fmod(ticks.x,16.),floor(ticks.x/16.))*256.+8.)/4096.+tc;
    float2 a1=(float2(fmod(ticks.y,16.),floor(ticks.y/16.))*256.+8.)/4096.+tc;
    float2 slope=(lerp(Texture2DSampleLevel(Blades,BladesSampler,a0,lod).rg,Texture2DSampleLevel(Blades,BladesSampler,a1,lod).rg,frac(phase))-.5)*.76;
    float4 crest=cos(xy.x*float4(.39,-.88,1.88,-.153)+xy.y*float4(1.48,2.71,3.65,.689)-Clock*float4(3.46,3.09,4.43,2.08)+veer*float4(.47,-.72,.86,0.));
    float2 swell=float2(dot(crest,float4(.00741,-.0088,.01128,-.003978)),dot(crest,float4(.02812,.0271,.0219,.017914)));
    float3 face=normalize(float3(-slope-lerp(WakeLevel.yz,swell*(1.+clearBlue*1.91),smoothstep(.04,.86,toRoof)),1.));
    float incidence=saturate(dot(trace,face));
    float Snell=1.-1.333*1.333*(1.-incidence*incidence);
    float outCos=sqrt(max(.0,Snell));
    float3 outRay=normalize((trace-incidence*face)*1.333+face*outCos);
    float s=(1.333*incidence-outCos)/max(1.333*incidence+outCos,.0001);
    float p=(incidence-1.333*outCos)/max(incidence+1.333*outCos,.0001);
    float through=(1.-.5*(s*s+p*p))*smoothstep(-.018,.032,Snell);
    float elev=asin(clamp(outRay.z,0.,1.));
    float angle=atan2(outRay.y,outRay.x)-atan2(sun.y,sun.x);
    float2 vapour=float2(.5+angle*.159154943,1.-elev*.636619772);
    float3 sky=Texture2DSampleLevel(Daylight,DaylightSampler,vapour,min(4.,2.+lod)).rgb;
    float r=length(outRay-sun);
    float3 flash=float3(1.,.764,.445)*(.014/(.00038+r*r)+66.*exp(-r*r*2000.));
    float3 fromAir=hdr*2300.*(sky+flash)*float3(.90,.95,1.);
    // Reproject visible cliffs, hull and limbs, never clamp an off-screen
    // projection to the nearest pixel. The same sky is the far boundary.
    float facing=dot(axis,outRay);
    float2 uv=.5+float2(.5,-.5)*(focal*float2(dot(east,outRay),dot(north,outRay))/max(.05,facing)+centre);
    float2 border=min(uv,1.-uv);
    float available=smoothstep(.004,.033,min(border.x,border.y))*step(.15,facing);
    [branch] if(available>.001 && through>.001)
    {
        float2 depthUV=ViewportUVToSceneTextureUV(saturate(uv),PPI_SceneDepth);
        float dz=.01*SceneTextureLookup(depthUV,PPI_SceneDepth,false).r/max(.21,facing);
        float2 airUV=ViewportUVToSceneTextureUV(saturate(uv),PPI_PostProcessInput0);
        float3 inland=SceneTextureLookup(airUV,PPI_PostProcessInput0,true).rgb;
        fromAir=lerp(fromAir,inland,available*smoothstep(toRoof-.05,toRoof+.1,dz)*(1.-smoothstep(2300.,3800.,dz)));
    }
    float3 mirror=reflect(trace,face);
    // Trace the other half of the path. Fit to the actual metre chart,
    // then project the return into the camera where that point is visible.
    // For a miss use attenuated benthic light, not a solid teal ceiling.
    float sink=max(.035,-mirror.z);
    float mirrorPath=min(54.,max(.5,29.*column.r*column.r)/sink);
    float3 mirrorHit=float3(xy,0.)+mirrorPath*mirror;
    float2 mapUV=(mirrorHit.xy+float2(2048.,1792.))/float2(4096.,2048.);
    float4 seafloor=Texture2DSampleLevel(Chart,ChartSampler,saturate(mapUV),.47);
    float metres=max(.55,29.*seafloor.r*seafloor.r);
    mirrorPath=lerp(54.,min(54.,metres/sink),smoothstep(.015,.155,-mirror.z));
    mirrorHit=float3(xy,0.)+mirrorPath*mirror;
    float2 pattern=mirrorHit.xy+waterSun.xy*metres/waterSun.z;
    float2 rock=Texture2DSampleLevel(Granules,GranulesSampler,.105*pattern,min(5.,lod+.086*mirrorPath)).gb;
    float thallus=smoothstep(.19,.74,seafloor.b+.44*(rock.x-.5));
    float3 sandReturn=lerp(float3(1395.,1184.,853.),float3(188.,237.,127.),thallus);
    float2 weave=mul(heading,pattern)+float2(.091,-.064)*Clock;
    float3 rays=Texture2DSampleLevel(Rafts,RaftsSampler,weave*float2(.285,.18),min(5.,.66+lod+.076*mirrorPath)).rgb;
    float glitter=.48+.51*rock.y+.69*smoothstep(.34,.75,rays.g);
    float3 fromBelow=hdr*sandReturn*glitter;
    float3 link=mirrorHit-here;
    float axial=dot(link,axis);
    float2 projection=.5+float2(.5,-.5)*(focal*float2(dot(link,east),dot(link,north))/max(.05,axial)+centre);
    float2 distanceIn=min(projection,1.-projection);
    float visible=smoothstep(.02,.11,min(distanceIn.x,distanceIn.y))*smoothstep(.16,.36,axial)*(1.-smoothstep(8.,18.,mirrorPath));
    [branch] if(visible>.001)
    {
        float2 reflectedDepth=ViewportUVToSceneTextureUV(saturate(projection),PPI_SceneDepth);
        float distanceHit=.01*SceneTextureLookup(reflectedDepth,PPI_SceneDepth,false).r;
        float3 returning=here+link*(distanceHit/max(.05,axial));
        float terrain=(1.-smoothstep(.17,.61,abs(distanceHit-axial)/max(.4,axial)))*smoothstep(.04,.31,-returning.z);
        float2 reflectedUV=ViewportUVToSceneTextureUV(saturate(projection),PPI_PostProcessInput0);
        float3 realBed=SceneTextureLookup(reflectedUV,PPI_PostProcessInput0,true).rgb;
        fromBelow=lerp(fromBelow,realBed*glitter,terrain*visible*.83);
    }
    float3 reflected=fromBelow*exp(-mirrorPath*returnK-waterK*metres/waterSun.z);
    reflected+=hdr*mist*(1.-exp(-mirrorPath*veilK))*(.75+.12*freight.y+.15*saturate(-mirror.z));
    received=lerp(received,lerp(reflected,fromAir,through),exits);
}
[branch] if(innerWindow>.001 && exits>.001)
{
    // Sample the enclosed room, not the daylight dome. Above the critical
    // angle the dark underside of the quay reflects back toward the eye.
    float2 w=screen+float2(1.,-1.)*WakeLevel.yz*.041;
    float2 uvInside=ViewportUVToSceneTextureUV(clamp(w,.002,.998),PPI_PostProcessInput0);
    float3 vault=SceneTextureLookup(uvInside,PPI_PostProcessInput0,true).rgb;
    float open=smoothstep(.616,.701,dot(normalize(float3(-WakeLevel.yz,1.)),trace));
    float3 ceiling=lerp(vault*float3(.065,.14,.16),vault,open);
    received=lerp(received,ceiling,innerWindow*exits);
}
// Integrate in optical distance, not uniform steps stretching all the
// way to the seabed. The near shaft should keep its footprint while a
// distant animal crosses the same ray. Smooth unresolved capillaries.
float shafts=0.;
float inverseLength=clamp(veilK.g-waterK.g*trace.z,.065,.37);
float throughPath=1.-exp(-inverseLength*pathLength);
[unroll] for(int j=0;j<6;j++)
{
    float along=-log(1.-throughPath*((float(j)+.5)/6.))/inverseLength;
    float3 q=here+trace*along;
    float2 uv=q.xy-waterSun.xy*q.z/waterSun.z+drift*.31;
    float2 folds=Texture2DSampleLevel(Granules,GranulesSampler,mul(heading,uv)*float2(.037,.105),2.75+.142*along).rg;
    shafts+=smoothstep(.31,.77,folds.x*.66+folds.y*.34)/6.;
}
veiling*=.84+.285*shafts+solar*(.21+.53*shafts)+.135*trace.z;
// At the escarpment the drop no longer returns light from the bed.
// Occlude the sky term with rock rather than tinting the lamp or hand.
float gulf=smoothstep(.02,.84,-trace.z)*smoothstep(3.,19.,pathLength);
veiling*=1.-dropOff*lerp(.59,.963,gulf);
// Suspended matter within the light trap sees only reflected skylight.
// Retain the directional scatter of the local lamp as a separate integral.
float3 vaultMist=lerp(float3(.16,.83,1.12),float3(1.07,5.4,7.34),pool);
veiling=lerp(veiling,vaultMist*(1.-exp(-pathLength*.11)),max(covered,portalRay));
float3 lightPath=0.;
[branch] if(Optical.z>.001)
{
    float3 beam=normalize(LampRay.xyz);
    float3 delta=LampStart.xyz-here;
    // Clip the ray analytically to the emitter before integrating. In
    // inverse metres u, the direction from the lamp is trace-u*delta.
    // The emitter is off the eye axis, so the two roots enclose a single
    // interval. Uniform sampling of the whole ocean showed as bright discs.
    float cone2=fogEdge*fogEdge;
    float lipProjection=dot(delta,beam);
    float rayProjection=dot(trace,beam);
    float coneA=max(.00001,cone2*dot(delta,delta)-lipProjection*lipProjection);
    float coneB=cone2*dot(trace,delta)-rayProjection*lipProjection;
    float coneC=rayProjection*rayProjection-cone2;
    float coneHalf=sqrt(max(0.,coneB*coneB+coneA*coneC));
    float endR=max(1./max(.47,min(pathLength,12.)),(coneB-coneHalf)/coneA);
    float startR=min(1./.47,(coneB+coneHalf)/coneA);
    float extentR=max(0.,min(startR,rayProjection/max(.00001,lipProjection))-endR);
    [branch] if(extentR>0.)
    {
        [unroll] for(int beamCell=0;beamCell<8;beamCell++)
        {
            float sampleAt=1./(endR+extentR*(float(beamCell)+.5)/8.);
            float3 pointOnBeam=sampleAt*trace-delta;
            float alongBeam=max(.038,length(pointOnBeam));
            float common=smoothstep(fogEdge,.9987,dot(pointOnBeam,beam)/alongBeam);
            float area=sampleAt*sampleAt*extentR/max(.026,alongBeam*alongBeam);
            lightPath+=exp(-sampleAt*returnK-alongBeam*waterK)*area*common;
        }
        lightPath*=View.PreExposure*Optical.z*beamGain*(.8+.55*curl+1.4*suspended)*float3(13.,31.,35.)/8.;
    }
}
// Local, sparse floc in suspension. A set of three orthogonal stacks of
// moving particle planes avoids both camera-locked speckle and a wall of
// aligned points. Position, density and occlusion are in world metres.
float3 driftEye=here+float3(-.028,.011,.014)*Clock;
float3 flecks=0.;
[unroll] for(int side=0;side<3;++side)
{
    float3 start=side==0?driftEye:side==1?driftEye.yzx:driftEye.zxy;
    float3 ray=side==0?trace:side==1?trace.yzx:trace.zxy;
    float incidenceWeight=smoothstep(.18,.62,abs(ray.z));
    float jump=ray.z<0.?-1.:1.;
    float layer=floor((start.z-.117*side)/.65)+step(0.,ray.z);
    [unroll] for(int k=0;k<4;++k)
    {
        float plane=layer+jump*k;
        float travel=(plane*.65+.117*side-start.z)*jump/max(.06,abs(ray.z));
        float2 cell=(start.xy+travel*ray.xy)*9.31+float2(3.43,-4.73)*plane;
        float3 seed=frac(float3(floor(cell),plane+7.*side)*float3(.1031,.1030,.0973));
        seed+=dot(seed,seed.yzx+33.33);
        float3 grain=frac((seed.xxy+seed.yzz)*seed.zyx);
        float2 delta=(frac(cell)-(.07+.86*grain.xy))*.10741;
        float radius=.00051+.00131*grain.z*grain.z;
        float blur=max(radius,.83*travel*View.ViewSizeAndInvSize.z);
        float active=smoothstep(.13,.39,travel)*(1.-smoothstep(2.8,4.6,travel))*smoothstep(0.,.04,pathLength-travel);
        active*=incidenceWeight*smoothstep(.67-.36*suspended,.85-.23*suspended,grain.z);
        float alpha=active*exp(-dot(delta,delta)/(blur*blur))*radius*radius/(blur*blur);
        flecks+=alpha*float3(497.,536.,498.)*exp(-returnK*travel)*(1.-.94*covered);
    }
}
float3 wetLight=received*transmit+veiling*hdr+lightPath+hdr*flecks*sunlit;
float fallout=1.-exp(-.073*pathLength);
// Sediment is a sunlit receiver, not an emitter attached to the eye.
// Account for both paths at the centre of mass of the occupied samples.
float3 sandPath=hdr*float3(2430.,2220.,1550.)*exp(-waterK*sandDepth/max(.6,waterSun.z)-returnK*sandRange);
// Diffuse downwelling skylight reaches the calcium grains along a
// shorter path than the low sun. Resolve the visible upstream face:
// it scatters towards us *before* transit through the loaded core.
// The long return through the lock sees only the unresolved column.
float3 forwardSky=exp(-waterK*sandDepth-returnK*sandRange);
float grainFace=exp(-.009*sandRange*sandRange)*smoothstep(.03,.61,fallingSand);
// The exposed carbonate fraction is much paler than the silt. Give it
// its own diffuse albedo, not the blue of the encircling water or the
// exposure of the eye. Both sky and lamp still attenuate with distance.
float3 carbonate=float3(.83,.71,.46);
// Subpixel grains are already integrated above. Resolve small knots
// of those grains moving through the upper few metres of the fan. Four
// fixed cuts in world space slip past one another. Bright aggregates
// have a shadow side; their projected area fades below the pixel size.
float granular=0.;
[branch] if(fallingSand>.003 && sandRange<13. && abs(course.x)>.16)
{
    [unroll] for(int bankCut=0;bankCut<4;bankCut++)
    {
        float cutX=-8.72-1.28*bankCut;
        float cutDistance=(cutX-origin.x)/course.x;
        float3 frontPoint=origin+course*cutDistance;
        float cutDepth=max(0.,-frontPoint.z-2.95);
        float meanX=-7.55-2.06*sqrt(.13+cutDepth)-.175*cutDepth;
        float crestWeight=exp(-.30*(cutX-meanX)*(cutX-meanX))*smoothstep(1.7,3.8,-frontPoint.z);
        float frontRay=smoothstep(.27,1.32,cutDistance)*(1.-smoothstep(8.,13.,cutDistance));
        frontRay*=smoothstep(0.,.26,pathLength-cutDistance)*smoothstep(.16,.4,abs(course.x));
        float fallTime=frontPoint.z+Clock*(.82+.19*bankCut);
        float swirl=.065*sin(3.21*fallTime+.58*frontPoint.y+bankCut)+.12*sin(2.6*frontPoint.y-.67*fallTime);
        float2 bankSize=float2(.051,.069);
        float2 flowCells=float2(frontPoint.y+swirl,fallTime+.23*swirl)/bankSize;
        float3 saltation=frac(float3(floor(flowCells),3.7*bankCut)*float3(.1031,.103,.0973));
        saltation+=dot(saltation,saltation.yzx+33.33);
        float3 chip=frac((saltation.xxy+saltation.yzz)*saltation.zyx);
        float2 pocket=(frac(flowCells)-(.22+.56*chip.xy))*bankSize;
        float cone=.0031+.0068*chip.z*chip.z;
        float footprint=max(cone,cutDistance*View.ViewSizeAndInvSize.z);
        float2 downwind=pocket*float2(1.,.72);
        float2 lee=downwind-float2(.36,-1.62)*footprint;
        float feather=exp(-dot(downwind,downwind)/(footprint*footprint));
        float shadeKnot=exp(-.77*dot(lee,lee)/(footprint*footprint));
        granular+=crestWeight*frontRay*(feather-.66*shadeKnot)*cone*cone/(footprint*footprint);
    }
    granular*=smoothstep(.003,.22,fallingSand)*(1.-smoothstep(9.,13.,sandRange));
}
float sandPower=clamp(1.+1.81*granular,.24,2.38);
sandPath+=hdr*(63500.*.31831)*carbonate*forwardSky*grainFace*sandPower;
float3 intervening=1.-exp(-veilK*sandRange);
sandPath+=hdr*mist*topLight*intervening*(1.-covered);
wetLight=lerp(wetLight,sandPath,.94*fallingSand*(.68+.32*fallout));
wetLight+=raceWash*(lightPath*.59+float3(28.,33.,24.)*hdr);
wetLight=lerp(wetLight,floodedPane,entering);
wetLight*=1.-.17*meniscus;
return lerp(Air.rgb,max(float3(0.,0.,0.),wetLight),wet);
