#include <cassert>
#include <cstdio>
#if __has_include("StreamPacing.h")
#include "StreamPacing.h"
#endif

// A sustained GPU backlog once cost an entire video attachment. The idle
// limiter and one long compile must NOT cause a low-quality start or flicker.
int main()
{
#if !__has_include("StreamPacing.h")
    std::puts("no bounded response to sustained slow readback");return 1;
#else
    using Lemuria::FStreamPacing;
    for(int Cap:{48,56,60,74,92,100})
    {
        double T=0.;FStreamPacing Meter(Cap);
        auto Frame=[&](double Delay,bool Active=true){T+=Delay;return Meter.Sample(T,Active);};
        for(int I=0;I<800;++I)assert(Frame(.1,false)==Cap);
        for(int I=0;I<120;++I)assert(Frame(I==4?.43:.036)==Cap);
        for(int I=0;I<240;++I)assert(Frame(I%10==0?.106:.037)==Cap);
        // Match a shared GPU running 120-180 ms per draw. A three-slot
        // capture cannot wait for an entire second of over-budget frames.
        for(int I=0;I<7;++I)Frame(I%2?.13:.16);
        assert(Meter.Scale<=std::min(Cap,55));
        for(int I=0;I<180;++I)assert(Frame(.14)>=48);
        assert(Meter.Scale==48);
        for(int I=0;I<500;++I)assert(Frame(.1,false)==48);
        for(int I=0;I<25;++I)assert(Frame(.036)==48);
        for(int I=0;I<1100;++I)assert(Frame(.036)<=Cap);
        assert(Meter.Scale==Cap);
        for(int I=0;I<260;++I)assert(Frame(.046)==Cap);
        std::printf("%d%%: held idle, protected freshness, recovered without exceeding the request\n",Cap);
    }
#endif
}
