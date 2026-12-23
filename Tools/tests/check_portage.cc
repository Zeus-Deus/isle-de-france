// An accepted gesture isn't a transfer. Test the previous installed pads,
// the weight on the slides, and the two independent owners of the stock.
#include "ExpeditionState.h"
#if __has_include("Portage.h")
#include "Portage.h"
#endif
#include <cassert>
#include <cstdio>
#include <cmath>
using namespace Lemuria;

int main()
{
#ifndef LEMURIA_PORTAGE
    assert(false && "the spare is counted but neither hand can take it");
#else
    using P=FPortage;
    using A=P::EAct;
    for(int Rate:{15,30,37,60,120,165})
    {
        double Dt=1./Rate;
        FExpeditionState Story;Story.Observe(0);Story.Observe(1);Story.ReachTideCourt();
        auto& R=Story.Shift;R.Ledger.Enter();
        P Gear;
        P::FView Top{105.155,.12,1.94,0.,.997,true,true,true,true};
        P::FView Low{105.475,-8.86,-1.90,0.,.997,true,true,true,true};
        P::FFit Fit{.34,.34,.002};
        const auto Sheet=Story.CityBits();
        auto Balanced=[&]()
        {
            assert(R.Made()==R.Stock()+R.Load()+R.Sent()+R.InHand()+R.ByHand());
            assert(R.Brake.Received()+R.Brake.Cargo()==R.Sent());
            assert(Gear.Full()==R.InHand());
            assert(!(R.InHand() && R.Fitted()));
        };
        auto Step=[&](P::FView V,P::FFit Contact)
        {
            const auto Old=R.InHand();const auto Was=R.Fitted();
            const auto Pose=Gear.Pose();
            R.Tick(Dt,EDryGardenState::Closed,true);
            auto E=Gear.Tick(R,Dt,V,Contact);
            assert(E.Fitted==(!Was && R.Fitted()));
            assert(E.Transferred==(Old!=R.InHand()));
            if(E.Transferred)
            {
                assert(Pose.Lift==0. && Pose.Travel==0. && Pose.Reach==1.);
                assert(Pose.Hand[0].Shape==4 && Pose.Hand[1].Shape==4);
                assert(Contact.Left>=0. && Contact.Right>=0. && Contact.Seat>=0.);
            }
            const auto Q=Gear.Pose();
            if(Q.Lift>0. || Q.Travel>0.)assert(Gear.Full() && Q.Hand[0].Shape==4 && Q.Hand[1].Shape==4);
            if(Q.Travel>0.)assert(Q.Lift==1.);
            assert(Q.Reach>=0. && Q.Reach<=1. && Q.Hand[0].Shape<=Q.Hand[1].Shape);
            Balanced();return E;
        };
        auto Finish=[&](P::FView V,P::FFit Contact)
        {
            int Changes=0;
            for(int I=0;I<Rate*4 && Gear.Busy();++I)Changes+=Step(V,Contact).Transferred;
            assert(!Gear.Busy());return Changes;
        };
        assert(!Gear.Begin(R,Top) && !Gear.Begin(R,Low));
        R.Tick(33.,EDryGardenState::Closed,true);
        assert(R.Offered() && Gear.Offer(R,Top)==A::Take && Gear.Offer(R,Low)==A::None);
        for(int I=0;I<9;++I)
        {
            auto Bad=Top;
            if(I==0)Bad.Dry=false;
            if(I==1)Bad.Still=false;
            if(I==2)Bad.Clear=false;
            if(I==3)Bad.Free=false;
            if(I==4)Bad.Dot=.56;
            if(I==5)Bad.X-=.33;
            if(I==6)Bad.Y+=.21;
            if(I==7)Bad.Z=Low.Z;
            if(I==8)Bad.Yaw=89.;
            assert(!Gear.Begin(R,Bad));
        }
        assert(Gear.Begin(R,Top) && Gear.Busy() && !R.InHand());
        for(int I=0;I<Rate/2;++I)Step(Top,Fit);
        assert(Gear.Pose().Reach>.95 && !Gear.Begin(R,Top));
        Gear.Cancel();Gear.Cancel();assert(!Finish(Top,Fit) && !R.InHand());
        // A new rinse may change the offered count while we are reaching.
        for(auto Gap:{P::FFit{.25,-1.,.0},P::FFit{3.,.21,.0},P::FFit{.2,.3,.81}})
        {
            for(int I=0;I<Rate*65 && !R.Offered();++I)Step(Top,Fit);
            assert(Gear.Begin(R,Top) && !Finish(Top,Gap) && !R.InHand());
        }
        for(int I=0;I<Rate*65 && !R.Offered();++I)Step(Top,Fit);
        assert(Gear.Begin(R,Top));
        for(int I=0;I<3*Rate && !R.InHand();++I)Step(Top,Fit);
        assert(R.InHand() && Gear.Busy());Gear.Cancel();assert(!Finish(Top,Fit));
        assert(R.InHand() && !R.Fitted() && Gear.Pose().Travel==1.);
        for(int I=0;I<Rate*122;++I)Step(Low,Fit);
        assert(Story.CityBits()==(Sheet|1u) && Gear.Offer(R,Top)==A::Return && Gear.Offer(R,Low)==A::Fit);
        assert(Gear.Begin(R,Low));
        for(int I=0;I<Rate/3;++I)Step(Low,Fit);
        auto Away=Low;Away.Clear=false;
        assert(!Finish(Away,Fit) && Gear.Full() && Gear.Pose().Travel==1.);
        assert(Gear.Begin(R,Low) && !Finish(Low,{.2,.2,-1.}) && Gear.Full());
        assert(Gear.Begin(R,Top) && Finish(Top,Fit)==1);
        assert(!R.InHand() && !R.Fitted() && !R.ByHand() && R.Offered());
        assert(Gear.Begin(R,Top) && Finish(Top,Fit)==1 && R.InHand());
        assert(Gear.Begin(R,Low));
        while(Gear.Busy() && R.InHand())Step(Low,Fit);
        assert(R.Fitted() && R.ByHand()==1 && Gear.Busy());
        Gear.Cancel();assert(!Finish(Away,Fit) && !Gear.Full() && R.Fitted());
        assert(!Gear.Begin(R,Low) && !Gear.Begin(R,Top));
        assert(Story.CityBits()==(Sheet|1u|FExpeditionState::InService));
        assert(!Story.WardBits() && !Story.Reportable());
        std::printf("%d Hz: rejected half-grips, lifted, waited, reversed, returned, installed once.\n",Rate);
    }
#endif
}
