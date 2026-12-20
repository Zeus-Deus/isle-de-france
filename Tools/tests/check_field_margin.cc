#include "ExpeditionState.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <limits>
#if __has_include("FieldMargin.h")
#include "FieldMargin.h"
#endif

// A still eye, not proximity or quest state, earns an optional exchange.
int main()
{
#if !__has_include("FieldMargin.h")
    assert(false && "the natural history margin is missing");
#else
    using namespace Lemuria;
    for(int Rate:{15,24,30,40,60,90,120,165})
    {
        FRailWatch Watch;
        auto See=[&](double R,double Dot,bool Clear,double Speed,bool Catch=false)
        {
            Watch.Tick(1./Rate,R,Dot,Clear,Speed,Catch);
        };
        for(int I=0;I<Rate*2;++I)See(.95,.999,false,.0);
        assert(!Watch.Ready() && !Watch.Strike());
        for(int I=0;I<Rate*2;++I)See(.95,.98,true,.0);
        assert(!Watch.Ready());
        for(int I=0;I<Rate*2;++I)See(2.84,.999,true,.0);
        assert(!Watch.Ready());
        for(int I=0;I<Rate*2;++I)See(.95,.999,true,.46,true);
        assert(!Watch.Ready() && !Watch.Strike());
        for(int I=0;I<Rate/2;++I)See(.95,.999,true,.0);
        assert(!Watch.Ready());
        See(.95,.999,false,.0,true);
        for(int I=0;I<Rate/2;++I)See(1.42,.998,true,.0);
        assert(!Watch.Ready());
        for(int I=0;I<Rate;++I)See(1.42,.998,true,.0);
        assert(Watch.Ready() && !Watch.Strike());
        See(1.42,.998,true,.0,true);assert(Watch.Strike());
        See(1.42,.998,false,.0);assert(!Watch.Ready());
        for(int I=0;I<Rate;++I)See(.91,.995,true,.07);
        assert(Watch.Ready() && Watch.Strike());
        for(int I=0;I<Rate*9;++I)See(.91,.995,true,.07);
        assert(Watch.Ready() && !Watch.Strike());
        See(.91,std::numeric_limits<double>::quiet_NaN(),true,.03);
        assert(!Watch.Ready());
    }
    FExpeditionState Story;Story.Observe(0);
    assert(Story.Reply(2) && !Story.Reply(1,true));
    const auto Previous=Story.Conversations;
    const auto Before=Story.Message();
    Story.Margin.Note(false);
    assert(!std::strcmp(Story.Channel(true).Id,"fold") && !Story.Sent(true));
    assert(Story.Reply(1,true) && !Story.Reply(2,true));
    assert(Story.Sent(true)==1 && Story.Sent()==2 && std::strstr(Story.Message(true),"gap"));
    const auto Slip=Story.Margin.Bits();
    auto Other=Story;Other.Margin={};Other.Margin.Note(false);assert(Other.Reply(2,true));
    Other.Margin.Note(true);Story.Margin.Note(true);
    assert(!Story.Sent(true) && !Other.Sent(true));
    assert(std::strcmp(Story.Message(true),Other.Message(true)));
    assert(Story.Reply(2,true));Story.Margin.Note(false);assert(Story.Sent(true)==2);
    assert(Story.Conversations==Previous && !std::strcmp(Before,Story.Message()));
    auto First=Story;First.Margin={};First.Margin.Note(true);
    assert(!std::strcmp(First.Channel(true).Id,"ant") && First.Reply(1,true));
    FExpeditionState BeforePhoto;
    BeforePhoto.Margin.Note(false);
    assert(BeforePhoto.Reply(2,true));
    assert(BeforePhoto.Conversations==0 && BeforePhoto.Companion()==ECompanionPresence::Remote);
    assert(!std::strcmp(BeforePhoto.Channel().Id,"proof") && !BeforePhoto.Sent());
    BeforePhoto.ReachTideCourt();assert(BeforePhoto.Companion()==ECompanionPresence::Echo);
    FExpeditionState Reload;assert(Reload.Margin.Restore(Story.Margin.Bits()));
    assert(Reload.Sent(true)==2 && !std::strcmp(Reload.Message(true),Story.Message(true)));
    assert(Reload.Margin.Restore(Slip) && Reload.Sent(true)==1);
    for(unsigned Bad:{2u,4u,8u,13u,17u,49u,63u,64u,256u,~0u})
        assert(!Reload.Margin.Restore(Bad) && Reload.Margin.Bits()==Slip);
    Story.RestoreObservations(0);assert(Story.Margin.Bits()==0);
    std::puts("Day gecko: watching, feeding, disclosure, return and separate memory passed.");
#endif
}
