#include <cassert>
#include <cmath>
#include <cstdio>
#if __has_include("Sluice.h")
#include "Sluice.h"
#endif

// A forearm takes time to arrive. No unloaded crank moving in anticipation
// of an input; check the same two gates at all supported update rates.
int main()
{
#if !__has_include("Sluice.h")
    std::fputs("no interlocked channel\n",stderr);return 1;
#else
    using namespace Lemuria;
    for(int Rate:{15,20,24,28,40,60,90,120})
    {
        FSluice Door;
        int Rings=0;
        for(int I=0;I<2;++I)
        {
            const double X=9.12+I*10.;
            assert(Door.Pull(I,X,-1.65,-1.45,-30.,-7.5,true));
            for(int K=1;K<=Rate*8;++K)
            {
                const double Old=Door.Head,T=double(K)/Rate;
                Door.Step(1./Rate,X,true);
                if(T<.46)assert(Door.Handle[I]==0. && "handle moves before contact");
                if(T>.82)assert(Door.Handle[I]>.99);
                if(T<.81)assert(!Door.Raise[I]);
                assert(std::abs(Door.Handle[I]-std::clamp(2.85*(T-.46),0.,1.))<1.e-6);
                if((Old<.5)!=(Door.Head<.5))++Rings;
                assert(Door.Raise[0]*Door.Raise[1]==0.);
            }
            assert(Door.Through(I));
        }
        assert(Rings==1);
        Door.Step(.04,30.,true);
        for(int K=0;K<10*Rate;++K)
        {
            const double Old=Door.Head;
            Door.Step(1./Rate,15.2,true);
            if((Old<.5)!=(Door.Head<.5))++Rings;
        }
        assert(Rings==2 && Door.Through(0));
        std::printf("%d Hz, one pressure crossover in each direction, pull follows wrist\n",Rate);
    }
#endif
}
