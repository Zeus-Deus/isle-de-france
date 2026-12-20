#include "FilterRun.h"
#include <cassert>
#include <cmath>
#include <limits>

int main()
{
#ifndef LEMURIA_HOUSE_CLOCK
    assert(false && "the workers' secondary poses would resume on the visitor's time");
#else
    using namespace Lemuria;
    for(int Rate:{15,30,40,60,120,165})
    {
        FFilterRun A,B;const auto State=EDryGardenState::Closed;
        A.Tick(0.,State,true);A.Tick(-4.,State,true);
        A.Tick(std::numeric_limits<double>::quiet_NaN(),State,true);
        assert(!A.Clock());
        for(int Pass=0;Pass<3;++Pass)
        {
            for(int I=0;I<59*Rate;++I)A.Tick(1./Rate,State,Pass!=1);
            B.Tick(59.,State,Pass!=1);
            assert(std::abs(A.Clock()-B.Clock())<1.e-8);
            assert(B.Clock()==59.*(Pass+1));
            assert(A.Sent()==B.Sent() && A.Load()==B.Load() && A.Work()==B.Work());
            assert(A.Ledger.Meter.Completed()==B.Ledger.Meter.Completed());
            assert(A.Ledger.Meter.Abandoned()==B.Ledger.Meter.Abandoned());
        }
        A={};assert(!A.Clock());A.Tick(90000.,State,true);assert(A.Clock()==86400.);
    }
#endif
}
