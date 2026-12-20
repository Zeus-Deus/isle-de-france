#include "ExpeditionState.h"
#include <cassert>
#include <cstring>
#include <cstdio>

int main()
{
#ifndef LEMURIA_WORKING_SHIFT
    assert(false && "the ledger the player keeps has no connection to the filter run");
#else
    using namespace Lemuria;
    using F=FLedger::EPlate;
    FExpeditionState A;
    const auto Tick=[](FExpeditionState& S,int Frames,F Face=F::None,bool Watch=false){
        auto& L=S.Shift.Ledger;
        for(int I=0;I<Frames;++I)
        {
            S.Shift.Tick(1./60.,S.GardenState(),true);
            L.Meter.Watch(1./60.,Watch,Watch);L.Attend(1./60.,Face,false,S.Shift.Present());
        }
    };
    Tick(A,60*125);assert(A.Shift.Sent()>0 && !A.CityBits() && A.Chapter()==EChapter::Shore);
    A.ReachTideCourt();auto& L=A.Shift.Ledger;assert(L.Enter());
    Tick(A,120,F::Gauge);assert(L.Say(F::Gauge));
    Tick(A,60*49,F::None,true);assert(L.Meter.Seen());
    Tick(A,120,F::Gauge);assert(L.Say(F::Gauge));
    Tick(A,120,F::Public);assert(L.Say(F::Public));
    const auto Pending=A.CityBits();assert(!A.Shift.Washed());
    FExpeditionState B;B.RestoreSaved(2,true,EDryGardenState::Trickle);assert(B.RestoreCity(Pending));
    assert(B.Shift.Ledger.Meter.Pending() && !B.Shift.Washed() && !B.Shift.Sent());
    Tick(B,60*44);assert(B.CityBits()==Pending && !B.Shift.Washed());
    Tick(B,60);assert(B.CityBits()!=Pending && B.Shift.Washed() && B.Shift.Load()==1);
    assert(B.Reply(2));const auto Code=B.CityBits();const auto Proof=B.Message();
    FExpeditionState Back;Back.RestoreSaved(2,true,EDryGardenState::Trickle);
    assert(Back.RestoreCity(Code) && Back.Shift.Washed());
    assert(!Back.Shift.Sent() && Back.Shift.Stock()==0 && Back.Shift.Load()==0);
    Tick(Back,60*41);assert(Back.Shift.Load()==2 && !Back.Shift.Present());
    Tick(Back,60*20);assert(Back.Shift.Sent()==2 && !Back.Shift.Load());
    assert(Back.CityBits()==Code && !std::strcmp(Back.Message(),Proof));
    const auto Sent=Back.Shift.Sent();assert(!Back.RestoreCity(0xffffu) && Back.Shift.Sent()==Sent);
    Back.RestoreObservations(0);assert(!Back.Shift.Washed() && !Back.Shift.Made() && !Back.CityBits());
    std::puts("Off-site labour, pending delivery, wet brake on return and fixed shore dispatch verified.");
#endif
}
