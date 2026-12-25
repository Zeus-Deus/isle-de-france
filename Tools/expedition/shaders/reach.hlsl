// The bent ray may meet an arm or a leg long before the bed. Shifting those
// by the bed's distance draws them a second time beside themselves, so follow
// the ray down against what stands in the water and stop where it is met.
float2 surfRay=surfV.xy/max(.06,surfV.z);
float2 projected=bedV.xy/max(.06,bedV.z)-surfRay;
float2 straightUV=GetViewportUV(Parameters);
float ownThick=1.;
[branch] if(Reach>.5 && BendRay>.5 && travel>.03 && surfV.z>.02 && surfV.z<7.)
{
    float2 toUV=.5*float2(ResolvedView.ViewToClip[0][0],-ResolvedView.ViewToClip[1][1]);
    // Read whole texels. Blended depth puts a false wall between a finger and
    // the bed behind it.
    #define SEEN_AT(uv) (.01*MaterialExpressionSceneDepthWithoutWater((floor(ViewportUVToBufferUV(uv)*View.BufferSizeAndInvSize.xy)+.5)*View.BufferSizeAndInvSize.zw,1.e8))
    #define RAY_UV(at) saturate(straightUV+(at.xy/max(.06,at.z)-surfRay)*toUV)
    // The swimmer's own arms are drawn straight. Under a wave the bent ray sees
    // mostly the side of a hand that the picture does not hold, so bending it
    // cuts the fingers off, and so near the skin the true shift is slight. An
    // arm is within its length of the eyes and not far below them. Tell it by
    // where it stands alone: by the depth or the wave at each pixel, two of
    // them may disagree and draw it twice.
    float3 tiltZ=float3(ResolvedView.ViewRight.z,ResolvedView.ViewUp.z,ResolvedView.ViewForward.z);
    #define ARM_AT(uv,seen) ((seen)*length(float3(((uv)-midUV)/toUV,1.))<1.1 && (seen)*dot(float3(((uv)-midUV)/toUV,1.),tiltZ)>-Straight)
    // Straight ahead, which is off the middle while more is drawn below.
    float2 midUV=straightUV-surfRay*toUV;
    float ownSeen=SEEN_AT(straightUV);
    bool ownArm=Straight>.01 && ownSeen>surfV.z && ARM_AT(straightUV,ownSeen);
    // Looking level, a wave tipped towards the eyes bends the view past all that
    // is drawn. Find where along the ray that happens. Only beside a swimmer:
    // elsewhere the bending fades out before the edge.
    float turnBack=TurnBack*(1.-smoothstep(1.8,3.6,length(surfaceHit)))*smoothstep(.04,.18,abs(ResolvedView.ViewToClipNoAA[2][1]));
    float leaves=1.;
    [branch] if(turnBack>.01)
    {
        float2 rim=2.*ResolvedView.ViewSizeAndInvSize.zw;
        float2 lowRim=surfRay+(rim-straightUV)/toUV,highRim=surfRay+(1.-rim-straightUV)/toUV;
        float4 inside=float4(surfRay-lowRim,surfRay-highRim)*surfV.z;
        float4 beyond=float4(bedV.xy-lowRim*bedV.z,bedV.xy-highRim*bedV.z);
        float4 crossing=inside*beyond<0.?inside/(inside-beyond):1.;
        leaves=min(min(crossing.x,crossing.y),min(crossing.z,crossing.w));
    }
    float clearTo=0.,slipAt=-1.,stopAt=-1.,lastGap=0.;
    bool behind=false,atArm=false;
    [loop] for(int stepIdx=1;stepIdx<=18 && stopAt<0. && !ownArm;++stepIdx)
    {
        // Closer steps near the surface, where the hands are.
        float part=leaves*pow(float(stepIdx)/18.,1.5);
        float3 rayAt=lerp(surfV,bedV,part);
        float seen=SEEN_AT(RAY_UV(rayAt));
        // Nearer than this water counts as in the way too. The engine refuses
        // such a sample, but not the rim of it, and draws that as loose skin.
        lastGap=rayAt.z-seen;
        // An arm is in the way wherever it stands, even below the end of the
        // ray: what lands on it would draw it a second time. A ray that comes
        // out beyond it goes all the way, or the bed jumps at the fingertips.
        bool within=lastGap>.004 || (Straight>.01 && ARM_AT(RAY_UV(rayAt),seen));
        [branch] if(within && !behind)
        {
            // Halve the last step to find the edge.
            float from=clearTo,to=part,metGap=lastGap,metSeen=seen;
            atArm=Straight>.01 && ARM_AT(RAY_UV(rayAt),seen);
            [loop] for(int halfIdx=0;halfIdx<4;++halfIdx)
            {
                float halfway=.5*(from+to);
                rayAt=lerp(surfV,bedV,halfway);
                seen=SEEN_AT(RAY_UV(rayAt));
                float gap=rayAt.z-seen;
                bool arm=Straight>.01 && ARM_AT(RAY_UV(rayAt),seen);
                if(gap>.004 || arm){to=halfway;metGap=gap;metSeen=seen;atArm=arm;}else from=halfway;
            }
            // Just inside is a finger. Deeper, the ray went by behind it and
            // may still meet the next one, or come out beyond.
            if(metGap<.014 && metSeen>surfV.z && !atArm)stopAt=to;
            else if(slipAt<0.)slipAt=from;
        }
        behind=within;
        if(!within)clearTo=part;
    }
    if(ownArm)projected=0.;
    else if(stopAt>=0.)
    {
        float3 rayAt=lerp(surfV,bedV,stopAt);
        projected=rayAt.xy/max(.06,rayAt.z)-surfRay;
    }
    else if(behind || leaves<1.)
    {
        // The bed here is hidden by the hand itself, or lies outside what is
        // drawn. Fold the clear water before the edge back over it. Holding on
        // to the edge would draw it out in stripes. Keep two pixels off, where
        // the skin bleeds over.
        float3 rayAt=lerp(surfV,bedV,behind?slipAt:leaves);
        float2 clearShift=rayAt.xy/max(.06,rayAt.z)-surfRay;
        float whole=max(1.e-5,length(projected*toUV*ResolvedView.ViewSizeAndInvSize.xy));
        float clearPart=length(clearShift*toUV*ResolvedView.ViewSizeAndInvSize.xy)/whole;
        float folded=max(0.,2.*clearPart-1.-2./whole);
        // Not onto an arm: that would draw it a second time.
        float2 foldUV=saturate(straightUV+projected*folded*toUV);
        if(leaves<1. && Straight>.01 && ARM_AT(foldUV,SEEN_AT(foldUV)))folded=0.;
        projected*=behind?folded:lerp(1.,folded,turnBack);
    }
    #undef ARM_AT
    #undef SEEN_AT
    #undef RAY_UV
    // The engine shrinks the shift by the water in front of this very pixel.
    // Give back what it takes on account of a limb, not of a shallow bed.
    float own=.01*MaterialExpressionSceneDepthWithoutWater(ViewportUVToBufferUV(straightUV),1.e8)-surfV.z;
    float bed=depth/max(.05,-inRay.z)*surfV.z/max(.02,length(surfV));
    ownThick=clamp(saturate(bed/.30)/max(.06,saturate(own/.30)),1.,12.);
}
