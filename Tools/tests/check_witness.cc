#include "Shares.h"
#include <cassert>
#include <cstdio>

int main()
{
    using namespace Lemuria;
    for(int Rate:{15,24,30,40,60,90,120,165})
    {
        FShares S;S.Tick(43.1,true);
        assert(S.Index()==3 && S.Flowing());
        for(int I=0;I<Rate*250;++I)assert(!S.Watch(1./Rate,true,true));
        auto Blinking=S,Absent=S;
        Blinking.Tick(1.81,true);Blinking.Watch(1./Rate,true,false);
        Absent.Tick(2.,true);
        for(int I=0;I<Rate*2;++I)
        {
            Absent.Tick(1./Rate,true);Blinking.Tick(1./Rate,true);
            assert(!Absent.Watch(1./Rate,true,true));
            assert(!Blinking.Watch(1./Rate,true,true));
        }
        assert(!Blinking.Seen() && !Absent.Seen());
        S.Tick(1.88,true);S.Watch(1./Rate,true,false);
        S.Tick(.02,true);assert(S.Landed());
        for(int I=0;I<Rate*2;++I)assert(!S.Watch(1./Rate,true,true));
        assert(!S.Seen());
        int Recorded=0;
        for(int I=0;I<Rate*118;++I)
        {
            S.Tick(1./Rate,true);
            if(S.Watch(1./Rate,true,true))++Recorded;
        }
        assert(S.Seen() && Recorded==1);
    }
    std::puts("No credit for stale or repeated observations; uninterrupted deliveries witnessed once.");
}
