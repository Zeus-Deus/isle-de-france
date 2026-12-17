// Reproject the upper-hemisphere HDR, moving just the aureole and the sun.
float3 r = normalize(-Look);
float3 sun = normalize(Sunward);
float3 L = Texture2DSampleLevel(Daylight,DaylightSampler,vapourUV,0).rgb;
float dist = length(r-sun);
float phase = smoothstep(.02,.275,sun.z);
float3 warm = lerp(float3(1,.40,.16),float3(1,.82,.59),phase);
float glow = .18*exp(-dist*3.1)+.72*exp(-dist*14.)+.25/(.11+dist*5.);
float disk = 1.-smoothstep(.00425,.0056,dist);
float3 sky = L * lerp(float3(.79,.62,.56),float3(1.0,.993,.99),phase);
// Cloud density is inferred from this very plate, not an overlay. A small
// forward scattering tint only warms the faces exposed to the low sun.
sky*=1.+float3(.067,.029,-.014)*(1.-exp(-bankOptics));
sky += warm*(glow+disk*2100.+.012/(.00033+dist*dist));
sky = lerp(float3(.41,.59,.63),sky,smoothstep(-.095,.0,r.z));
return sky*Radiance;
