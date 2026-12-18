#include <cassert>
#include <cstdio>
#if __has_include("Channel.h")
#include "Channel.h"
#endif

// A dangling kick has both a lower and an upper reach bound.
int main()
{
#if !__has_include("Channel.h")
    return 1;
#else
    using namespace Lemuria;double Short=100.,Long=0.,Pace=0.;
    auto Last=FChannel::Seat(0.);
    for(int I=1;I<=10000;++I)
    {
        double T=I*.001;const auto Now=FChannel::Seat(T);
        for(int Leg:{0,1})
        {
            const auto A=Last.Foot[Leg],B=Now.Foot[Leg];
            const double Gap=std::hypot(Now.HipY-B.Y,Now.HipZ-B.Z-10.);
            Short=std::min(Short,Gap);Long=std::max(Long,Gap);
            Pace=std::max(Pace,std::hypot(A.Y-B.Y,A.Z-B.Z)*1000./FBoarding::Period);
            if(!B.Moving && !A.Moving)assert(std::hypot(A.Y-B.Y,A.Z-B.Z)<.0001);
            if(!B.Moving)assert(B.Z>=-40.91);
        }
        Last=Now;
    }
    std::printf("wet joint span %.3f…%.3f, shoe speed %.3f cm/s\n",Short,Long,Pace);
    assert(Short>31.5 && Long<83.04 && Pace<580.);
#endif
}
