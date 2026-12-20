#include <cassert>
#include <cmath>
#include <cstdio>
#include <algorithm>
#if __has_include("Rill.h")
#include "Rill.h"
#endif

// Exercise the exact sample generator that feeds the normal shore mixer.
int main()
{
#if !__has_include("Rill.h")
    assert(false && "the bypass currently sounds like an extra boot landing");
#else
    using Lemuria::FRill;
    struct FSignal {double Left=0.,Right=0.,Peak=0.,Slew=0.;};
    auto Listen=[](float Flow,float Drain,float Bias,bool Strike)
    {
        FRill R;FSignal V;
        R.Aim(Flow,Drain,Bias);if(Strike)R.Trip();
        double Last=0.;
        for(int I=0;I<48000*6;++I)
        {
            auto P=R.Next();
            V.Left+=P.L*P.L;V.Right+=P.R*P.R;
            V.Peak=std::max(V.Peak,std::abs(double(P.L)));
            V.Slew=std::max(V.Slew,std::abs(Last-P.L));Last=P.L;
            assert(std::isfinite(P.L+P.R) && std::abs(P.R)<.47 && V.Peak<.47);
        }
        R.Aim(0.,0.,0.);
        for(int I=0;I<48000*3;++I)R.Next();
        auto Tail=R.Next();assert(Tail.L==0 && Tail.R==0);
        std::printf("stereo energy %.6f %.6f peak %.4f slew %.4f\n",V.Left,V.Right,V.Peak,V.Slew);
        return V;
    };
    const auto Dry=Listen(0.,0.,0.,false),Turn=Listen(0.,0.,0.,true);
    const auto Feed=Listen(.62,0.,-.75,false),Away=Listen(.62,0.,.75,false);
    const auto Gully=Listen(.24,1.,0.,false),Brine=Listen(.08,0.,0.,false);
    assert(!Dry.Peak && Turn.Peak>.035 && Turn.Slew<.14);
    assert(Feed.Left>Away.Left*2. && Feed.Right*2.<Away.Right);
    assert(Brine.Left>0.01 && Feed.Left>Brine.Left*8. && Gully.Left>Brine.Left*9.);
    assert(Feed.Peak>.025 && Gully.Peak>.028 && Feed.Slew<.13);
#endif
}
