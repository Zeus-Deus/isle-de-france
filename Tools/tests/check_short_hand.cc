// The volunteer takes the last disc on a real rack, not a dialogue reward.
#include "FilterRun.h"
#include <cassert>
#include <cstdio>

int main()
{
#ifndef LEMURIA_SPARE_CRADLE
    assert(false && "nothing from the rinse can go by hand or be given back");
#else
    using namespace Lemuria;
    using F=FFilterRun;
    using G=EDryGardenState;
    const auto Balanced=[](const F& R)
    {
        assert(R.Load()>=0 && R.Load()<=2 && R.Stock()>=0 && R.Stock()+R.InHand()<=4);
        assert(R.Made()==R.Stock()+R.Load()+R.Sent()+R.InHand()+R.ByHand());
        assert(R.Brake.Received()+R.Brake.Cargo()==R.Sent());
        if(R.Work()==F::EWork::Bind)assert(R.Stock()>=R.Manifest() && R.Manifest()>0);
    };
    F Empty;
    Empty.Tick(600.,G::Closed,false);
    assert(!Empty.Offered() && !Empty.Borrow() && !Empty.GiveBack() && !Empty.Fit());
    for(int Rate:{15,30,60,120,165})
    {
        F Dry,Wet;
        assert(Wet.Ledger.Meter.Restore(7));
        Dry.Tick(33.,G::Closed,true);Wet.Tick(33.,G::Closed,true);
        assert(Dry.Made()==2 && Dry.Offered() && !Dry.InHand() && !Dry.Fitted());
        assert(!Wet.Offered() && !Wet.Borrow() && Wet.Stock()==2);
        auto AtPress=Dry;
        AtPress.Tick(3.5,G::Closed,true);
        assert(AtPress.Work()==F::EWork::Bind && AtPress.Manifest()==1 && AtPress.Stock()==2);
        assert(AtPress.Borrow() && AtPress.Stock()==1 && AtPress.Manifest()==1);
        AtPress.Tick(2.,G::Closed,true);
        assert(AtPress.Load()==1 && !AtPress.Stock() && AtPress.InHand());Balanced(AtPress);
        // Staying on a stair doesn't freeze the shift. A slot on the rack
        // must remain free for the same disc even after a very long absence.
        auto BySteps=AtPress;
        AtPress.Tick(457.,G::Closed,true);
        for(int I=0;I<Rate*457;++I)
        {
            BySteps.Tick(1./Rate,G::Closed,true);Balanced(BySteps);
            assert(!BySteps.Offered() && !BySteps.Borrow() && BySteps.InHand());
        }
        assert(AtPress.Stock()==3 && AtPress.Sent()>=9 && AtPress.Sent()==BySteps.Sent());
        assert(AtPress.Stock()==BySteps.Stock() && AtPress.Brake.Received()==BySteps.Brake.Received());
        const auto Total=AtPress.Made();
        assert(AtPress.GiveBack() && !AtPress.GiveBack() && !AtPress.Fit());
        assert(AtPress.Stock()==4 && AtPress.Made()==Total && !AtPress.InHand() && !AtPress.ByHand());
        assert(AtPress.Borrow() && AtPress.Fit() && !AtPress.InHand() && AtPress.Fitted());
        assert(!AtPress.GiveBack() && !AtPress.Borrow() && !AtPress.Fit() && AtPress.ByHand()==1);
        Balanced(AtPress);
        // With incoming water stopped, every other blank still reaches
        // the cabinet. No extra unit is added to the brake counter.
        AtPress.Tick(512.,G::Closed,false);Balanced(AtPress);
        assert(AtPress.Made()==Total && AtPress.Brake.Received()+1==Total);
        assert(BySteps.GiveBack());BySteps.Tick(512.,G::Closed,false);Balanced(BySteps);
        assert(!BySteps.Fitted() && BySteps.Brake.Received()==Total);
        // A subsequent wash doesn't revoke an already lifted spare, or
        // take a second blank from a pair being bound by the carrier.
        assert(Dry.Borrow());
        assert(Dry.Ledger.Meter.Restore(7));Dry.Tick(124.,G::Drained,true);
        assert(Dry.Washed() && Dry.InHand() && Dry.GiveBack());Balanced(Dry);
        assert(!Dry.Offered() && !Dry.Borrow());
        std::printf("%d Hz: %llu ceramics, one carried or all by brake; room to return\n",Rate,
            static_cast<unsigned long long>(Total));
    }
#endif
}
