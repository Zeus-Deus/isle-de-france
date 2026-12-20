#include "DryGarden.h"
#include "PullHand.h"
#include <cassert>
#include <cstring>
#include <limits>
#include <cstdio>

int main()
{
    using namespace Lemuria;
    using State=EDryGardenState;
    using Grip=EDryGardenHandle;
    FDryGarden G;
    assert(!G.Begin(Grip(255),.59,.98,true));
    assert(!G.Begin(Grip::Bypass,.59,.98,false));
    assert(G.Begin(Grip::Bypass,.59,.98,true));
    G.Tick(std::numeric_limits<float>::infinity(),true);
    assert(G.Busy() && G.Progress()==0.);
    G.Tick(1.11f,true);
    assert(G.Busy() && G.State()==State::Closed && "do not commit during finger release");
    G.Abort();
    assert(G.State()==State::Closed && G.Progress()==0.);
    for(int Rate:{15,24,30,40,60,90,120})
    {
        G.Restore(State::Closed);
        const double H=1./Rate;
        // The finger solver can be cancelled before the pose update: a
        // static component must not keep the previous tick's partial roll.
        assert(G.Begin(Grip::Bypass,.66,.9,true));
        G.Tick(.64,true);
        double Seen=G.Angle(Grip::Bypass);assert(Seen>6.);
        G.Abort();
        for(int I=0;I<Rate/2;++I)
        {
            const double New=G.Spindle(Grip::Bypass,Seen,H);
            assert(New<=Seen && Seen-New<=161.*H && New>=0.);
            Seen=New;
        }
        assert(Seen==0. && "unloaded handle still wound after cancellation");
        auto Turn=[&](Grip Id,State To,bool LosePad=false)
        {
            const auto Before=G.State();
            assert(G.Begin(Id,.68,.94,true));
            int Draws=0;
            for(int I=0;I<Rate*2 && G.Busy();++I)
            {
                const auto Old=G.Angle(Id);const double Age=G.Age();
                const auto Free=Id==Grip::Bypass?Grip::Sluice:Grip::Bypass;
                const auto Other=G.Angle(Free);
                assert(G.State()==Before);
                const bool Seated=FPullHand::Pose(Age).Skin==4;
                G.Tick(H,Seated && !(LosePad && Age>.57));
                assert(G.Angle(Free)==Other);
                if(G.Angle(Id)!=Old && !LosePad)
                {
                    assert(Seated && G.Busy() && FPullHand::Pose(G.Age()).Skin==4);
                    ++Draws;
                }
            }
            assert(!G.Busy() && G.State()==To);
            if(LosePad)assert(!std::strcmp(G.LastRefusal(),"lost_contact"));
            else assert(Draws>=Rate/3);
        };
        Turn(Grip::Bypass,State::Closed,true);assert(G.Angle(Grip::Bypass)==0.);
        Turn(Grip::Bypass,State::Trickle);assert(G.Angle(Grip::Bypass)==22.);
        assert(G.Begin(Grip::Bypass,.66,.9,true));
        G.Tick(.73,true);Seen=G.Angle(Grip::Bypass);G.Abort();
        assert(Seen<12. && G.Spindle(Grip::Bypass,Seen,0.)==22.);
        for(int I=0;I<Rate/2;++I)Seen=G.Spindle(Grip::Bypass,Seen,H);
        assert(Seen==22. && G.State()==State::Trickle);
        Turn(Grip::Bypass,State::Closed);assert(G.Angle(Grip::Bypass)==0.);
        Turn(Grip::Bypass,State::Trickle);
        Turn(Grip::Sluice,State::Drained);assert(G.Angle(Grip::Sluice)==22.);
        assert(!G.LowWater());
        double T=0.;
        while(!G.LowWater() && T<6.)
        {
            G.Tick(H,false);T+=H;
            if(G.Lift()<2.30)assert(!G.LowWater());
        }
        assert(T>1.8 && T<4.2 && G.Lift()+.21>2.44 && G.Drawdown()>.21);
        Turn(Grip::Sluice,State::Drained,true);
        Turn(Grip::Sluice,State::Salted);
        assert(G.Angle(Grip::Sluice)==44. && G.LowWater());
        assert(!G.Begin(Grip::Bypass,.5,.99,true));
        G.Restore(State::Drained);assert(G.LowWater() && G.Angle(Grip::Sluice)==22.);
        G.Restore(State::Trickle);assert(!G.LowWater() && G.Drawdown()==0. && G.Angle(Grip::Sluice)==0.);
        std::printf("%d Hz. No lost load or premature passage. Standing clearance at %.3f s.\n",Rate,T);
    }
}
