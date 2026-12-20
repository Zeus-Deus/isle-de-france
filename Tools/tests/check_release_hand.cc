#include "Knock.h"
#include <cassert>
#include <cstdio>
#include <cmath>

int main()
{
    using namespace Lemuria;
    for(int Rate:{15,30,60,165})for(double Seconds:{.06,.12,.17,.28,.32})
    {
        double Dt=1./Rate;
        FFilterRun Run;FKnock Hand;auto& L=Run.Ledger;
        FKnock::FView V;V.Visit=V.See=V.Still=true;V.Face=FLedger::EPlate::Gauge;
        auto Tick=[&](){return Hand.Tick(Run,EDryGardenState::Closed,Dt,V,0.);};
        for(int I=0;I<Rate;++I)Tick();
        assert(Hand.Begin(L,true));
        int N=std::max(1,int(Seconds*Rate));
        for(int I=0;I<N;++I)Tick();
        double Last=Hand.Reach();assert(Last>0.);
        Hand.Cancel(L);assert(Last==Hand.Reach() && "an interrupted arm snapped back through the diver");
        for(int I=0;I<Rate;++I)
        {
            auto E=Tick();assert(!E.Hit && !E.Changed && !L.MetSenn());
            double Next=Hand.Reach();assert(Next<=Last+1.e-7 && Last-Next<4.6*Dt);Last=Next;
        }
        assert(!Hand.Busy() && !Hand.Hits());
    }
    std::puts("No last-frame signatures, instantaneous hand changes or phantom knocks after release.");
}
