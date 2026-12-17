// Camera and light intersect the same drifting field. Its radiance comes from
// the observed hemisphere. Optical depth is estimated, not measured: neutral
// cloud scatters more red relative to molecular blue sky. Work in metres.
float3 airRay=cloudRay;
float bankOptics=0.;
float crossWind=42.*sin(CloudTime*.019)+14.*sin(.037*CloudTime);
// Offshore cloud bank runs obliquely to the reef. Its near side must
// continue to shadow low ground at grazing elevations, leaving the high
// ledges in the gap above. Keep the same intersection for both rays.
const float fetch=540.;
const float2 bankNormal=float2(.25,1.);
float approach=-dot(bankNormal,cloudRay.xy);
float plume=smoothstep(.15,.55,-cloudRay.y)*smoothstep(.10,.43,approach);
float travel=max(0.,fetch+dot(bankNormal,cloudEye.xy))/max(approach,.096);
float3 pierce=cloudEye+cloudRay*travel;
pierce.x+=crossWind;
// Fade to the resting sky outside the offshore bank, and keep the sun's
// own circumscribed luminance gradient locked to the moving solar disc.
float3 columnDirection=pierce/max(1.,length(pierce));
float align=plume*smoothstep(.16,.36,columnDirection.z);
align*=smoothstep(80.,290.,travel);
airRay=normalize(lerp(cloudRay,columnDirection,align));
float elevP=asin(clamp(airRay.z,0.,1.));
float azP=atan2(airRay.y,airRay.x)-atan2(Sunward.y,Sunward.x);
float2 vapourUV=float2(.5+azP*.159154943,1.-elevP*.636619772);
float altitude=saturate((elevP-.39)/.092)*saturate((1.17-elevP)*7.);
[branch] if(altitude*plume>.0001)
{
    // Average over the apparent sun (0.58 degrees) as seen from the receiver.
    // T_Sky spans 90 degrees in its 2048 rows. Use its linear mip chain.
    float solarMip=clamp(log2(max(.01,.0101*travel*1304./max(100.,length(pierce))))-.46,1.1,5.25);
    float3 patch=Texture2DSampleLevel(Daylight,DaylightSampler,vapourUV,solarMip).rgb;
    float optical=smoothstep(.586,.821,patch.r/max(.01,patch.b));
    bankOptics=optical*altitude*plume*(1.16+.42*smoothstep(2.6,4.8,patch.g));
}
