// Tangent-space relief follows the split UVs over the pole and both rolled hems.
float3 linenPigment = Texture2DSample(Linen,LinenSampler,Chart).rgb;
float3 weave = Texture2DSample(Weft,WeftSampler,Chart).rgb;
Nrm = normalize(float3(weave.rg*2.-1.,1.));
Rough = clamp(weave.b,.60,.96);
Spec = .27;
return linenPigment;
