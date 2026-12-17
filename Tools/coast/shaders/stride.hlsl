// The upper garment is almost tangent to the view ray when looking down.
// Prefilter its yarn over the pixel, not the stronger canvas on either shoe.
float linen=saturate(Tailor.x);
float nacre=1.-saturate(abs(Tailor.x-3.));
float3 thread=Texture2DSampleBias(Weave,WeaveSampler,TUV,.58*linen).rgb;
float2 g=Texture2DSampleBias(ClothN,ClothNSampler,TUV,.58*linen).rg*2.-1.;
thread=lerp(thread,float3(.5,.5,.5),.44*linen+.55*nacre);
g*=1.-.6*linen;
// The dry-control and unset garments must not inherit a sea-level stain.
float wet=0.;
float damp=wet;
float exposed=0.;
float4 dust=Texture2DSample(Dirt,DirtSampler,TUV*.079);
float3 cloth=saturate(Tone*2.*thread);
if(Wick.y>=0.)
{
    float z=P.z*.01;
    float localZ=z-Wick.x;
    float yarn=saturate((Matte-.58)*4.1);
    float stain=.012*(dust.r-.5)+.004*(g.y+.35*g.x);
    // Wick powers an irregular tide mark above the immediate liquid film.
    // A soaked boot does not turn white on reaching the dry side of the swash.
    float reach=Wick.y+.024*yarn+stain;
    wet=1.-smoothstep(-.004,.012,z-Wick.z+.29*stain);
    damp=max(wet,smoothstep(.002,.024,Wick.y)*(1.-smoothstep(-.009,.008,localZ-reach)));
    exposed=damp*(1.-wet);
    float grit=smoothstep(.42,.71,dust.g+.24*dust.b+.16*g.x)*
        (1.-smoothstep(.005,.037,localZ+stain))*(1.-.88*damp);
    cloth=lerp(cloth,float3(.46,.382,.282)*(.72+.46*dust.r),grit*.56);
    cloth*=1.-.084*exposed;
}
Nrm=normalize(float3(g*saturate((Matte-.6)*5.)*(1.-.41*wet),1.));
Rough=lerp(lerp(Matte,.448,exposed*.86),.246,wet*.9);
Spec=.27+.041*wet+.176*nacre;
// The two wrists and curled hands are visible at the edge of a deep glance.
// Skin is not blue fabric. Keep the shading attached to the local surface,
// with a trace of mottling and a smoother plate at the end of each digit.
if(Tailor.x>4.5 && Tailor.x<6.5)
{
    float nail=saturate(Tailor.x-5.);
    float2 pore=Texture2DSample(Dirt,DirtSampler,1.17*TUV).ga-.5;
    float4 grain=Texture2DSample(Dirt,DirtSampler,TUV*.27+float2(.396,.18))-.5;
    float2 surface=.72*pore+.68*grain.rb;
    // A trace of blood near the extensor joints. The red/green bias is
    // sculpted with the fingers. The proximal nail edge sits under its
    // cuticle, unlike the free, pale end of the plate.
    float flush=smoothstep(2.013,2.218,Tone.r/max(.04,Tone.g));
    float cuticle=nail*(1.-smoothstep(.406,.496,Tone.r));
    Nrm=normalize(float3(surface*lerp(.176,.029,nail),1.));
    Rough=clamp(Matte+.089*pore.y-.052*grain.g+.036*(1.-nail),.301,.704);
    Spec=lerp(.287,.391,nail);
    float melanin=(1.-nail)*(.171*grain.g+.102*(dust.g-.5));
    float3 pigment=lerp(float3(.858,.819,.797),float3(.951,.739,.715),flush);
    pigment=lerp(pigment,float3(.943,.982,1.036)*(1.-.24*cuticle),nail);
    return saturate(Tone*pigment*(1.+.096*pore.x+melanin*float3(.62,.95,1.27)));
}
return cloth*lerp(float3(1.,1.,1.),float3(.44,.49,.52),damp);
