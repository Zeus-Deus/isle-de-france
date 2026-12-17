// Approximate the finite area of a small bundle of sunlight on the bed.
// Invert the mean solar ray, not the eye ray. Changes in area redistribute
// transmitted light; the ambient component never blacks out at a caustic.
float BeamDensity=1.;
float2 sunDirection=float2(.069756,.997564);
float2 sunEntry=solarDestination-sunDirection*solarSlope*solarDepth;
float2 lightUV=(sunEntry-StepOrigin.xy)/2.56;
float sunMargin=min(min(lightUV.x,lightUV.y),1.-max(lightUV.x,lightUV.y));
[branch] if(CuffFocus>.5 && StepOrigin.z>.5 && sunMargin>.016 && solarDepth>.016 && solarDepth<.64)
{
    float3 sunIn=float3(sunDirection*cos(Incidence),-sin(Incidence));
    float2 crossBeam[4]={float2(1.,0.),float2(-1.,0.),float2(0.,1.),float2(0.,-1.)};
    float2 projectedBeam[4];
    float beamRadius=.023+.029*solarDepth;
    [unroll] for(int beamIdx=0;beamIdx<4;++beamIdx)
    {
        float2 offsetBeam=beamRadius*crossBeam[beamIdx];
        float3 relative=Texture2DSampleLevel(StepSea,StepSeaSampler,lightUV+offsetBeam/2.56,0.).rgb*255.-128.;
        float3 upWave=normalize(float3(-relative.gb/200.,1.));
        float3 sunUnder=refract(sunIn,upWave,1./1.333);
        projectedBeam[beamIdx]=offsetBeam+sunUnder.xy*(max(0.,solarDepth+relative.r/1984.)/max(.18,-sunUnder.z));
    }
    float2 axisI=(projectedBeam[0]-projectedBeam[1])/(2.*beamRadius);
    float2 axisJ=(projectedBeam[2]-projectedBeam[3])/(2.*beamRadius);
    float jacobian=abs(axisI.x*axisJ.y-axisI.y*axisJ.x);
    float density=clamp(1.09/(.09+jacobian),.34,2.38);
    float dampLens=smoothstep(.018,.18,sunMargin)*smoothstep(.016,.099,solarDepth)*(1.-smoothstep(.39,.64,solarDepth));
    BeamDensity=1.+(density-1.)*dampLens;
}
