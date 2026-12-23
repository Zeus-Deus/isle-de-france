// The sound at the sorting window prompts Iri to check a household's mark.
// A visitor can ask her to repeat it, not reset a grip or summon a shipment.
#include "FilterRun.h"
#include <cassert>
#include <cstdio>
#include <limits>

int main()
{
#ifndef LEMURIA_OVEN_TURN
    assert(false && "nothing reaches the oven when a real drawer comes home");
#else
    using namespace Lemuria;
    using G=EDryGardenState;
    using B=FOvenTurn;
    const auto Tick=[](FFilterRun& Run,double Dt,bool Supply=true){Run.Tick(Dt,G::Closed,Supply);};
    FFilterRun Dry;
    Tick(Dry,820.,false);
    assert(!Dry.Oven.Checks() && !Dry.Oven.Busy() && !Dry.Oven.Phase());
    assert(Dry.Oven.Ask() && !Dry.Oven.Ask());
    Tick(Dry,2.52,false);
    assert(Dry.Oven.Busy() && Dry.Oven.Invited() && Dry.Oven.Phase()>0. && !Dry.Oven.Checks());
    const double At=Dry.Oven.Phase();
    for(double Invalid:{0.,-1.,std::numeric_limits<double>::quiet_NaN()})
    {
        Tick(Dry,Invalid);assert(!Dry.Oven.Ask() && Dry.Oven.Phase()==At);
    }
    Tick(Dry,12.,false);
    assert(!Dry.Oven.Busy() && !Dry.Oven.Phase() && !Dry.Oven.Checks() && !Dry.Rind.Basket.Delivered());
    for(int Rate:{15,37,60,101})for(bool Pair:{false,true})
    {
        FFilterRun Fine,Coarse;
        if(Pair)assert(Fine.Ledger.Meter.Restore(7));
        Coarse=Fine;
        auto& Bin=Fine.Rind.Basket;auto& Work=Fine.Oven;
        const double Dt=1./Rate;
        int Detours=0,Direct=0;
        double Arrival=-1.,Elapsed=0.;
        for(int Seconds:{110,31,43,370,191,51,63,271})
        {
            const bool Flow=Seconds!=191;
            Tick(Coarse,Seconds,Flow);
            for(int I=0;I<Seconds*Rate;++I)
            {
                const auto Done=Bin.Delivered(),Started=Work.Checks();
                const double Previous=Work.Phase();
                Tick(Fine,Dt,Flow);Elapsed+=Dt;
                if(Bin.Delivered()!=Done){assert(Arrival<0.);Arrival=Elapsed;}
                if(Work.Checks()!=Started)
                {
                    assert(Started+1==Work.Checks() && Work.Checks()==Bin.Delivered());
                    assert(Arrival>0. && std::abs(Elapsed-Arrival-B::Notice)<=Dt+1.e-6);
                    assert(Work.LongWay()==Bin.Around());
                    if(Work.LongWay())++Detours;else ++Direct;
                    Arrival=-1.;
                }
                assert(!Work.Invited() && Work.Phase()>=0. && Work.Phase()<=1.);
                assert(Work.Phase()<=Previous+Dt/B::Span+1.e-7);
                if(Previous>0. && Previous<.98)assert(Work.Phase()>Previous);
            }
            const auto& Far=Coarse.Oven;
            assert(Work.Checks()==Far.Checks() && Work.LongWay()==Far.LongWay());
            assert(Work.Busy()==Far.Busy() && std::abs(Work.Phase()-Far.Phase())<1.e-6);
        }
        assert(Direct>0 && (Pair?Detours==0:Detours>0));
        std::printf("%d Hz %s: %d direct, %d via the east register\n",Rate,Pair?"pair":"rota",Direct,Detours);
    }
    // Ask while the loaded drawer is about to reach the sorting table.
    // The automatic check waits its turn; neither hand teleports to the board.
    FFilterRun Race;
    while(Race.Rind.Basket.Stop()!=FWindShift::EStop::Back && Race.Clock()<300.)Tick(Race,.05);
    assert(Race.Clock()<300. && Race.Oven.Ask());
    FFilterRun Whole=Race;
    for(int I=0;I<600;++I)
    {
        Tick(Race,.015);
        assert(Race.Oven.Invited() && !Race.Oven.Ask() && !Race.Oven.Checks());
    }
    assert(Race.Rind.Basket.Delivered()==1 && Race.Oven.Busy());
    Tick(Race,4.);Tick(Whole,13.);
    assert(Race.Oven.Checks()==1 && Race.Oven.LongWay() && !Race.Oven.Invited());
    assert(Race.Oven.Phase()>.08 && std::abs(Whole.Oven.Phase()-Race.Oven.Phase())<1.e-7);
    assert(!Race.Ledger.Here() && !Race.Ledger.Bits());
    Race.StartShift({},false);
    assert(!Race.Oven.Busy() && !Race.Oven.Phase() && !Race.Oven.Checks() && !Race.Oven.LongWay());
    std::puts("Window notices survive absence and a visitor's interruption, without a second load.");
#endif
}
