// Heat for a household, not an animation triggered by approaching a bench.
#include "ExpeditionState.h"
#include <cassert>
#include <cmath>
#include <cstdio>

int main()
{
#ifndef LEMURIA_RETURN_HEAT
    assert(false && "the sheets and the peel rack never receive the brake's delivery");
#else
    using namespace Lemuria;
    using G=EDryGardenState;
    using Air=FReturnHeat;
    const auto Tick=[](FFilterRun& Run,double Dt,bool Feed=true){Run.Tick(Dt,G::Closed,Feed);};
    FFilterRun Dry,Twin,Spare;
    assert(Twin.Ledger.Meter.Restore(7));
    Tick(Dry,33.);Tick(Twin,33.);Spare=Dry;
    assert(Spare.Borrow() && Spare.Fit());
    // Installing the filter supplies no heat. A load at the top is no help either.
    for(auto* Run:{&Dry,&Twin,&Spare})
    {
        while(!Run->Sent())Tick(*Run,.01);
        assert(!Run->Brake.Received() && !Run->Wash.Turns());
        while(!Run->Brake.Received())
        {
            assert(Run->Wash.Draw()==Air::EDraw::Cold && !Run->Wash.Wheel() && !Run->Wash.Slide());
            Tick(*Run,.01);
        }
        assert(Run->Wash.Turns()==1 && Run->Wash.Age()<.0100001 && !Run->Wash.Slide());
        Tick(*Run,4.);
        assert(!Run->Wash.Slide() && Run->Wash.Speed()>0.);
    }
    assert(Dry.Wash.Draw()==Air::EDraw::Ward && Twin.Wash.Draw()==Air::EDraw::Pair);
    assert(Spare.Wash.Draw()==Air::EDraw::Bypass && Twin.Wash.Speed()>Dry.Wash.Speed()*3.);
    assert(Spare.Wash.Speed()>Dry.Wash.Speed()*3. && !Spare.Wash.Bonus() && Twin.Wash.Bonus()==1);
    // Fit while the return is hot. No jump in angle, cloth, drying time or velocity.
    auto Late=Dry;Tick(Late,31.);assert(Late.Offered());
    while(Late.Wash.Turns()<2)Tick(Late,.01);
    Tick(Late,6.);const auto Before=Late.Wash;
    assert(Late.Borrow());Tick(Late,0.);assert(Late.Wash.Speed()==Before.Speed());
    assert(Late.Fit() && Late.Wash.Speed()==Before.Speed() && Late.Wash.Wheel()==Before.Wheel());
    Tick(Late,.2);assert(Late.Wash.Speed()>Before.Speed() && Late.Wash.Draw()==Air::EDraw::Bypass);
    Tick(Dry,21.);assert(Dry.Wash.Slide()==1.);
    Tick(Dry,14.);assert(!Dry.Wash.Slide());
    // One ordinary single in four leaves a long airing turn without intervention.
    while(Dry.Wash.Turns()<4)Tick(Dry,.02);
    assert(Dry.Wash.Draw()==Air::EDraw::Rota && Dry.Wash.Bonus()==0);
    // Exact boundaries must survive an unseen long absence as well as manual play.
    for(bool Named:{false,true})for(int Rate:{15,30,60,120,165})
    {
        FFilterRun Whole,Seen;
        if(Named)assert(Whole.Ledger.Meter.Restore(7));
        Seen=Whole;
        const auto Verify=[&]()
        {
            const auto& A=Whole.Wash;const auto& B=Seen.Wash;
            assert(A.Turns()==B.Turns() && A.Turns()+A.Bonus()==Whole.Brake.Received());
            assert(A.Draw()==B.Draw() && A.Bonus()==B.Bonus());
            assert(std::abs(A.Age()-B.Age())<1.e-6 && std::abs(A.Speed()-B.Speed())<1.e-6);
            assert(std::abs(A.Slide()-B.Slide())<1.e-6 && std::abs(A.Dried()-B.Dried())<1.e-6);
            assert(std::abs(std::remainder(A.Wheel()-B.Wheel(),6.283185307179586))<1.e-5);
        };
        for(int Seconds:{483,8,121,63,512})
        {
            const bool Supply=Seconds!=8 && Seconds!=512;
            Tick(Whole,Seconds,Supply);
            for(int I=0;I<Seconds*Rate;++I)
            {
                auto Past=Seen.Wash;Tick(Seen,1./Rate,Supply);
                auto Now=Seen.Wash;
                assert(Now.Turns()+Now.Bonus()==Seen.Brake.Received());
                assert(Now.Slide()>=0. && Now.Slide()<=1. && Now.Speed()>=0. && Now.Speed()<7.);
                assert(Now.Dried()>=Past.Dried() && Now.Dried()-Past.Dried()<=1.01/Rate);
                assert(std::abs(Now.Slide()-Past.Slide())<.8/Rate);
                assert(std::abs(Now.Speed()-Past.Speed())<6.2/Rate);
            }
            Verify();
        }
        assert(Seen.Wash.Draw()==Air::EDraw::Cold && Seen.Wash.Speed()<1.e-6 && !Seen.Wash.Slide());
        assert(Seen.Wash.Turns()>10 && (Seen.Wash.Bonus()>0)==Named);
        std::printf("%d Hz %s: %llu arrivals, %.2f useful seconds, stopped after supply ceased\n",Rate,
            Named?"paired":"single",static_cast<unsigned long long>(Seen.Wash.Turns()),Seen.Wash.Dried());
    }
#endif
}
