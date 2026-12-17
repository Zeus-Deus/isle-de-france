// Local meniscus, bow ripple and lee wake of an actual moving ankle. The
// wider travelling rings are separate landing events. Distances in metres.
float2 stepSlope=0.;
float airAtShoe=0.;
float liftAtShoe=0.;
float toeShade=0.;
float3 plantPair[2]={AnkleL,AnkleR};
float3 deltaPair[2]={MotionL,MotionR};
[unroll] for(int legNo=0;legNo<2;legNo++)
{
    float2 rel=xy-plantPair[legNo].xy;
    float cover=waveZ-plantPair[legNo].z;
    [branch] if(dot(rel,rel)<.331 && cover>-.009 && cover<.61)
    {
        float immersion=smoothstep(-.009,.019,cover);
        float2 heading=float2(cos(deltaPair[legNo].z),sin(deltaPair[legNo].z));
        float2 flank=float2(-heading.y,heading.x);
        float2 flow=lerp(float2(0.,swashSpeed),tideField.gb,channelWeight);
        float2 speed=deltaPair[legNo].xy-flow*.92;
        float rate=length(speed);float2 ahead=speed/max(rate,.05);
        float fraction=smoothstep(.04,1.93,rate);
        // At the sole the footprint is long, at the instep it shrinks to
        // a rounded ankle and widens again where the rolled cuff enters.
        float toeLength=.143*(1.-smoothstep(.032,.096,cover))+.034*(1.-smoothstep(.066,.142,cover));
        float halfWidth=.044+.009*(1.-smoothstep(.03,.095,cover))+.024*smoothstep(.118,.182,cover);
        float fwd=dot(rel,heading);
        float2 radial=rel-heading*clamp(fwd,-.019,toeLength);
        float dist=length(radial);float2 outward=radial/max(dist,.001);
        float border=dist-halfWidth;
        float windward=dot(ahead,outward);
        float nearness=smoothstep(-.036,-.006,border)*(1.-smoothstep(.19,.28,border));
        float contact=exp(-abs(border)*49.);
        float bow=border-.024-.027*fraction;
        float arch=exp(-bow*bow/(.00155+.0009*fraction))*smoothstep(-.24,.81,windward);
        float trailing=-dot(rel,ahead);
        float2 lateral=float2(-ahead.y,ahead.x);
        float sideDist=dot(rel,lateral);
        float aft=abs(sideDist)-.046-.38*trailing;
        float trail=smoothstep(.045,.15,trailing)*(1.-smoothstep(.15,.43,trailing));
        float tail=exp(-aft*aft/.00144)*trail;
        float finePhase=113.*border-9.6*Clock+4.8*dot(flank,rel);
        float cap=immersion*(.0038*contact+fraction*.015*arch+.0057*fraction*tail);
        liftAtShoe+=cap;
        float ringPhase=sin(finePhase)*exp(-abs(border)*14.);
        stepSlope+=immersion*nearness*(outward*(-.184*contact-.32*arch*fraction*clamp(bow*23.,-1.,1.)+.086*ringPhase)
                  -.128*fraction*lateral*sign(sideDist)*tail*clamp(aft*42.,-1.,1.));
        airAtShoe+=immersion*nearness*(contact*(.38+.28*windward)+fraction*(.64*arch+.62*tail+.083*ringPhase));
        toeShade=max(toeShade,immersion*(1.-smoothstep(-.012,.045,border)));
    }
}
waveZ+=min(.021,liftAtShoe);
// Radiated height and its gradient are distinct from the instantaneous
// bow and capillary ridge. Allow the perturbation to leave the footprint.
float2 stepUV=(xy-StepOrigin.xy)/2.56;
float windowEdge=min(min(stepUV.x,stepUV.y),1.-max(stepUV.x,stepUV.y));
[branch] if(StepOrigin.z>.5 && windowEdge>.004)
{
    float3 radiated=Texture2DSampleLevel(StepSea,StepSeaSampler,stepUV,0.).rgb*255.-128.;
    float depthWindow=smoothstep(.002,.059,waveZ-.083*edge);
    radiated*=smoothstep(.006,.168,windowEdge)*depthWindow;
    waveZ+=radiated.x/1984.;
    stepSlope+=radiated.yz/200.;
}
