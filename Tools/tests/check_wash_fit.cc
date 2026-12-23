#include "ExpeditionState.h"
#include <cassert>
#include <cstring>
#include <cstdio>

int main()
{
    using namespace Lemuria;
    FExpeditionState S;S.Observe(0);S.Observe(1);S.ReachTideCourt();
    auto& R=S.Shift;
    assert(R.Ledger.Enter());
    auto& L=R.Ledger;
    for(int I=0;I<90;++I)L.Attend(1./60.,FLedger::EPlate::Filter,false,true);
    assert(L.Say(FLedger::EPlate::Filter) && S.Report(2));
    const auto Old=S.CityBits();const auto Message=S.Message();
    R.Tick(33.,EDryGardenState::Closed,true);assert(R.Borrow());
    // Quit during a carry: the book keeps the old conversation, not an
    // item someone can duplicate by leaving the game on the stairs.
    FExpeditionState Cold;Cold.RestoreSaved(2,true,EDryGardenState::Closed);
    assert(S.CityBits()==Old && Cold.RestoreCity(Old) && !Cold.Shift.InHand() && !Cold.Shift.Fitted());
    assert(R.Fit());
    const auto New=S.CityBits();
    assert(New!=Old && "the installed filter vanishes when the street reloads");
    assert(Cold.RestoreCity(New) && Cold.CityBits()==New && Cold.Shift.Fitted());
    assert(!Cold.Shift.ByHand() && !Cold.Shift.Made() && !Cold.Shift.Sent());
    assert(!std::strcmp(Cold.Message(),Message) && Cold.Sent()==2 && !Cold.Reply(1));
    Cold.Shift.Tick(240.,Cold.GardenState(),true);
    assert(!Cold.Shift.Offered() && !Cold.Shift.Borrow() && Cold.Shift.Brake.Received());
    // The automatic fourth fell during this shift. Debt is not testimony.
    const auto Current=Cold.CityBits();
    assert(Current==(New|1u) && Cold.Shift.Ledger.Meter.Debt() && !Cold.Shift.Ledger.Meter.Seen());
    auto Before=Cold.Shift.Clock();
    assert(!Cold.RestoreCity(New-Old) && !Cold.RestoreCity(New|0x80000000u));
    assert(Cold.CityBits()==Current && Cold.Shift.Clock()==Before);
    // No correspondence is required to do work, and installing a filter
    // gives no testimony to the visitor who never watched the spillway.
    Cold.RestoreObservations(2);Cold.ReachTideCourt();
    assert(!Cold.Shift.Fitted() && Cold.Shift.Ledger.Enter());
    Cold.Shift.Tick(33.,Cold.GardenState(),true);assert(Cold.Shift.Borrow() && Cold.Shift.Fit());
    assert(!Cold.Reportable() && !Cold.Shift.Ledger.Meter.Seen());
    assert(S.RestoreCity(Cold.CityBits()) && S.Shift.Fitted() && !S.Told() && !S.Reportable());
    std::puts("Installed ceramic remembered, no money, testimony, second dispatch or ghost delivery.");
}
