#pragma once

namespace Lemuria
{
// Until Ada's first photograph has been repeated, the trail key leads to the
// tripod the packet asks for. The trail inland starts beside it and goes the
// other way, and the second camera won't open without the first print.
struct FFirstLead
{
    enum class EWay {Trail,Straight,Back};
    static constexpr double Near=1600.,There=40.;
    static constexpr EWay Choose(int Prints,bool Returning,double Distance)
    {
        if(Prints>0 || Returning)return EWay::Trail;
        return Distance<Near?EWay::Straight:EWay::Back;
    }
    // The path ends a step short of the camera. Finish the walk only if it
    // really ended there, not where somebody took over.
    static constexpr bool Finish(bool Leading,bool Guiding,double Distance)
    {
        return Leading && !Guiding && Distance>There*.33 && Distance<500.;
    }
};

// A frame may stand for this much of the game's time. Past it the world slows
// down rather than leap. Lifting the screen gives up above a tenth of a second,
// so stay under that in double precision too.
struct FFrameTime
{
    static constexpr float Longest=.0999f;
    static constexpr float Of(float Seconds){return Seconds<Longest?Seconds:Longest;}
};
}
