// The channel, seed pans and street sit in one frame. A glint moves down
// the open fall; salt appears at the outrush, not on all stone in the vault.
float3 p=Point*.01-Station;
float2 plan=float2(-.92718385*p.x-.37460659*p.y,.37460659*p.x-.92718385*p.y);
float2 chart=plan+float2(.54,-.74)*p.z;
float4 grain=Texture2DSample(Pores,PoresSampler,chart*1.41);
float4 fines=Texture2DSample(Pores,PoresSampler,Seat*7.26+grain.gb*.11);
float4 sand=Texture2DSample(Grit,GritSampler,Seat*3.12+fines.gr*.017);
float leaf=1.-step(.74,Tag);
float water=step(.93,Tag);
float salt=step(.87,Tag)-water;
float bed=1.-leaf-water-salt;
float wet=saturate(Flow*1.6)*smoothstep(95.31,97.09,plan.x)*(1.-smoothstep(97.25,99.,plan.x));
float stain=Salt*(1.-smoothstep(-1.32,-1.03,plan.y))*smoothstep(95.51,96.83,plan.x);
float3 mineral=lerp(Source.rgb,float3(.46,.395,.307),stain*smoothstep(.43,.64,.59*grain.g+.41*fines.b));
float3 dry=lerp(Source.rgb*(.74+.45*fines.g+.22*grain.r),mineral,bed*.82+salt);
dry*=1.-wet*(.32*bed+.23*leaf);
// Broken concentric drop scars at the lip, shear at the glaze, and smaller
// secondary ripples across the direction of fall. No self illumination.
float2 r=plan-float2(97.295,2.338);
float v=Clock*(.16+.63*Flow);
float2 stripe=plan*float2(9.4,1.8)+float2(.072*sin(v*1.1),v);
float4 riffles=Texture2DSample(Pores,PoresSampler,stripe*.61+grain.rr*.065);
float4 eddies=Texture2DSample(Pores,PoresSampler,plan*float2(.9,3.8)+float2(v*.19,v*.46));
float ring=sin(106.*length(r)-Clock*18.)*exp(-7.*length(r));
float2 slope=(riffles.gr-.5)*float2(.36,.165)+(eddies.gb-.5)*.177+float2(.19,.12)*ring;
float3 tint=lerp(float3(.025,.051,.041),float3(.12,.106,.066),grain.r);
tint+=float3(.23,.24,.17)*(smoothstep(.74,.97,riffles.b)*.31+max(0.,ring)*.45);
Nrm=normalize(float3(lerp((sand.rg*2.-1.)*(.25+.42*bed+.19*salt),slope,water),1.));
Rough=lerp(.682+.13*(grain.g-.4)-wet*.28-leaf*.11,.079+.067*eddies.r,water);
Spec=lerp(.257+.162*wet+.13*leaf,.266,water);
Cavity=lerp(.725+.22*fines.r,.98,water);
return clamp(lerp(dry,tint,water),.004,.79);
