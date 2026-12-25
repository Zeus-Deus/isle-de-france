// The rim of the mask as both eyes see it together, in the finished picture.
// It rides on the head, so it is laid over after the image has settled.
// The map is as wide as the view and half as tall again above and below it.
// Measured from where the eyes point, which is not the middle of the picture
// while more is drawn below it than is shown.
float2 ray=GetViewportUV(Parameters)-.5+float2(-.5,.5)*float2(View.ViewToClipNoAA[2][0],View.ViewToClipNoAA[2][1]);
ray*=max(Reach,.05);
ray.y=(ray.y*View.ViewToClip[0][0]/View.ViewToClip[1][1]*1.931378+Above)/2.897066;
float2 at=ray+.5;
// The skirt runs on past the map. Up against the eye its edge is only a dusk.
float inside=smoothstep(0.,.055,at.y)*(1.-smoothstep(.90,1.,at.y));
float rubber=Texture2DSample(Rim,RimSampler,clamp(at,.002,.998)).r*inside;
// Black silicone against the cheek: nothing shows through it. The lip, which
// faces the glass, takes a little of the light beside it.
float lip=4.*rubber*(1.-rubber);
float3 skin=Air.rgb*.16*lip*float3(.90,1.,1.02)+float3(.013,.018,.019);
return lerp(Air.rgb,skin,rubber);
