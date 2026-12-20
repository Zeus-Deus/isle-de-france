#include "ExpeditionState.h"
#include <cassert>
#include <cstdio>
#include <cstring>

// A voluntary note at the wrack line can't take a photograph, sign a
// ledger or answer the person trying to reach you on the main channel.
int main()
{
#ifndef LEMURIA_STRAND_LETTER
    assert(false && "Noemie has no answer for the little claw");
#else
    using namespace Lemuria;
    int Cases=0;
    for(int Opening:{0,1,2})for(int First:{0,1,2})for(int Second:{0,1,2})
    {
        FExpeditionState S;
        if(Opening)assert(S.Reply(Opening));
        const auto Main=S.Message();
        S.Margin.Note(true);assert(S.Reply(2,true));
        const auto Gate=S.Margin.Bits();
        S.Margin.Strand(false);
        assert(!std::strcmp(S.Channel(true).Id,"cuffs") && !S.Sent(true));
        assert(S.Companion()==ECompanionPresence::Remote);
        assert(!S.Reply(-1,true) && !S.Reply(3,true));
        if(First)assert(S.Reply(First,true) && !S.Reply(2,true));
        const auto Previous=S.Margin.StrandBits();
        assert(Previous && S.Sent(true)==First);
        assert(S.Sent()==Opening && S.Message()==Main && S.Margin.Bits()==Gate);
        FExpeditionState Return;
        assert(Return.Margin.Restore(Gate) && Return.Margin.RestoreStrand(Previous));
        Return.Margin.Strand(false);
        assert(Return.Sent(true)==First && Return.Message(true)==S.Message(true));
        Return.Margin.Strand(true);
        assert(!Return.Sent(true));
        assert(!std::strcmp(Return.Channel(true).Id,First==0?"claw":First==1?"cable":"hour"));
        if(Second)assert(Return.Reply(Second,true) && !Return.Reply(1,true));
        const auto Memory=Return.Margin.StrandBits();
        const auto Heard=Return.Message(true);
        Return.Margin.Note(false);
        assert(Return.Sent(true)==2 && Return.Margin.Bits()==Gate && !std::strcmp(Return.Channel(true).Id,"ant"));
        Return.Margin.Strand(false);assert(Return.Message(true)==Heard && Return.Sent(true)==Second);
        assert(Return.Margin.StrandBits()==Memory && !Return.Observations && !Return.CityBits());
        Return.Observe(0);assert(Return.Observations==1 && !Return.Sent());
        assert(Return.Margin.StrandBits()==Memory);
        Return.RestoreObservations(0);assert(!Return.Margin.StrandBits() && !Return.Margin.Bits());
        ++Cases;
    }
    FExpeditionState T;T.Margin.Strand(true);
    assert(!std::strcmp(T.Channel(true).Id,"claw") && T.Reply(1,true));
    assert(!T.Margin.Bits() && !T.Conversations && !T.Sent());
    const auto Original=T.Margin.StrandBits();
    for(unsigned Bad:{2u,4u,8u,13u,17u,49u,63u,64u,256u,~0u})
        assert(!T.Margin.RestoreStrand(Bad) && T.Margin.StrandBits()==Original);
    std::printf("%d quiet, answered, closed and reopened combinations. The gate and exposures are unchanged.\n",Cases);
#endif
}
