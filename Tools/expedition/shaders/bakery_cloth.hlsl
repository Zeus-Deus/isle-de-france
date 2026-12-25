// Washed linen and sacking. Chart runs seven to the metre of cloth.
// The kit's own surface puts salt and wear on everything: cloth came out as stone.
float2 m=Chart/7.;
float4 broad=Texture2DSample(Fleck,FleckSampler,m*1.9+.21);
float warp=Texture2DSample(Fleck,FleckSampler,m*float2(23.,1.6)).g;
float weft=Texture2DSample(Fleck,FleckSampler,m.yx*float2(21.,1.4)+.43).g;
// Threads are gone before they are finer than a pixel.
float span=max(length(ddx(m)),length(ddy(m)));
float near=saturate(1.6-span*1500.);
float2 thread=sin(m*6.2831853*620.);
float slub=(warp-.5)+(weft-.5);
Nrm=normalize(float3(near*.20*thread+.22*float2(warp-.5,weft-.5),1.));
Rough=clamp(.90+.05*(broad.r-.5),.8,.97);
Spec=.22;
return Body.rgb*(1.+.20*slub+.12*(broad.g-.5)+.07*near*thread.x*thread.y);
