float3 bark=Texture2DSample(Cork,CorkSampler,TUV).rgb;
float2 n=Texture2DSample(GrainN,GrainNSampler,TUV).rg*2.-1.;
float tones=lerp(.68,1.29,Tint.r);
float3 pigment=lerp(float3(.86,.87,.91),float3(1.13,.97,.76),Tint.b);
float split=smoothstep(.87,.98,Tint.b);
pigment=lerp(pigment,float3(1.34,1.12,.91),split);
// Survey is in metres, not local object coordinates. Catch a few grains in
// the furrows without turning the whole lower trunk the colour of the sand.
float3 treeM=P*.01;
// Across the collar of a branch the cylindrical coordinates split. Blend
// both wedges onto one continuous projected skin. Bring the gradient back
// into the current tangent frame so the two sides agree in world space.
float3 treeNormal=Parameters.TangentToWorld[2];
float3 weights=treeNormal*treeNormal;
weights*=weights;
weights/=max(.001,weights.x+weights.y+weights.z);
float3 mapped=treeM*float3(1.37,1.37,-1.19);
mapped.z+=.039*sin(3.21*treeM.x+1.04*treeM.y);
float2 nxUV=mapped.yz+float2(.284,.425);
float2 nyUV=mapped.xz+float2(.645,.075);
float2 nzUV=mul(float2x2(.731,.682,-.682,.731),mapped.xy)*1.13;
float3 triCork=weights.x*Texture2DSample(Cork,CorkSampler,nxUV).rgb+
               weights.y*Texture2DSample(Cork,CorkSampler,nyUV).rgb+
               weights.z*Texture2DSample(Cork,CorkSampler,nzUV).rgb;
float2 gX=Texture2DSample(GrainN,GrainNSampler,nxUV).rg*2.-1.;
float2 gY=Texture2DSample(GrainN,GrainNSampler,nyUV).rg*2.-1.;
float2 gZ=Texture2DSample(GrainN,GrainNSampler,nzUV).rg*2.-1.;
float3 mortar=weights.x*float3(0.,gX.x,-gX.y)+weights.y*float3(gY.x,0.,-gY.y)
        +weights.z*float3(.731*gZ.x-.682*gZ.y,.682*gZ.x+.731*gZ.y,0.);
float2 fineGrain=float2(dot(mortar,Parameters.TangentToWorld[0]),dot(mortar,Parameters.TangentToWorld[1]));
float orient=max(Crotch.x,Crotch.y)*(1.-.86*split);
float2 fissure=Texture2DSample(GrainN,GrainNSampler,TUV*3.13+float2(.59,.87)).rg*2.-1.;
n=lerp(n+.214*fissure,fineGrain*1.29,orient);
bark=lerp(bark,triCork,orient);
float2 datumUV=(treeM.xy+float2(64.,4.))/float2(128.,32.);
float2 inside=saturate(min(datumUV,1.-datumUV)*float2(22.,7.));
float4 datum=Texture2DSampleLevel(GroundDatum,GroundDatumSampler,clamp(datumUV,.001,.999),0.);
float bed=dot(datum.rg,float2(256.,1.))*(4./257.)-.5;
float2 projection=treeM.xy+treeM.z*float2(.731,-.85);
float4 dust=Texture2DSample(Worn,WornSampler,projection*1.35);
float3 quartz=Texture2DSample(Loam,LoamSampler,projection*.486).rgb;
float height=treeM.z-bed-.021*(dust.r-.5)-.013*(n.y+.5*n.x);
float tidalScuff=inside.x*inside.y*(1.-smoothstep(.002,.021+.032*datum.b,height));
float abrasion=inside.x*inside.y*(1.-smoothstep(.024,.135*datum.a+.044,height));
float dirty=saturate(.31+.39*datum.a+.27*dust.g-.19*dust.a);
float3 rind=bark*tones*pigment*lerp(.73,1.,Tint.g);
rind=lerp(rind,rind*float3(.58,.47,.39),abrasion);
float3 sandDust=quartz*lerp(float3(.29,.194,.112),float3(.73,.58,.41),dust.r);
Rough=.845-.095*split+.061*abrasion;
Spec=.23;
Cavity=Tint.g;
Nrm=normalize(float3(n*(.92-.43*tidalScuff),1.));
return lerp(rind,sandDust,tidalScuff*dirty);
