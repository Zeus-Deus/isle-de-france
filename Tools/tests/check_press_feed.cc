#include "RunSight.h"
#include <cassert>
#include <cmath>
#include <cstdio>

int main()
{
#ifndef LEMURIA_PAPER_FEED
    assert(false && "replies change under the reader's hand without going through the rollers");
#else
    using namespace Lemuria;
    for(int Rate:{15,24,30,40,60,90,120,165})
    {
        double Step=1./Rate;
        FPressRoll Slip;
        using Face=FLedger::EPlate;
        Slip.Set(0);assert(Slip.Held(0) && Slip.From==0 && Slip.To==0);
        Slip.Tick(Step,1,Face::Gauge);assert(!Slip.Held(0) && !Slip.Held(1));
        double Last=0.;int Starts=0;
        for(int I=1;I<Rate*2;++I)
        {
            if(Slip.Tick(Step,I<Rate/8?1:3,Face::Seal))++Starts;
            const double M=Slip.Feed();assert(M>=0. && M<=1.);
            if(Slip.To==1)assert(Slip.From==0 && M>=Last);
            else assert(Slip.To==3 && Slip.From==1);
            if(!Slip.Held(3))assert(!Slip.Selection());
            Last=M;
        }
        assert(Starts==1 && Slip.Held(3) && Slip.Selection()==1.);
        assert(Slip.Feed()==1. && !Slip.Tick(Step,3,Face::Public));
        assert(Slip.Selection()==-1. && !Slip.Tick(Step,3,Face::None) && !Slip.Selection());
        assert(Slip.Tick(Step,4,Face::Seal));
        const auto Part=Slip.Feed();
        assert(!Slip.Tick(0.,2,Face::None) && Slip.Feed()==Part);
        assert(!Slip.Tick(-2.,2,Face::None) && Slip.Feed()==Part);
        for(int I=0;I<Rate;++I)Slip.Tick(Step,4,Face::Public);
        assert(Slip.Held(4) && !Slip.Selection());
        Slip.Set(12);assert(Slip.Held(12) && !Slip.Selection());
    }
    std::puts("Real pressure slip changes, pending replacement preserved, no choice during feed, offline silent.");
#endif
}
