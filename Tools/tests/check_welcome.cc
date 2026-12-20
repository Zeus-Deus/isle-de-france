#include "ExpeditionState.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <cmath>
#if __has_include("Ledger.h")
#include "Ledger.h"
#endif

// A visit, a conversation, a witnessed delivery and an intervention are
// different events. The next visitor may encounter the carrier first.
int main()
{
#ifndef LEMURIA_LEDGER
    assert(false && "nobody at the intake can answer a visitor");
#else
    using namespace Lemuria;
    for(int Rate:{15,24,30,40,60,90,120,165})
    {
        FLedger A;
        using Face=FLedger::EPlate;
        const double Step=1./Rate;
        auto Time=[&](FLedger& L,double Seconds,Face F,bool Glare=false,bool Carrier=true){
            for(int I=0;I<int(std::llround(Seconds*Rate));++I)L.Attend(Step,F,Glare,Carrier);
        };
        assert(!A.Bits() && !A.Say(Face::Gauge) && !A.Say(Face::Filter));
        A.Meter.Tick(96.,true);
        assert(!A.Bits() && A.Meter.Count(EShare::Ward)==4 && !A.Meter.Seen());
        A.Enter();assert(A.Bits() && !A.MetSenn() && !A.MetNeri());
        auto ByCarrier=A;
        Time(ByCarrier,3.,Face::Filter,false,false);assert(!ByCarrier.Say(Face::Filter));
        Time(ByCarrier,1.,Face::Filter);assert(ByCarrier.Say(Face::Filter));
        assert(ByCarrier.MetNeri() && !ByCarrier.MetSenn());
        assert(ByCarrier.Card(true)!=A.Card(true));
        Time(A,.22,Face::Gauge);assert(!A.Say(Face::Gauge));
        Time(A,1.,Face::Gauge,true);assert(A.Averts() && !A.Say(Face::Gauge));
        Time(A,2.,Face::None);assert(!A.Averts() && !A.Say(Face::Gauge));
        Time(A,1.,Face::Gauge);assert(A.Say(Face::Gauge));
        assert(A.MetSenn() && !A.MetNeri() && !A.Say(Face::Gauge));
        assert(std::strstr(Lines[A.Card(false)].Words,"two of you"));
        assert(!A.Say(Face::Public) && !A.Say(Face::Seal));
        Time(A,3.,Face::Public);assert(!A.Say(Face::Public));
        for(int I=0;I<Rate*46;++I){A.Meter.Tick(Step,true);A.Meter.Watch(Step,true,true);A.Attend(Step,Face::None,false,true);}
        assert(A.Meter.Seen() && !A.Meter.Signed());
        Time(A,1.,Face::Public);assert(!A.Say(Face::Public) && "no signature before the words");
        Time(A,1.,Face::Gauge);assert(A.Say(Face::Gauge));
        Time(A,2.4,Face::None);assert(A.Offered());
        assert(!A.Say(Face::Public) && !A.Say(Face::Seal));
        Time(A,.39,Face::Seal);Time(A,.3,Face::Public);assert(!A.Say(Face::Public));
        auto Other=A;
        Time(A,1.,Face::Public);Time(Other,1.,Face::Seal);
        assert(A.Say(Face::Public) && Other.Say(Face::Seal));
        assert(A.Meter.Pending() && Other.Meter.Pending() && !A.Say(Face::Seal));
        FLedger B,C;assert(B.Restore(A.Bits()) && C.Restore(Other.Bits()));
        assert(B.Meter.Pending() && C.Meter.Pending() && !B.Averts() && !B.Say(Face::Gauge));
        assert(B.Meter.LastReceipt()==EReceipt::NameBoth && C.Meter.LastReceipt()==EReceipt::KeepQuiet);
        assert(B.MetSenn() && !B.MetNeri() && B.Card(false)!=C.Card(false));
        B.Meter.Tick(48.,true);C.Meter.Tick(48.,true);
        assert(B.Meter.Count(EShare::Menders)==1 && C.Meter.Count(EShare::Menders)==0);
        assert(!B.Meter.Pending() && B.Card(true)!=C.Card(true));
        assert(B.Bits()!=A.Bits());
        for(auto* Source:{&A,&ByCarrier,&B,&C})
        {
            FLedger Z;assert(Z.Restore(Source->Bits()));
            assert(Z.Bits()==Source->Bits() && Z.Card(false)==Source->Card(false) && Z.Card(true)==Source->Card(true));
        }
        const auto Old=B.Bits();
        for(auto Bad:{1u,2u,4u,16u,31u,99999u,~0u})assert(!B.Restore(Bad) && Old==B.Bits());
    }
    std::puts("Independent meetings, no recipient in an empty chair, glare, testimony before choice, durable and deferred responses passed.");
#endif
}
