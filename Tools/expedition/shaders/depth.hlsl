// One streamed world-metre chart. Crest, bottom cover and sediment are
// independent fields; a dark patch need not indicate deep water.
float2 gridMetres=(xy+float2(2048.,1792.))/float2(4096.,2048.);
float4 columnMap=Texture2DSampleLevel(Sounding,SoundingSampler,clamp(gridMetres,.003,.997),.28);
// Outside the little beach there is no second swash line. Shore.x turns
// round at the rim of that grid, but water must retain its optical depth.
float chartOnly=smoothstep(67.,197.,abs(xy.x));
edge=lerp(edge,min(edge,-125.),chartOnly);
float atSea=smoothstep(29.,101.,-edge);
float oceanLimit=max(smoothstep(1691.,1948.,abs(xy.x)),smoothstep(1497.,1733.,-xy.y));
oceanLimit=max(oceanLimit,smoothstep(118.,236.,xy.y));
columnMap=lerp(columnMap,float4(1.,0.,.39,0.),oceanLimit);
float realDepth=29.*columnMap.r*columnMap.r;
float deepOcean=smoothstep(11.9,27.,realDepth);
float surveyCrest=columnMap.g;
float shelfPulse=xy.y+.3*xy.x+5.23*sin(.012*xy.x-.021*xy.y)+.79*sin(.072*xy.y+.13*xy.x);
float front=lerp(Shore.y+edge,lerp(37.,-88.,deepOcean),atSea);
