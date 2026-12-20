#include "ExpeditionState.h"
#include <cassert>
#include <cstring>
#include <cstdio>

int main()
{
    using namespace Lemuria;
    FExpeditionState S;S.Observe(0);S.Observe(1);S.ReachTideCourt();
    assert(S.Chapter()==EChapter::TideCourt);
#ifndef LEMURIA_LEDGER
    assert(false && "nobody remembers a visit beyond the gauge");
#else
    const auto Prior=S.Conversations;
    auto& Street=S.Shift.Ledger;
    assert(Street.Enter());assert(S.Chapter()==EChapter::Lemuria);
    assert(!std::strcmp(S.ChapterName(),"lemuria") && S.Observations==2);
    // The operator does not have a live transcript of the works. Even
    // if we've made a choice here, nothing has been sent to Noemie.
    assert(S.ChannelIndex()==6 && !S.Told());
    assert(!S.Report(1));
    using F=FLedger::EPlate;
    auto Talk=[&](F Face){for(int I=0;I<120;++I)Street.Attend(1./60.,Face,false,true);assert(Street.Say(Face));};
    Talk(F::Gauge);Talk(F::Filter);
    assert(S.ChannelIndex()==14 && !S.Sent());
    for(int I=0;I<46*60;++I){S.Shift.Tick(1./60.,S.GardenState(),true);Street.Meter.Watch(1./60.,true,true);}
    Talk(F::Gauge);auto Other=S;Talk(F::Public);
    assert(!S.Told() && S.ChannelIndex()==15);
    assert(S.Reply(1) && !S.Reply(2) && S.Told() && S.Sent()==1);
    assert(S.Conversations==Prior && std::strstr(S.Message(),"Ada"));
    assert(Other.Reply(2) && Other.Sent()==2);const auto Was=Other.Message();
    for(int I=0;I<120;++I)Other.Shift.Ledger.Attend(1./60.,F::Seal,false,true);
    assert(Other.Shift.Ledger.Say(F::Seal));
    assert(Other.ChannelIndex()==14 && !std::strcmp(Was,Other.Message()) && !Other.Reply(1));
    for(auto T:{S,Other})
    {
        auto Saved=T.CityBits();
        FExpeditionState Back;assert(!Back.RestoreCity(Saved));
        Back.RestoreSaved(2,true,EDryGardenState::Closed);assert(Back.RestoreCity(Saved));
        assert(Back.CityBits()==T.CityBits() && Back.Sent()==T.Sent() && !std::strcmp(Back.Message(),T.Message()));
        assert(Back.Observations==2 && Back.Shift.Ledger.Meter.Pending());
        assert(!Back.RestoreCity(0xffffu) && Back.CityBits()==T.CityBits());
        Back.Margin.Note(true);assert(Back.Reply(2,true) && Back.CityBits()==T.CityBits());
        Back.RestoreObservations(0);assert(!Back.CityBits() && Back.Chapter()==EChapter::Shore);
    }
    std::puts("Meetings, concealed and named deliveries, outgoing message kept across later decisions and restoration.");
#endif
}
