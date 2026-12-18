// The standing ripples are tied to the room, never the viewport. The
// pressure chamber has its own mean surface independent of the open sea.
float2 grid=Point.xy*.01+float2(544.,785.);
float2 localXY=float2(-.92718385*grid.x-.37460659*grid.y,.37460659*grid.x-.92718385*grid.y);
float3 phi=float3(localXY.x*2.2+Clock*1.38,3.71*localXY.y-.87*Clock,5.3*localXY.x-3.1*localXY.y+2.18*Clock);
float poolHeight=.009*sin(phi.x)+.005*sin(phi.y)+.003*cos(phi.z);
// Small, dispersive wave trains. Centres stay behind at individual
// contacts. Height and the radial derivative use the same envelope.
float wakeK=14.2;
float wakeOmega=11.81148;
float wakeSpeed=.41714;
float2 wakeSlope=0.;
float3 contacts[4]={PassageA.xyz,PassageB.xyz,PassageC.xyz,PassageD.xyz};
[unroll] for(int wakeIndex=0;wakeIndex<4;++wakeIndex)
{
    float3 touch=contacts[wakeIndex];
    float age=touch.z;
    float2 radial=localXY-touch.xy;
    float dist2=dot(radial,radial);
    [branch] if(age>0. && dist2<2.25)
    {
        float radius=sqrt(dist2+.0025);
        float gap=radius-.12-wakeSpeed*age;
        float crest=wakeK*(radius-.12)-wakeOmega*age;
        float lift=.0084*smoothstep(0.,.077,age)*(1.-smoothstep(1.05,1.63,age));
        lift*=exp(-.99*age-16.*gap*gap);
        poolHeight+=lift*sin(crest);
        wakeSlope+=radial*(lift/radius)*(wakeK*cos(crest)-32.*gap*sin(crest));
    }
}
// Facets
float2 normalSlope=float2(.0198*cos(phi.x)-.0159*sin(phi.z),.01855*cos(phi.y)+.0093*sin(phi.z));
normalSlope+=wakeSlope;
float2 a=Texture2DSample(Grain,GrainSampler,localXY*.164+float2(.004,.009)*Clock).rg-.5;
float2 b=Texture2DSample(Grain,GrainSampler,localXY.yx*.37+float2(-.011,.019)*Clock+.061*a).gb-.5;
normalSlope+=.119*a+.052*b;
// A drip off the air duct. The next drip falls after this ring has spent.
float2 from=localXY-float2(78.1,-4.76);
float d=length(from);float passage=frac(.287*Clock)*3.48432;
float band=d-.62*passage;
normalSlope+=from/max(.03,d)*cos(51.*band)*.082*exp(-band*band*9.-1.61*passage)*smoothstep(.0,.13,passage);
float2 xy=float2(.92718385*normalSlope.x-.37460659*normalSlope.y,.37460659*normalSlope.x+.92718385*normalSlope.y);
Nrm=normalize(float3(xy,1.));
Rough=.071+.045*a.x;Spec=.249;Alpha=.009;
Parallax=xy*.043;
// The engine's water volume integrates the island sky irradiance even
// here. Account for the blocked hemisphere. Let the actual submerged
// nosings, reflected masonry and ripples carry the colour of the room.
Scatter=float3(.00000021,.00000047,.00000053);
Absorb=float3(.00228,.00119,.00105);Phase=.09;
Bottom=float3(.79,.87,.83);
Glow=float3(0.,0.,0.);
return float3(.033,.063,.071);
