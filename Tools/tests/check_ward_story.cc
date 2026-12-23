// What was carried below? Look first, ask first or decide not to ask.
#include "ExpeditionState.h"
#include <cassert>
#include <cstring>
#include <cstdio>

int main()
{
#ifndef LEMURIA_LINEN_WITNESS
    assert(false && "the repair never changes what Oren says about Ada");
#else
    using namespace Lemuria;
    for(int Order=0;Order<2;++Order)for(int Spare=0;Spare<2;++Spare)for(int Shore=0;Shore<3;++Shore)
    {
        FExpeditionState S;S.RestoreSaved(2,true,EDryGardenState::Closed);
        assert(!S.RestoreWard(1) && !S.WardBits());
        assert(S.Shift.Ledger.Enter());
        if(Shore)
        {
            for(int I=0;I<90;++I)S.Shift.Ledger.Attend(1./60.,FLedger::EPlate::Filter,false,true);
            assert(S.Shift.Ledger.Say(FLedger::EPlate::Filter));
            assert(S.Report(Shore));
        }
        if(Spare){S.Shift.Tick(33.,EDryGardenState::Closed,true);assert(S.Shift.Borrow() && S.Shift.Fit());}
        S.Margin.Strand(false);assert(S.Margin.Reply(2));
        const auto City=S.CityBits();const auto Message=S.Message();
        assert(S.Ward.Card()==20 && std::strstr(Lines[S.Ward.Card()].Foot,"KNOCK"));
        if(Order)
        {
            assert(S.Ward.Mend() && !S.Ward.Mend());
            assert(S.Ward.Card()==22 && !S.Ward.Spoken() && S.Ward.Seen());
        }
        assert(S.Ward.Ask() && S.Ward.Spoken());
        if(!Order)
        {
            assert(S.Ward.Card()==21 && !S.Ward.Seen() && !S.Ward.Ask());
            assert(std::strstr(Lines[S.Ward.Card()].Words,"boot"));
            assert(S.Ward.Mend() && S.Ward.Card()==22 && S.Ward.CanAsk());
            assert(S.Ward.Ask());
        }
        assert(S.Ward.Card()==23 && !S.Ward.CanAsk() && !S.Ward.Ask());
        assert(std::strstr(Lines[S.Ward.Card()].Words,"Ada") && std::strstr(Lines[23].Words,"Glass Row"));
        assert(!S.Ward.Mend() && !S.Shift.Ledger.Meter.Seen());
        assert(S.WardBits()==(Order?7u:15u));
        assert(S.CityBits()==City && S.Message()==Message && S.Sent()==Shore);
        FExpeditionState T;T.RestoreSaved(2,true,EDryGardenState::Closed);
        assert(T.RestoreCity(City) && T.Margin.RestoreStrand(S.Margin.StrandBits()));
        assert(T.RestoreWard(S.WardBits()) && T.WardBits()==S.WardBits() && T.Ward.Card()==23);
        assert(T.Message()==Message && T.Shift.Fitted()==bool(Spare) && T.Margin.StrandBits()==S.Margin.StrandBits());
        for(unsigned I=0;I<256;++I)
        {
            FExpeditionState Cold=T;
            const bool Legal=I==1 || I==2 || I==3 || I==7 || I==15;
            assert(Cold.RestoreWard(I)==Legal);
            assert(Cold.WardBits()==(Legal?I:T.WardBits()));
        }
        T.RestoreObservations(2);assert(!T.WardBits() && !T.Ward.Spoken());
    }
    std::puts("Both orders survive a fresh shift, with or without a filter or a shore message.");
#endif
}
