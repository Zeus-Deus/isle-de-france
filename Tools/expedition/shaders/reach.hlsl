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
    float clearTo=0.,slipAt=-1.,stopAt=-1.,lastGap=0.;
    bool behind=false;
    [loop] for(int stepIdx=1;stepIdx<=18 && stopAt<0.;++stepIdx)
    {
        // Closer steps near the surface, where the hands are.
        float part=pow(float(stepIdx)/18.,1.5);
        float3 rayAt=lerp(surfV,bedV,part);
        float seen=SEEN_AT(RAY_UV(rayAt));
        // Nearer than this water counts as in the way too. The engine refuses
        // such a sample, but not the rim of it, and draws that as loose skin.
        lastGap=rayAt.z-seen;
        bool within=lastGap>.004;
        [branch] if(within && !behind)
        {
            // Halve the last step to find the edge.
            float from=clearTo,to=part,metGap=lastGap,metSeen=seen;
            [loop] for(int halfIdx=0;halfIdx<4;++halfIdx)
            {
                float halfway=.5*(from+to);
                rayAt=lerp(surfV,bedV,halfway);
                seen=SEEN_AT(RAY_UV(rayAt));
                float gap=rayAt.z-seen;
                if(gap>.004){to=halfway;metGap=gap;metSeen=seen;}else from=halfway;
            }
            // Just inside is a finger. Deeper, the ray went by behind it and
            // may still meet the next one, or come out beyond.
            if(metGap<.014 && metSeen>surfV.z)stopAt=to;
            else if(slipAt<0.)slipAt=from;
        }
        behind=within;
        if(!within)clearTo=part;
    }
    if(stopAt>=0.)
    {
        float3 rayAt=lerp(surfV,bedV,stopAt);
        projected=rayAt.xy/max(.06,rayAt.z)-surfRay;
    }
    else if(behind)
    {
        // The bed here is hidden by the hand itself. Fold the clear water
        // before the edge back over it. Holding on to the edge would draw it
        // out in stripes. Keep two pixels off, where the skin bleeds over.
        float3 rayAt=lerp(surfV,bedV,slipAt);
        float2 clearShift=rayAt.xy/max(.06,rayAt.z)-surfRay;
        float whole=max(1.e-5,length(projected*toUV*ResolvedView.ViewSizeAndInvSize.xy));
        float clearPart=length(clearShift*toUV*ResolvedView.ViewSizeAndInvSize.xy)/whole;
        projected*=max(0.,2.*clearPart-1.-2./whole);
    }
    #undef SEEN_AT
    #undef RAY_UV
    // The engine shrinks the shift by the water in front of this very pixel.
    // Give back what it takes on account of a limb, not of a shallow bed.
    float own=.01*MaterialExpressionSceneDepthWithoutWater(ViewportUVToBufferUV(straightUV),1.e8)-surfV.z;
    float bed=depth/max(.05,-inRay.z)*surfV.z/max(.02,length(surfV));
    ownThick=clamp(saturate(bed/.30)/max(.06,saturate(own/.30)),1.,12.);
}
