// Highland lava flows: coarse weathering from elevation and slope, finer breakup
// from two oblique physical charts instead of stretching a top projection over the wall.
float3 mineral=Texture2DSample(Rock,RockSampler,TUV).rgb;
float2 g=Texture2DSample(RockN,RockNSampler,TUV).rg*2.-1.;
float3 m=P*.01;
float3 orient=abs(normalize(cross(ddy(m),ddx(m))));
float2 ab=float2(m.x+.43*m.y,-m.z+.069*m.x);
float2 bc=float2(m.y-.26*m.x,-m.z-.17*m.x);
float3 u=Texture2DSample(Oxide,OxideSampler,ab*float2(.0134,.021)).rgb;
float3 v=Texture2DSample(Oxide,OxideSampler,bc*float2(.017,.024)).rgb;
float3 dust=Texture2DSample(Oxide,OxideSampler,(ab+.31*bc)*.00417).rgb;
float3 lamina=lerp(u,v,smoothstep(.48,.91,orient.x));
float relief=clamp(dot(lamina,float3(5.1,5.6,1.3)),.42,1.62);
float forest=smoothstep(1.115,1.535,Tone.g/max(Tone.r,.004));
float rust=smoothstep(.07,.17,dust.r);
// Minimise red bias on unlit faces: the gold should come from the western
// source. Fine ledges cross vertical runoff on the orthogonal rock charts.
float3 streak=Texture2DSample(Oxide,OxideSampler,ab*float2(.088,.037)+.17*bc*.061).rgb;
float3 seam=Texture2DSample(Oxide,OxideSampler,bc*float2(.054,.109)+ab*.031).rgb;
float lichen=clamp(dot(streak,float3(5.1,5.6,1.3)),.27,1.49);
float flake=clamp(dot(seam,float3(5.1,5.6,1.3)),.19,1.56);
float3 silicate=lerp(float3(.69,.70,.734),float3(.941,.804,.738),rust)*relief;
silicate*=lerp(.58,1.16,.71*lichen+.29*flake);
// Dark basalt through the shadow side of each buttress, weathered strips on
// exposed flow tops. Use a second ash chart crossing the joints to avoid a
// streak of light sandstone from the pale source compression.
float3 column=Texture2DSample(Lava,LavaSampler,ab*float2(.0097,.0146)+.012*bc).rgb;
float3 splinters=Texture2DSample(Lava,LavaSampler,(bc*.069-ab*.034)).rgb;
float crust=smoothstep(.021,.116,dot(lerp(column,splinters,.33),float3(.28,.55,.17)));
silicate*=lerp(float3(.29,.335,.415),float3(.775,.751,.738),crust);
// Rain-darkened, brittle breccia alternates with harder blocks and thin
// oxidised flow tops. Use the actual stratigraphic dip across the buttress,
// broken by vertical drains, not uniform lines on the image or silhouette.
float section=m.z+.064*m.x+19.6*(dust.r-.113)+.081*m.y;
float2 chart=float2(m.x+.21*m.y+.086*m.z,section);
float3 course=Texture2DSample(Lava,LavaSampler,chart*float2(.0051,.0074)+.25).rgb;
float3 lens=Texture2DSample(Oxide,OxideSampler,chart*float2(.013,.029)+.14*course.r).rgb;
float3 fissure=Texture2DSample(Lava,LavaSampler,chart*float2(.019,.0039)+.036*column.rb).rgb;
float lode=dot(course,float3(.53,.42,.05));
float flow=smoothstep(.039,.099,lode+.26*(lens.r-.113)+.28*(dust.r-.122));
float stain=1.-smoothstep(.024,.077,dot(fissure,float3(.41,.49,.10)));
// Rain flows down broken joints. Keep the iron-rich cap discontinuous:
// palaeosols are lenses, not parallel stripes all the way up the wall.
float2 drainage=float2(m.x+.13*m.y-.116*m.z+.39*(course.r-.093),m.z+.31*m.y);
float3 catchment=Texture2DSample(Lava,LavaSampler,drainage*float2(.0084,.00269)-.23).rgb;
float cut=smoothstep(.039,.108,dot(catchment,float3(.45,.44,.11))+.017*(lichen-.95));
float age=saturate(.11+.312*flow+.131*smoothstep(.119,.188,lens.r)-.334*stain+.493*cut);
float3 freshStone=lerp(float3(.51,.68,.94),float3(1.38,1.29,1.23),age);
float3 clay=lerp(float3(.12,.245,.31),float3(.7,.82,.62),smoothstep(.047,.105,lode+.33*(dust.g-.057)));
float climate=smoothstep(.05,.17,lens.r-.075*stain);
float3 base=Tone*mineral;
silicate*=freshStone*(.844+.21*climate)*lerp(.87,1.21,cut);
float3 undergrowth=lerp(float3(.30,.43,.55),float3(.58,.68,.641),smoothstep(.037,.129,dust.g));
undergrowth*=lerp(.46+clay,.96+stain*.16,.47);
// Secondary weathering follows the surveyed drainage *before* lighting.
// A dark, damp interior and a pale, chipped lip occupy different parts of
// each facing. No sun/eye term here; the moving key must find the faces.
float recess=saturate(Drainage.x*(.92+.19*stain+.16*(1.-cut)));
float ridge=saturate(Drainage.y*(.89+.31*flow))*(1.-recess);
float coolCouloir=smoothstep(.04,.98,recess);
float oldRind=saturate(.07+.49*cut+.32*age+.21*lichen);
float cleaved=lerp(.86,1.31,ridge)*(.956+.103*oldRind);
float3 spall=float3(.99,1.,1.035)*cleaved;
spall*=lerp(float3(1.,1.,1.),float3(.535,.61,.695),coolCouloir);
spall=lerp(spall,float3(1.34,1.263,1.17)*(.832+.26*oldRind),ridge);
// Broken, sun-bleached blocks alternate with compact iron-dark seams.
// A real ledge exposes younger rock in mid-course; just increasing
// micro-normal strength would leave that course unreadable from the sea.
float2 terraces=float2(m.x+.17*m.y+.047*m.z,section+.54*(cut-.5));
float3 breccia=Texture2DSample(Lava,LavaSampler,terraces*float2(.0083,.0168)+.072*column.gr).rgb;
float chips=smoothstep(.031,.094,dot(breccia,float3(.31,.52,.17))+.031*(lichen-.69));
float faceRind=smoothstep(.16,.76,.49*chips+.37*age+.21*cut-.11*stain);
// In damp joints the unweathered core remains dark even when exposed:
// cobalt-grey volcanic chips, not pale sandstone across the whole face.
float3 unitColour=lerp(float3(.254,.313,.395),float3(1.405,1.304,1.213),faceRind);
unitColour*=.86+.265*smoothstep(.22,.82,.59*cut+.32*age+.19*ridge);
float activeWall=smoothstep(121.,209.,m.z)*(1.-smoothstep(1030.,1265.,m.y));
silicate*=lerp(float3(1.,1.,1.),spall*unitColour,activeWall);
undergrowth*=1.-.25*coolCouloir;
base*=lerp(silicate,undergrowth*(.36+.27*relief+.37*flake),forest);
// Several overlapping scans can otherwise turn the same patch of fresh
// dark lava nearly non-reflecting. Include the weak diffuse scattering
// of the grey weathering crust; it still needs illumination to show.
float3 crustFloor=float3(.0135,.0151,.0177)*(.76+.41*chips+.076*cut);
float3 foundation=sqrt(base*base+crustFloor*crustFloor);
foundation*=lerp(float3(.924,.974,.987),float3(1.,.992,.889),smoothstep(.41,.89,faceRind));
// Fresh breaks along the scarp retain a dark, wet coating below the
// weathered cap. Iron survives on projecting lips and the top of a flow;
// damp, enclosed joints expose cooler rock. This is a material property,
// not a baked sun mask. Keep the existing weak floor in the deepest seams.
float faceCover=saturate(.58*faceRind+.23*cut+.18*chips+.14*flow);
float lip=saturate(.74*ridge+.62*smoothstep(.71,.95,faceCover)+.28*orient.z);
float inCut=saturate(.14+.62*recess+.40*(1.-cut)+.14*stain-.44*ridge);
float shelter=lerp(.64,1.,inCut)*(1.-smoothstep(.19,.89,lip));
float3 washedFresh=foundation*float3(.615,.784,.938);
float3 cleftRock=sqrt(washedFresh*washedFresh+.351*crustFloor*crustFloor);
foundation=lerp(foundation,cleftRock,shelter);
// In projection the individual patina flakes on a distant ledge no
// longer resolve. Use the sampling footprint to integrate the fine coat,
// leaving survey-scale joints and the large sun-facing outcrops intact.
float span=max(length(ddx(m)),length(ddy(m)));
float rockFilter=smoothstep(.285,1.34,span)*activeWall*(1.-forest);
float3 strata=lerp(float3(.015,.018,.023),float3(.080,.077,.071),
              smoothstep(.16,.91,.46*flow+.32*age+.38*ridge));
float3 distantFace=lerp(foundation,strata,.212*(1.-.66*ridge));
// A hard iron-rich chip has a narrower range of diffuse reflectance than
// the unbounded product of independent photos. Roll off only the hot tail.
float mass=dot(distantFace,float3(.2126,.7152,.0722));
distantFace*=1.-.321*smoothstep(.085,.213,mass);
foundation=lerp(foundation,distantFace,rockFilter);
// A sheltered, fresh break is darker than the dried lip. The same thin
// iron-rich cap catches the key only if the terrain is facing it. Broad
// faces use the registered course and catchment rather than mineral noise.
float flowCap=smoothstep(.29,.83,.49*flow+.24*age+.19*cut+.18*orient.z+.21*ridge-.23*recess);
float exposedRind=smoothstep(.18,.77,.48*lip+.58*flowCap+.34*ridge-.31*inCut);
float3 wetRock=lerp(float3(.65,.756,.838),float3(1.092,1.065,1.01),exposedRind);
// Keep a weak cool diffuse response inside the deepest rain-polished slots.
float3 nativeFloor=crustFloor*float3(.879,.964,1.012);
foundation=max(foundation*wetRock,nativeFloor);
// Some of the thin, oxidised films span several rock grains in a single
// footprint. Their grey diffuse veil is illuminated by the same sky and
// west light as the fissure; do not paint brightness onto the shadow.
float oxideCover=rockFilter*(1.-smoothstep(.016,.043,mass))*(1.-.62*ridge);
foundation+=float3(.00173,.00245,.00303)*oxideCover;
base=lerp(base,foundation,activeWall*(1.-forest));
// Fingers of foliage share one broad normal at the scale of a distant
// pixel. Keep crown silhouettes geometric; reduce unresolved leaf glare.
float crownFilter=smoothstep(.186,.91,span)*forest;
// Across the folded slope a single display sample includes multiple
// leaves, gaps and shadowed twigs. Blend the tip tint with the local
// stand's reflectance. Do this before illumination; preserve the real
// outline and tree-cast shadow as the angle of incidence changes.
float standTone=smoothstep(.028,.142,.57*dust.g+.29*course.g+.14*catchment.g);
float3 standHue=lerp(float3(.009,.025,.010),float3(.029,.049,.015),standTone);
float woodCover=forest*smoothstep(.19,.82,span)*smoothstep(268.,445.,m.y);
base=lerp(base,standHue,.39*woodCover);
Nrm=normalize(float3(g*lerp(.70+.065*ridge,.86,forest)*(1.-.678*rockFilter-.66*crownFilter),1.));
Rough=lerp(Matte,.933,.53*woodCover+.39*rockFilter);
Spec=lerp(.236-.052*rockFilter,.137,forest);
return base;
