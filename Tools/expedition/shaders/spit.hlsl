// Carbonate ribbon: broad packed tide mark, chalk and backshore organic mat.
float2 p=P.xy*.01;
float4 grove=Texture2DSample(Field,FieldSampler,p*.0098);
float4 spill=Texture2DSample(Field,FieldSampler,p*.0983+grove.br*.36);
float2 coastUV=p*.7122+.068*spill.rg;
float3 fine=Texture2DSample(Grain,GrainSampler,coastUV).rgb;
float3 dust=Texture2DSample(Loam,LoamSampler,p*.367).rgb;
float2 facets=Texture2DSample(GrainN,GrainNSampler,coastUV).rg*2.-1.;
float earth=smoothstep(14.,28.,Relation.x+12.*(grove.b-.5)+6.*(spill.b-.5));
float tide=smoothstep(.022,.49,Relation.y+.095*spill.r);
Nrm=normalize(float3(facets*.18,1.));Rough=lerp(.176,.82,tide);Spec=lerp(.38,.27,tide);Cavity=.97-.23*earth;
float3 strand=fine*float3(1.02,1.04,1.12)*(.47+.53*tide);
return lerp(strand,dust*float3(.83,.963,.66),earth)*(.78+.36*grove.r);
