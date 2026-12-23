// An empty cradle cannot report the ceramic resting one floor below it.
#include "Portage.h"
#include <cassert>
#include <cstdio>
using namespace Lemuria;

// The first implementation measured a shared tray wherever it was placed.
// This also exercises the opposite direction and a return in a fresh shift.
template<class T>
bool Local(const T& Gear,const FFilterRun& Run,const FPortage::FView& V)
{
#ifdef LEMURIA_PORTAGE_SEAT
    return Gear.Local(Run,V);
#else
    return Gear.Occupied() || (V.Clear && (Run.Fitted() || Run.Offered()));
#endif
}

int main()
{
    using P=FPortage;
    P::FView Upper{105.139,.12,1.94,0.,.997,true,true,true,true};
    P::FView Lower{105.475,-8.86,-1.90,0.,.997,true,true,true,true};
    P Gear;FFilterRun Run;FLedger Entry;Entry.Enter();
    Run.StartShift(Entry,true);
    assert(Run.Fitted() && !Run.Offered() && !Run.InHand());
    assert(!Local(Gear,Run,Upper) && "installed ceramic reported upstairs");
    assert(Local(Gear,Run,Lower));
    for(int I=0;I<5;++I)
    {
        auto Wrong=Lower;
        if(I==0)Wrong.Clear=false;
        if(I==1)Wrong.Dry=false;
        if(I==2)Wrong.Z=Upper.Z;
        if(I==3)Wrong.Y=Upper.Y;
        if(I==4)Wrong.X=NAN;
        assert(!Local(Gear,Run,Wrong));
    }
    auto Lit=Lower;Lit.Free=false;Lit.Still=false;
    assert(Local(Gear,Run,Lit) && !Gear.Begin(Run,Lit));
    Run.StartShift(Entry,false);
    assert(!Local(Gear,Run,Upper) && !Local(Gear,Run,Lower));
    Run.Tick(33.,EDryGardenState::Closed,true);
    assert(Run.Offered() && Local(Gear,Run,Upper) && !Local(Gear,Run,Lower));
    assert(Gear.Begin(Run,Upper));
    auto Finish=[&](P::FView Where)
    {
        int Changes=0;
        for(int I=0;Gear.Busy() && I<300;++I)
        {
            assert(Local(Gear,Run,Where));
            Changes+=Gear.Tick(Run,1./60.,Where,{.33,.33,.001}).Transferred;
        }
        assert(!Gear.Busy() && Changes==1);
    };
    Finish(Upper);
    assert(Gear.Full() && Local(Gear,Run,{}) && Gear.Begin(Run,Upper));
    Finish(Upper);
    assert(!Gear.Full() && Local(Gear,Run,Upper) && !Local(Gear,Run,Lower));
    assert(Gear.Begin(Run,Upper));Finish(Upper);
    assert(Gear.Begin(Run,Lower));Finish(Lower);
    assert(!Gear.Full() && Run.Fitted() && !Local(Gear,Run,Upper) && Local(Gear,Run,Lower));
    std::puts("Upper and lower seats are separate, including return, fit and restart.");
}
