// Striped market canvas. Seat is metres along and down the cloth. Drop.y is
// the sewn width, so no slub runs on through a seam into the next colour.
float2 at=Seat+Drop.y*float2(.173,.291);
// Warp and weft carry equal weight. The threads are relief first and colour
// second: dark gaps between them read as tile, not as cloth.
float2 yarn=Seat/float2(.0030,.0032);
float2 across=fwidth(yarn);
// Below about two pixels a thread the grid would beat into a false plaid.
float close=saturate(1.9-3.6*max(across.x,across.y));
float2 cell=floor(yarn),s=frac(yarn)-.5;
float over=frac(.5*(cell.x+cell.y))*2.;
float4 warp=Texture2DSample(Fleck,FleckSampler,float2(at.x*9.1,at.y*2.6));
float4 weft=Texture2DSample(Fleck,FleckSampler,float2(at.x*2.6+.37,at.y*9.1+.19));
float4 crease=Texture2DSample(Fleck,FleckSampler,float2(at.x*3.1+.11,at.y*.55));
float4 worn=Texture2DSample(Fleck,FleckSampler,at*.47+float2(.21,.63));
float4 fine=Texture2DSample(Fleck,FleckSampler,at*6.3+float2(.7,.11));
float slub=(warp.r-.5)*.5+(weft.g-.5)*.5;
float2 bend=over>.5?float2(s.x*1.25,s.y*.34):float2(s.x*.34,s.y*1.25);
// What pulls on hanging cloth is its own weight: soft creases run down it.
Nrm=normalize(float3(bend*.50*close+float2((crease.r-.5)*.34+(warp.g-.5)*.06,(weft.r-.5)*.03)+(fine.rg-.5)*.12,1.));
float gap=smoothstep(.30,.5,max(abs(s.x),abs(s.y)))*close;
// No two threads are spun or dyed alike.
float2 spun=frac(sin(cell*float2(12.9898,78.233)+Drop.y)*43758.5453)-.5;
float lift=((over>.5?1.:-1.)*.022+(over>.5?spun.x:spun.y)*.09)*close;
// Hem: turned up and stitched twice. Drop.x runs 0 at the pole to 1 at the edge.
float hem=smoothstep(.862,.868,Drop.x);
float edge=saturate(1.-abs(Drop.x-.866)/.006);
float stitch=saturate(1.-abs(Drop.x-.884)/.005)*step(.38,frac(Seat.x/.0105))*saturate(1.6-1.9*fwidth(Seat.x/.0105));
float soot=smoothstep(.40,.78,worn.g+.24*(fine.b-.5))*(.10+.16*Drop.x);
float3 dye=Body*(1.+.11*slub+.20*(crease.g-.5)+.14*(fine.g-.5)+lift);
dye*=(1.-.11*gap)*(1.-.13*hem)*(1.-.36*edge);
// Handling and lamp smoke grey the dye; washing never quite evens it.
dye=lerp(dye,dot(dye,float3(.30,.59,.11)).xxx*float3(.80,.74,.66),soot);
dye=lerp(dye,float3(.42,.36,.25),stitch*.6);
Rough=clamp(.90+.10*(fine.b-.5),.80,.97);
Spec=.20;
return saturate(dye);
