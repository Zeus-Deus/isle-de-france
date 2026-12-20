#include "FilterRun.h"
#include "RunSight.h"
#include <cassert>
#include <cstdio>
#include <limits>
#if __has_include("Knock.h")
#include "Knock.h"
#endif

// A reader has to choose the same piece of paper, then touch real hardware.
// A last-frame change of mind must not be interpreted as either signature.
int main()
{
#ifndef LEMURIA_TOWPATH
    assert(false && "nothing ties the moving roll to a visitor's hand");
#else
    using namespace Lemuria;
    using F=FLedger::EPlate;
    using G=EDryGardenState;
    for(int Rate:{15,24,30,40,60,90,120,165})
    {
        double Dt=1./Rate;
        FFilterRun Run;FKnock Hand;auto& L=Run.Ledger;
        FKnock::FView V;
        auto Frame=[&](double Gap=.009){return Hand.Tick(Run,G::Closed,Dt,V,Gap);};
        auto Hold=[&](double Time){for(int I=0;I<int(std::llround(Time*Rate));++I)Frame();};
        V.See=true;V.Still=true;V.Face=F::Gauge;
        Hold(1.);assert(!L.Here() && !Hand.Begin(L,true));
        V.Visit=true;assert(Frame().Changed);assert(!Hand.Begin(L,true));
        V.Lit=true;Hold(1.);assert(L.Averts() && !Hand.Begin(L,true));
        V.Lit=false;Hold(2.6);assert(!Hand.Begin(L,false) && Hand.Begin(L,true) && !Hand.Begin(L,true));
        Hold(.2);Hand.Cancel(L);Hold(.9);assert(!L.MetSenn() && !Hand.Busy());
        assert(Hand.Begin(L,true));
        for(int I=0;I<Rate*2;++I)Frame(.6);
        assert(!L.MetSenn() && !Hand.Busy() && !Hand.Hits());
        assert(Hand.Begin(L,true));Hold(.2);V.Face=F::None;Hold(1.2);assert(!L.MetSenn());
        V.Face=F::Gauge;Hold(.6);assert(Hand.Begin(L,true));
        int Hits=0,Feeds=0;
        for(int I=0;I<Rate*2;++I)
        {
            auto E=Frame();Hits+=E.Hit;Feeds+=E.Print[0];
            if(E.Hit)assert(E.Changed && Hand.Reach()>.999 && L.MetSenn());
            if(!Hand.Roll[0].Held(1))assert(!Hand.Begin(L,true));
        }
        assert(Hits==1 && Feeds==1 && Hand.Hits()==1 && Hand.Roll[0].Held(1));
        // Missing the change in direction OR the receiving end is not a witness.
        V.Face=F::None;V.Rim=true;V.Heel=true;V.Cut=false;Hold(48.);assert(!L.Meter.Seen());
        V.Cut=true;V.Heel=false;Hold(48.);assert(!L.Meter.Seen());
        V.Heel=true;V.Visit=false;Hold(48.);assert(!L.Meter.Seen());
        V.Visit=true;Hold(48.);assert(L.Meter.Seen() && !L.Offered());
        V.Face=F::Gauge;Hold(1.);assert(Hand.Begin(L,true));Hold(1.6);assert(L.Offered());
        assert(Hand.Roll[0].Held(3));V.Face=F::Public;Hold(.3);assert(!Hand.Begin(L,true));
        V.Face=F::Seal;Hold(.35);assert(!Hand.Begin(L,true));Hold(.4);assert(Hand.Begin(L,true));
        V.Face=F::Public;Hold(1.2);assert(!L.Meter.Signed());
        assert(Hand.Roll[0].Selection()==-1. && Hand.Begin(L,true));Hold(1.6);
        assert(L.Meter.LastReceipt()==EReceipt::NameBoth && L.Meter.Pending());
        assert(Hand.Roll[0].Held(5) && Hand.Hits()==3 && !Hand.Begin(L,true));
        V={};int Writes=0;
        for(int I=0;I<Rate*96;++I){auto E=Frame();Writes+=E.Changed;assert(!E.Hit && !E.Print[0] && !E.Print[1]);}
        assert(!L.Meter.Pending() && Writes==1 && Run.Washed());
        V.Visit=V.See=V.Still=true;V.Face=F::Filter;
        auto E=Frame();assert(Hand.Roll[0].Held(7) && !E.Print[0]);
        for(int I=0;I<Rate*64 && !L.MetNeri();++I)
        {
            Frame();bool Accepted=Hand.Begin(L,true);
            if(!Run.Present())assert(!Accepted);
        }
        assert(L.MetNeri() && Hand.Hits()==4);Hold(1.);
        assert(!Hand.Begin(L,false));
        auto Past=L.Meter.Completed();V={};Hand.Tick(Run,G::Salted,0.,V,0.);
        assert(Past==L.Meter.Completed());
    }
    std::puts("Contact, sight, refusal, uninterrupted consent, return and off-site delivery passed.");
#endif
}
