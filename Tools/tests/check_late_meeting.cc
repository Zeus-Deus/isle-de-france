#include "Ledger.h"
#include <cassert>
#include <cstring>
#include <cstdio>

// A visitor can go to the register first and watch the next fourth land
// before ever meeting the carrier. That cannot exhaust her conversation.
int main()
{
    using namespace Lemuria;
    using Face=FLedger::EPlate;
    for(int Rate:{15,30,60,165})for(bool Speak:{true,false})
    {
        FLedger Desk;Desk.Enter();const double Dt=1./Rate;
        auto Say=[&](Face F){for(int I=0;I<2*Rate;++I)Desk.Attend(Dt,F,false,true);assert(Desk.Say(F));};
        Say(Face::Gauge);
        for(int I=0;I<Rate*46;++I){Desk.Meter.Tick(Dt,true);Desk.Meter.Watch(Dt,true,true);}
        Say(Face::Gauge);Say(Speak?Face::Public:Face::Seal);Desk.Meter.Tick(48.,true);
        assert(!Desk.Meter.Pending() && !Desk.MetNeri());
        assert(!std::strcmp(Lines[Desk.Card(true)].Name,"FILTER RUN") && "an unseen stranger is talking as a friend");
        auto Prior=Desk.Bits();
        for(int I=0;I<Rate;++I)Desk.Attend(Dt,Face::Filter,false,false);
        assert(!Desk.Say(Face::Filter) && Prior==Desk.Bits());
        Say(Face::Filter);assert(Desk.MetNeri());
        assert(std::strstr(Lines[Desk.Card(true)].Words,"Ada"));
        Say(Face::Filter);assert(std::strstr(Lines[Desk.Card(true)].Words,Speak?"brake":"stairs"));
        const auto Card=Desk.Card(true);auto Saved=Desk.Bits();
        FLedger Cold;assert(Cold.Restore(Saved) && Cold.Card(true)==Card);
        for(int I=0;I<Rate;++I)Cold.Attend(Dt,Face::Filter,false,true);
        assert(!Cold.Say(Face::Filter) && Cold.Bits()==Saved);
    }
    std::puts("Both delivery outcomes leave room for a first and a second knock.");
}
