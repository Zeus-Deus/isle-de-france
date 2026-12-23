// Carry one actual basket. The decision is made from the heat left in its
// contents, not a visitor, a particular dialogue or the direction of travel.
#include "FilterRun.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <limits>

int main()
{
#ifndef LEMURIA_WIND_SHIFT
    assert(false && "the peels never leave the cabinet when the ward keeps the heat");
#else
    using namespace Lemuria;
    using G=EDryGardenState;
    using B=FWindShift;
    using S=B::EStop;
    auto Tick=[](FFilterRun& Run,double Dt,bool Supply=true){Run.Tick(Dt,G::Closed,Supply);};
    FFilterRun Singles,Pairs,Bypass;
    assert(Pairs.Ledger.Meter.Restore(7));
    Tick(Singles,33.);Tick(Pairs,33.);Bypass=Singles;assert(Bypass.Borrow() && Bypass.Fit());
    for(auto* Run:{&Singles,&Pairs,&Bypass})
    {
        auto& Bin=Run->Rind.Basket;
        assert(!Bin.Started() && Bin.Stop()==S::Rack);
        while(!Run->Wash.Turns())Tick(*Run,.01);
        Tick(*Run,FRindAir::Transit-.04);assert(!Bin.Started());
        Tick(*Run,25.9);assert(Bin.Started()==1 && Bin.Stop()==S::Season && !Bin.Delivered());
        Tick(*Run,.32);assert(Bin.Stop()==S::Pull && Bin.Around()==(Run==&Singles));
        auto P=Bin.Pose();double Peak=P.X,High=P.Z;bool Wind=false,Window=false;
        for(int I=0;I<8000;++I)
        {
            Tick(*Run,.01);
            auto Q=Bin.Pose();
            assert(std::hypot(Q.X-P.X,Q.Z-P.Z)<.016);
            assert(Q.X>=B::Home && Q.X<=B::East && Q.Z>=B::Low && Q.Z<=B::High);
            if(Q.X>B::Throat)assert(Q.Z==B::High);
            if(Q.X<B::Throat)assert(Q.Z==B::Low);
            if(Bin.Stop()==S::Draught)
            {
                assert(Bin.Around() && Q.X==B::East && !Bin.Delivered());Wind=true;
            }
            if(Bin.Stop()==S::Table)
            {
                assert(Q.X==B::Window && Bin.Delivered()==1 && Bin.Started()==1);
                assert(Bin.Dose()>=B::Need && (Run!=&Singles || Wind));Window=true;
            }
            P=Q;Peak=std::max(Q.X,Peak);High=std::max(Q.Z,High);
            if(Window && Q.X==B::Home && Q.Z==B::Low)break;
        }
        assert(Window && P.X==B::Home && P.Z==B::Low && High==B::High);
        assert(Peak==(Run==&Singles?B::East:B::Window) && Wind==(Run==&Singles));
        assert(!Run->Ledger.Meter.Seen() || Run==&Pairs);
        std::printf("%s: peak %.3f, height %.3f, one handover at %.3f\n",Wind?"wind":"direct",Peak,High,B::Window);
    }
    FFilterRun NoAir;Tick(NoAir,500.,false);assert(!NoAir.Rind.Basket.Started());
    // A screen fitted after the long path is chosen cannot recall this load.
    FFilterRun Late;while(Late.Rind.Basket.Stop()!=S::Pull)Tick(Late,.05);
    assert(Late.Rind.Basket.Around() && Late.Borrow() && Late.Fit());
    Tick(Late,36.);assert(Late.Rind.Basket.LongWay()==1 && Late.Rind.Basket.Delivered()==1);
    Tick(Late,750.);assert(Late.Rind.Basket.LongWay()==1 && Late.Rind.Basket.Delivered()>4);
    // One long update must have the same arrivals and visible position as a
    // visitor stopping, going back upstairs and turning to look at the line.
    for(int Rate:{15,30,45,73,120})for(bool Named:{false,true})
    {
        FFilterRun Whole,Near;
        if(Named)assert(Whole.Ledger.Meter.Restore(7));
        Near=Whole;
        for(int Time:{32,45,39,13,28,119,63,102,548,811,43})
        {
            const bool Flow=Time!=63 && Time!=811;
            Tick(Whole,Time,Flow);
            for(int I=0;I<Time*Rate;++I)Tick(Near,1./Rate,Flow);
            const auto& A=Whole.Rind.Basket;const auto& C=Near.Rind.Basket;
            assert(A.Started()==C.Started() && A.Stop()==C.Stop() && A.Delivered()==C.Delivered());
            assert(A.LongWay()==C.LongWay() && A.Around()==C.Around());
            assert(std::abs(A.Dose()-C.Dose())<1.e-6);
            assert(std::abs(A.Pose().X-C.Pose().X)<1.e-6 && std::abs(A.Pose().Z-C.Pose().Z)<1.e-6);
            assert(A.Started()<=Whole.Wash.Turns() && A.Delivered()<=A.Started() && A.Started()-A.Delivered()<=1);
        }
        const auto& A=Whole.Rind.Basket;
        assert(Named?!A.LongWay():A.LongWay()>0 && A.LongWay()<A.Delivered());
        std::printf("%d Hz %s: %llu of %llu took the long way\n",Rate,Named?"pair":"rota",
            (unsigned long long)A.LongWay(),(unsigned long long)A.Delivered());
    }
#endif
}
