#include "Knock.h"
#include "Glance.h"
#include <cassert>
#include <cstdio>

// A printer going round on its own isn't a visitor knocking on someone's
// register. Don't make both workers acknowledge every bit of passing paper.
int main()
{
#ifndef LEMURIA_KNOCK_SIDE
    assert(false && "nobody can tell which bell was rung");
#else
    using namespace Lemuria;
    using Face=FLedger::EPlate;
    for(int Rate:{15,30,60,165})for(bool First:{false,true})
    {
        FFilterRun Run;FKnock Hand;FGlance People[2]={FGlance(),FGlance(true)};
        FKnock::FView V;V.Visit=V.Still=V.See=true;
        const double Dt=1./Rate;
        auto Frame=[&](double Gap=0.){
            auto E=Hand.Tick(Run,EDryGardenState::Closed,Dt,V,Gap);
            for(int I=0;I<2;++I)
            {
                FGlance::FCues C;C.Near=true;C.Guest={2.,-.3,0.};
                C.Tap=E.Bell==I;People[I].Tick(Dt,C);
            }
            assert((E.Bell>=0)==E.Hit && E.Bell<2);return E;
        };
        for(int I=0;I<4*Rate;++I)assert(Frame().Bell<0);
        assert(!People[0].Attending() && !People[1].Attending());
        for(int Side:{int(First),int(!First)})
        {
            V.Face=Side?Face::Filter:Face::Gauge;
            for(int I=0;I<Rate;++I)assert(Frame().Bell<0);
            assert(Hand.Begin(Run.Ledger,true));
            int Hits=0;bool Turned=false;
            for(int I=0;I<3*Rate;++I)
            {
                auto E=Frame(.013);if(E.Hit){++Hits;assert(E.Bell==Side);}
                assert(!People[1-Side].Attending());
                Turned|=People[Side].Attending();
            }
            assert(Turned && Hits==1 && !People[Side].Attending());
        }
        V.Face=Face::None;
        for(int I=0;I<54*Rate;++I)assert(Frame().Bell<0);
        assert(Hand.Hits()==2 && Run.Sent());
    }
    std::puts("Only the right desk answers, not the next desk or a moving roll.");
#endif
}
