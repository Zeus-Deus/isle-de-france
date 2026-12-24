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
    float clearTo=0.,metAt=-1.,metGap=0.;
    [unroll] for(int stepIdx=1;stepIdx<=14;++stepIdx)
    {
        float part=float(stepIdx)/14.;
        float3 rayAt=lerp(surfV,bedV,part);
        float2 seenUV=saturate(straightUV+(rayAt.xy/max(.06,rayAt.z)-surfRay)*toUV);
        float seen=.01*MaterialExpressionSceneDepthWithoutWater(ViewportUVToBufferUV(seenUV),1.e8);
        // Nearer than the water itself is a hand held above it. The engine
        // already refuses those samples.
        float gap=rayAt.z-seen;
        bool stopped=metAt<0. && gap>.012 && seen>surfV.z;
        if(stopped){metAt=part;metGap=gap;}
        else if(metAt<0.)clearTo=part;
    }
    if(metAt>0.)
    {
        // Halve the last step to find the edge.
        float from=clearTo,to=metAt;
        [unroll] for(int halfIdx=0;halfIdx<4;++halfIdx)
        {
            float part=.5*(from+to);
            float3 rayAt=lerp(surfV,bedV,part);
            float2 seenUV=saturate(straightUV+(rayAt.xy/max(.06,rayAt.z)-surfRay)*toUV);
            float gap=rayAt.z-.01*MaterialExpressionSceneDepthWithoutWater(ViewportUVToBufferUV(seenUV),1.e8);
            if(gap>.012){to=part;metGap=gap;}else from=part;
        }
        // A limb is about a hand thick. Deeper than that the ray went by
        // behind it, and only the water beside the edge is there to show.
        float stopAt=metGap<.13?to:from;
        float3 rayAt=lerp(surfV,bedV,stopAt);
        projected=rayAt.xy/max(.06,rayAt.z)-surfRay;
    }
    // The engine shrinks the shift by the water in front of this very pixel.
    // Give back what it takes on account of a limb, not of a shallow bed.
    float own=.01*MaterialExpressionSceneDepthWithoutWater(ViewportUVToBufferUV(straightUV),1.e8)-surfV.z;
    float bed=depth/max(.05,-inRay.z)*surfV.z/max(.02,length(surfV));
    ownThick=clamp(saturate(bed/.30)/max(.06,saturate(own/.30)),1.,12.);
}
