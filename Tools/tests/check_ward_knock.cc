// A question on the lower floor has to reach the worker, not just the input handler.
#include "ExpeditionState.h"
#if __has_include("WardDesk.h")
#include "WardDesk.h"
#endif
#include <cassert>
#include <cstdio>

int main()
{
#ifndef LEMURIA_WARD_DESK
    assert(false && "the night desk has no contact or stitching line of sight");
#else
    using namespace Lemuria;
    using F=FWardDesk;
    for(int Rate:{15,30,60,90,120})for(bool First:{false,true})
    {
        double Dt=1./Rate;
        FExpeditionState S;S.RestoreSaved(2,true,EDryGardenState::Closed);S.Shift.Ledger.Enter();
        auto& Visit=S.Ward;
        F Desk;
        F::FView V;V.Standing=V.Clear=V.Still=true;
        V.Eye={105.42,F::Y,-1.90};V.Aim={F::X-V.Eye.X,.0,F::Z+1.90};
        auto Cloth=V;Cloth.Eye={105.4,-4.92,-1.9};
        auto Mark=F::Knot(1.);Cloth.Aim={Mark.X-105.4,Mark.Y+4.92,Mark.Z+1.90};
        assert(F::Face(V) && !F::Face(Cloth) && !F::Darn(V,1.));
        assert(F::Darn(Cloth,1.) && !F::Darn(Cloth,.5) && !F::Darn(Cloth,0.));
        auto High=Cloth;High.Eye.Z=1.94;assert(!F::Darn(High,1.));
        High=V;High.Eye.Z=1.94;assert(!F::Face(High));
        int Hits=0,Reads=0,Changes=0;
        auto Step=[&](F::FView Focus,double Gap=.02,bool Working=false,double Open=1.)
        {
            auto E=Desk.Tick(Visit,Dt,Focus,Open,Working,Gap);
            Hits+=int(E.Hit);Reads+=int(E.Saw);Changes+=int(E.Changed);
            assert(Desk.Reach()>=0. && Desk.Reach()<=1.);
        };
        for(int I=0;I<Rate*2;++I){auto Hidden=Cloth;Hidden.Clear=false;Step(Hidden);Step(High);Step(Cloth,0.,false,0.);}
        assert(!Visit.Seen() && !Desk.Ready(Visit) && !Desk.Begin(Visit,true));
        auto Notice=[&]()
        {
            auto Away=Cloth;Away.Aim.Z+=.34;
            for(int I=0;I<Rate/3;++I)Step(Cloth);
            Step(Away);for(int I=0;I<Rate/3;++I)Step(Cloth);
            assert(!Visit.Seen());
            for(int I=0;I<Rate*2;++I)Step(Cloth);
            assert(Visit.Seen() && !Visit.Answered() && Reads==1);
        };
        if(First)Notice();
        for(int I=0;I<Rate*2;++I)Step(V,.01,true);
        assert(Desk.Reading() && !Desk.Ready(Visit));
        for(int I=0;I<Rate*2;++I)Step(V);
        assert(Desk.Ready(Visit) && !Desk.Begin(Visit,false) && Desk.Begin(Visit,true));
        assert(!Desk.Begin(Visit,true));
        for(int I=0;I<Rate/5;++I)Step(V);
        const double Out=Desk.Reach();Desk.Cancel();
        assert(Out>0. && Desk.Reach()==Out);
        for(int I=0;I<Rate*2;++I)Step(V);
        assert(!Desk.Busy() && !Hits && !Visit.Spoken());
        for(int Bad=0;Bad<4;++Bad)
        {
            assert(Desk.Begin(Visit,true));
            for(int I=0;I<Rate;++I)
            {
                auto Blur=V;Blur.Still=Bad!=1;Blur.Clear=Bad!=2;
                Step(Blur,Bad?0.:.26,Bad==3);
            }
            for(int I=0;I<Rate*2;++I)Step(V);
            assert(Desk.Ready(Visit) && !Hits && !Visit.Spoken());
        }
        auto Ask=[&]()
        {
            for(int I=0;I<Rate*2;++I)Step(V);
            const int Before=Hits;assert(Desk.Begin(Visit,true));
            for(int I=0;I<Rate*2;++I)Step(V);
            assert(Hits==Before+1 && !Desk.Busy() && !Desk.Ready(Visit));
            assert(Desk.Paper.Held(Visit.Card()));
        };
        Ask();
        if(!First){Notice();Ask();}
        assert(Visit.Answered() && Visit.BootFirst()!=First && Visit.Card()==23);
        assert(Hits==(First?1:2) && Changes==Hits+1 && Reads==1);
        assert(!S.Reportable() && !S.Shift.Ledger.Meter.Seen());
        assert(!Desk.Begin(Visit,true));
    }
    std::puts("Five rates: real contact, both orders, no occluded testimony, no reply from the rope.");
#endif
}
