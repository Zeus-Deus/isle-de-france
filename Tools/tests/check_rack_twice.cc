#include <cassert>
#include <cstdio>
#include "Crew.h"

// The kit goes on facing the rack, and the key that put it on takes it off
// again. A second press there is somebody in a hurry, not a change of mind.
int main()
{
    using namespace Lemuria;using S=FCrew::EStop;
    const FPilotChart Chart{};const FFetch Sea{};
    for(int Rate:{15,28,60})
    {
        const double Dt=1./Rate;
        const auto Fit=[&]
        {
            FCrew C;C.State=FCrew::EState::Deck;C.X=-80.2;C.Y=-11.5;
            assert(!C.Dressed() && C.Dress());
            for(int I=0;C.Kit.Busy();++I){assert(I<20*Rate && !C.Dressed());C.Tick(Chart,Sea,0.,Dt,0.,0.,true);}
            assert(C.Kit.Worn() && C.Dressed());return C;
        };
        const auto Run=[&](FCrew& C,double T,double Ahead=0.,double Side=0.)
        {
            for(int I=0;I<T*Rate;++I)C.Tick(Chart,Sea,0.,Dt,Ahead,Side,true);
        };
        {
            // Waiting there changes nothing, nor does a stall. On the way to
            // the rail she is out of the rack's reach before it can be undone.
            auto C=Fit();Run(C,30.);assert(C.Dressed());
            C.Tick(Chart,Sea,0.,Dt,0.,0.,false);assert(C.Dressed());
            assert(C.Seek(S::Rail));
            while(C.Dressed()){assert(C.Walking());Run(C,Dt);}
            assert(!C.Dress());Run(C,4.);
            assert(!C.Walking() && C.Kit.Worn() && C.Range(-52.,-30.)<.1);
        }
        {
            // Asked for by name, it comes off.
            auto C=Fit();assert(C.Seek(S::Bottle));Run(C,1.);
            assert(!C.Dressed() && C.Dress());Run(C,20.);assert(C.Kit.Stowed() && !C.Dressed());
        }
        {
            // And for somebody who went to the rail and thought better of it.
            auto C=Fit();assert(C.Seek(S::Rail));Run(C,4.);
            assert(C.Seek(S::Bottle));Run(C,4.);
            assert(!C.Dressed() && C.Dress());Run(C,20.);assert(C.Kit.Stowed());
        }
    }
    std::puts("Dressed once is dressed: the rack takes it back only when asked.");
}
