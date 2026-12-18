// Broken surf on the outer face. Advect an old lace line landward underneath
// the next crest. The dark slot between fans has no sheet of white water.
float4 gale=Texture2DSample(Rafts,RaftsSampler,.0093*xy+float2(.003,-.014)*Clock);
float4 backwash=Texture2DSample(Films,FilmsSampler,xy*float2(.031,.059)+.094*gale.rg+float2(-.008,-.068)*Clock);
float rollerPhase=.262*shelfPulse-1.33*Clock+2.031*gale.r+.48*backwash.a;
float tongueCap=pow(saturate(.5+.5*sin(rollerPhase)),3.6);
float liveCrest=smoothstep(.126,.84,surveyCrest+.21*gale.b-.065);
float advancing=smoothstep(.24,.83,backwash.g*.29+.43*gale.r+.37*backwash.a+.29*slow.g);
float trace=liveCrest*saturate(.036+.64*tongueCap+.19*gale.b+.27*advancing-.17*backwash.r);
float4 wideSea=Texture2DSample(Chop,ChopSampler,.0031*xy+float2(.00039,-.00117)*Clock);
float returning=smoothstep(.53,.87,wideSea.z+.21*backwash.g-.141*gale.b)*smoothstep(.68,.92,slow.g+.29*wideSea.x);
float2 passXY=xy-float2(-445.,-761.);
float whiteVein=dot(passXY,float2(.218,.976))+1.09*sin(.24*passXY.x)+1.2*gale.b;
float cuttingFoam=1.-smoothstep(.42,2.38,abs(whiteVein-11.*sin(.61*Clock+.4)));
float fork=saturate(.29+.94*advancing-.32*backwash.r)*cuttingFoam*columnMap.a;
float spray=trace*(.36+.65*advancing+.23*gale.g)+.031*returning*deepOcean+.316*fork;
surf=lerp(surf,saturate(spray)*AirCap,atSea);
// Let entrained air tear into rafts; retain the bright continuous core
// immediately behind the leg. No screen-space or eye-relative texture.
float4 spume=Texture2DSample(Films,FilmsSampler,xy*float2(.361,.412)+.18*shoeSpindrift.gb+float2(-.076,.13)*Clock);
float trapped=.72*spume.a+.41*shoeSpindrift.g+.39*pore+.35*spume.r;
float wakeSkin=saturate(wakeLace*(.15+.87*trapped+.27*sin(12.1*spume.b+4.31*spume.r)));
float laceTip=smoothstep(.72,1.31,trapped+1.12*wakeLace-.4);
wakeSkin*=.28+.72*laceTip;
