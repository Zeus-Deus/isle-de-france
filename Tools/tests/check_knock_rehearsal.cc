#include "Knock.h"
#include <cassert>
#include <cstdio>
#include <limits>

int main()
{
    using namespace Lemuria;
    FKnock Hand;FFilterRun Run;
    auto& L=Run.Ledger;using F=FLedger::EPlate;
    FKnock::FView V;V.Visit=V.See=V.Still=true;V.Face=F::Gauge;
    const auto Tick=[&](double Dt,double Mm){return Hand.Tick(Run,EDryGardenState::Closed,Dt,V,Mm);};
    const double NaN=std::numeric_limits<double>::quiet_NaN();
    for(int I=0;I<400;++I)for(double Dt:{0.,-1.,NaN})assert(!Tick(Dt,.1).Changed);
    assert(!L.Bits() && !L.Meter.Elapsed() && !Run.Made() && !Hand.Hits());
    for(auto Error:{NaN,-.05,1.,.251})
    {
        for(int I=0;I<60;++I)Tick(1./60.,-1.);
        assert(Hand.Begin(L,true));
        for(int I=0;I<61;++I){auto E=Tick(1./60.,Error);assert(!E.Hit && !E.Print[0] && !L.MetSenn());}
    }
    for(int I=0;I<60;++I)Tick(1./60.,-1.);
    assert(Hand.Begin(L,true));
    for(int I=0;I<5;++I)assert(!Tick(.07,.01).Hit);
    V.Still=false;auto E=Tick(.07,.01);assert(!E.Hit && !L.MetSenn());
    for(int I=0;I<100;++I){Hand.Cancel(L);Tick(.07,.01);}
    assert(!Hand.Busy() && !Hand.Hits());
    std::puts("Off-clock is inert, missing and stale contacts rejected through a maximum frame.");
}
