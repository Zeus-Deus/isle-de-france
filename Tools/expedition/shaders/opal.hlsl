// Colour varies across the actual convex blade. Let the collars and the
// dark outer rind survive exposure; a broad local return lights the step.
float4 grain=Texture2DSample(Bubbles,BubblesSampler,Bed*float2(1.7,2.4));
float4 pock=Texture2DSample(Bubbles,BubblesSampler,Bed*float2(7.5,13.2));
float core=smoothstep(.33,.98,Ivory.r);
float frost=smoothstep(.43,.91,grain.r*.58+pock.g*.42);
float3 milk=clamp(Ivory.rgb*float3(.88,.96,1.)*(.92+.19*grain.g),.05,.96);
Nrm=normalize(float3((pock.rg-.5)*.064+(grain.gb-.5)*.038,1.));
Rough=clamp(Abrasion+.19*frost+.07*(grain.a-.5),.17,.54);
Spec=.48-.08*frost;
Glow=milk*(.074+core*3.48)*(1.-.24*frost)*max(0.,Daylight);
return milk*.76;
