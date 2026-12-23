// Burning oil and gas. Drawn as added light, so it has no surface: where the
// line of sight only grazes the flame there is next to nothing to see.
// In the market's exposure 50 photographs as a light tone and 100 is white.
// Vertex colour arrives encoded, so it only says which fuel this is.
// Part.y: height in the flame.
float face=saturate(abs(dot(normalize(Out),normalize(Look))));
float oil=step(Tint.b,.6);
float h=saturate(Part.y);
// The chord through a round flame: full over the belly, thin at its outline.
float chord=smoothstep(.02,.78,face);
// Nearly clear round the wick, full at the belly, worn away towards the tip.
float body=smoothstep(.04,.30,h)*(1.-.88*smoothstep(.55,1.,h));
float3 edge=lerp(float3(9.,20.,46.),float3(58.,15.,1.),oil);
float3 core=lerp(float3(62.,72.,78.),float3(104.,58.,12.),oil);
float3 blue=lerp(float3(4.,17.,58.),float3(1.6,.9,.9),oil);
// Over a copper hood a blue foot photographs mauve, so oil has next to none.
// The hottest gas is a smaller flame inside the first.
float hot=smoothstep(.30,.95,face)*smoothstep(.10,.34,h)*(1.-.85*smoothstep(.50,.92,h));
float foot=1.-smoothstep(.10,lerp(.52,.34,oil),h);
return chord*(body*lerp(edge,core,hot)+blue*foot);
