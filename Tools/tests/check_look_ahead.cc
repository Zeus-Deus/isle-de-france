#include "WorkRig.h"
#include "FilterRun.h"
#include <cassert>
#include <cstdio>
#if __has_include("Glance.h")
#include "Glance.h"
#endif

int main()
{
#ifndef LEMURIA_LOOK_AHEAD
    assert(false && "the carrier looks up in the middle of setting down the clay");
#else
    using namespace Lemuria;
    for(int Hz:{15,30,60,165})
    {
        FFilterRun Run,Other;
        FGlance Neri(true),Senn;
        int Freight=0,Sort=0,Averted=0,Steps=0;double First=-1,At=-1;
        using W=FFilterRun::EWork;
        for(int I=0;I<Hz*164;++I)
        {
            double T=double(I)/Hz;
            Run.Tick(1./Hz,EDryGardenState::Closed,true);
            Other.Tick(1./Hz,EDryGardenState::Closed,true);
            const bool AtRack=Run.Present();
            auto C=FGlance::Carrier(Run);auto M=FGlance::Measure(Run.Ledger);
            if(Run.Work()==W::Carry || Run.Work()==W::Return)
            {
                assert(C.Occupied);
                if(C.Job.Z>-.37)++Steps;
            }
            if(Run.Work()==W::Unload || Run.Work()==W::Release)assert(C.Occupied);
            if(Run.Work()==W::Carry && C.Job.Z<-.46 && First<0.)First=T;
            if(Run.Work()==W::Unload && At<0.)At=T;
            C.Near=M.Near=true;C.Guest=M.Guest={1.94,.39,.02};C.Tap=M.Tap=(I%(Hz*3)==Hz);
            Neri.Tick(1./Hz,C);Senn.Tick(1./Hz,M);
            if(AtRack)Sort+=Neri.Attending();
            else Freight+=Neri.Attending();
            if(Run.Ledger.Meter.Flowing() && Run.Ledger.Meter.Elapsed()>8.44)Averted+=Senn.Attending();
            assert(Other.Made()==Run.Made() && Other.Load()==Run.Load() && Other.Sent()==Run.Sent());
        }
        assert(!Freight && !Averted && Sort>Hz && Steps>Hz*12);
        assert(At>0. && First>0. && At-First>=.34 && At-First<=.92);
        std::printf("%d Hz: looks ahead %.3f s; work continues during contact\n",Hz,At-First);
    }
#endif
}
