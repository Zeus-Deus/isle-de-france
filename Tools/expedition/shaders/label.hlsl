float2 lens=TUV-float2(.5,.5);
float2 q=lens*float2(1.5,1.);
float4 ink=Texture2DSampleBias(ScalePlate,ScalePlateSampler,clamp(TUV,.001,.999),-.4);
float4 grain=Texture2DSample(Grain,GrainSampler,TUV*float2(6.7,3.8));
Rough=.39+.33*ink.r+.087*(grain.r-.5);
Spec=.32;Nrm=normalize(float3(.092*(grain.rg-.5),1.));
return ink.rgb*(.881+.122*grain.b);
