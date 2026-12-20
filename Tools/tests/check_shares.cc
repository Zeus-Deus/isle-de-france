#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <limits>
#if __has_include("Shares.h")
#include "Shares.h"
#endif

// Verify the shift without any player, light, animation or guide state.
int main()
{
#if !__has_include("Shares.h")
    assert(false && "nobody takes the fourth share while the player is away");
#else
    using namespace Lemuria;
    using Bin=EShare;
    using Decision=EReceipt;
    for(int Rate:{15,24,30,40,60,90,120,165})
    {
        FShares S;
        auto Pass=[&](double Seconds,bool Water=true){
            for(int I=0;I<int(std::llround(Seconds*Rate));++I)S.Tick(1./Rate,Water);
        };
        assert(!S.Signed() && !S.Debt() && !S.Seen() && !S.Completed());
        S.Tick(-1.,true);S.Tick(std::numeric_limits<double>::quiet_NaN(),true);
        assert(S.Elapsed()==0. && S.Index()==0 && S.Bowl()==0.);
        // A real drop and recovery cost time. Interrupting a fall does not
        // earn a delivery, or buy a faster restart on the next channel.
        Pass(6.);assert(S.Bowl()>.24 && S.Bowl()<1. && !S.Completed());
        Pass(5.,false);assert(!S.Completed() && S.Bowl()==0.);
        Pass(1.);assert(S.Index()==1 && S.Completed()==0 && S.Abandoned()==1);
        Pass(24.);assert(S.Index()==3 && S.Completed()==2 && S.Abandoned()==1);
        assert(S.Promised()==Bin::Menders && S.Destination()==Bin::Ward);
        assert(!S.Endorse(Decision::NameBoth));
        // Turning up at the sound is enough to get curious, but cannot
        // establish which outlet took the water. It has already stopped.
        auto Late=S;Late.Tick(9.02,true);
        assert(Late.Landed() && !Late.Flowing());
        for(int I=0;I<Rate*2;++I){Late.Tick(1./Rate,true);Late.Watch(1./Rate,true,true);}
        assert(!Late.Seen() && !Late.Endorse(Decision::NameBoth) && "witness arrived after the delivery");
        Pass(12.);assert(S.Debt() && S.Count(Bin::Ward)==2 && S.Count(Bin::Menders)==0);
        assert(S.Count(Bin::Beds)==1 && !S.Seen() && !S.Endorse(Decision::NameBoth));
        // No camera can change the distribution. Active queues, the last
        // lift and its destination must agree at the same instant.
        FShares Watching=S;
        for(int I=0;I<Rate*96;++I)
        {
            S.Tick(1./Rate,true);
            Watching.Tick(1./Rate,true);
            Watching.Watch(1./Rate,true,true);
            assert(Watching.Completed()==S.Completed() && Watching.Bowl()==S.Bowl());
            assert(S.Index()==Watching.Index() && S.Destination()==Watching.Destination());
        }
        assert(Watching.Seen() && !S.Seen());
        assert(S.Count(Bin::Ward)==6 && S.Count(Bin::Menders)==0);
        assert(S.Count(Bin::Beds)==3 && S.Count(Bin::Kitchen)==2);
        assert(S.Completed()==11 && S.Abandoned()==1 && S.Index()==0);
        assert(Watching.Endorse(Decision::NameBoth));
        assert(Watching.Signed() && !Watching.Endorse(Decision::KeepQuiet));
        assert(Watching.Pending());
        // Late evidence is never allowed to redirect an active stream.
        Pass(36.);assert(S.Index()==3);
        auto Refused=S;
        for(int I=0;I<Rate*11;++I){S.Tick(1./Rate,true);S.Watch(1./Rate,true,false);}
        assert(!S.Seen());
        for(int I=0;I<Rate*11;++I){Refused.Tick(1./Rate,true);Refused.Watch(1./Rate,false,true);}
        assert(!Refused.Seen());
        auto Pending=Watching;
        for(int I=0;I<Rate*36;++I)Pending.Tick(1./Rate,true);
        assert(Pending.Index()==3 && Pending.Destination()==Bin::Menders);
        for(int I=0;I<Rate*12;++I)Pending.Tick(1./Rate,false);
        assert(Pending.Pending() && Pending.Count(Bin::Menders)==0);
        for(int I=0;I<Rate*48;++I)Pending.Tick(1./Rate,true);
        assert(!Pending.Pending() && Pending.Count(Bin::Menders)==1 && Pending.Signed());
        assert(Pending.LastReceipt()==Decision::NameBoth);
        FShares Other;assert(Other.Restore(Watching.Bits()));
        assert(Other.Pending() && Other.Seen() && Other.Signed() && Other.Debt());
        auto Unmarked=Refused;
        for(int I=0;I<Rate*60;++I){Unmarked.Tick(1./Rate,true);Unmarked.Watch(1./Rate,true,true);}
        assert(Unmarked.Seen() && Unmarked.Endorse(Decision::KeepQuiet));
        assert(!Unmarked.Endorse(Decision::NameBoth));
        auto Prior=Unmarked.Count(Bin::Ward);
        for(int I=0;I<Rate*48;++I)Unmarked.Tick(1./Rate,true);
        assert(!Unmarked.Pending() && Unmarked.Count(Bin::Ward)==Prior+2);
        assert(Unmarked.LastReceipt()==Decision::KeepQuiet);
        FShares Restored;
        for(auto* Source:{&Pending,&Unmarked,&Watching})
        {
            assert(Restored.Restore(Source->Bits()));
            assert(Restored.Bits()==Source->Bits() && Restored.LastReceipt()==Source->LastReceipt());
            const auto Memorised=Restored.Bits();
            for(unsigned Bad:{2U,4U,8U,12U,16U,31U,32U,255U,~0U})
                assert(!Restored.Restore(Bad) && Restored.Bits()==Memorised);
        }
        std::printf("%d Hz, fourth diverted, interruption lost, both witnessed decisions and retry passed.\n",Rate);
    }
#endif
}
