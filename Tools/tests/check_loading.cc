#include "FilterRun.h"
#include <cassert>
#include <cstdio>

int main()
{
#ifndef LEMURIA_LATCHED_LOAD
    assert(false && "the sling has no way to know what is on the rack before transfer");
#else
    using namespace Lemuria;
    for(int Rate:{15,30,60,165})
    {
        FFilterRun Run;
        int Handoffs=0,Count=0;
        for(int I=0;I<Rate*380;++I)
        {
            using F=FFilterRun::EWork;
            const auto State=Run.Work();const auto Rack=Run.Stock();
            Run.Tick(1./Rate,EDryGardenState::Closed,true);
            if(Run.Work()==F::Bind)
            {
                if(State!=F::Bind)Count=Run.Manifest();
                assert(Count==Run.Manifest() && Count && Run.Stock()>=Count && !Run.Load());
            }
            else if(Run.Work()==F::Lift && State==F::Bind)
            {
                ++Handoffs;
                assert(Count==Run.Load() && Run.Manifest()==Count && Rack>=Count);
            }
            else assert(Run.Manifest()==Run.Load());
            assert(Run.Progress()>=0. && Run.Progress()<=1.);
        }
        assert(Handoffs>=7);
    }
    std::puts("Loaded filters stay on one manifest through the lift.");
#endif
}
