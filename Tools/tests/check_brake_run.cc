#include "FilterRun.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <limits>

// Neri's release is not a delivery to the people under the street. Follow
// each actual load through the brake, including when a long tick crosses it.
int main()
{
#ifndef LEMURIA_RETURNING_RINGS
    assert(false && "the sling vanishes inside the freight hood");
#else
    using namespace Lemuria;
    using G=EDryGardenState;
    using Phase=FBrakeRun::EBeat;
    const auto Near=[](double A,double B){return std::abs(A-B)<1.e-7;};
    FBrakeRun Idle;
    for(int I:{-1,0,3,200})assert(!Idle.Send(I));
    Idle.Tick(-.1);Idle.Tick(std::numeric_limits<double>::quiet_NaN());
    assert(!Idle.Cargo() && !Idle.Received() && Idle.Free());
    for(int Count:{1,2})
    {
        auto A=Idle;assert(A.Send(Count));
        A.Tick(.74);const auto Age=A.Age();
        assert(!A.Send(1) && A.Age()==Age && A.Cargo()==Count && A.Beat()==Phase::Check);
        assert(A.Shoe()==0. && A.Down()==0. && A.Transfer()==0. && !A.Free());
        A.Tick(35.);assert(A.Free() && A.Cargo()==0 && A.Received()==unsigned(Count));
        assert(A.Down()==0. && A.Transfer()==0. && A.Shoe()==0.);
        assert(A.Send(1));A.Tick(110.);assert(A.Free() && A.Received()==unsigned(Count+1));
    }
    for(int Rate:{15,24,30,40,60,90,120,165})for(bool Named:{false,true})
    {
        FFilterRun Run,Epoch;
        auto& Visit=Run.Ledger;Visit.Enter();
        auto Say=[&](FLedger::EPlate Plate){for(int I=0;I<Rate*2;++I)Visit.Attend(1./Rate,Plate,false,Run.Present());assert(Visit.Say(Plate));};
        Say(FLedger::EPlate::Gauge);
        const double H=1./Rate;
        int Loads=0,Landings=0,Double=0,Last=0;
        double Fast=0.,Counter=0.;bool Seen[7]={};
        for(int Pass=0;Pass<11;++Pass)
        {
            // Vary the clay preparation and remove the supply across several
            // shifts. Do not recover something that was already on the way.
            const auto State=Pass%3==0?G::Closed:Pass%3==1?G::Drained:G::Salted;
            const bool Fed=Pass!=4 && Pass!=5 && Pass!=9;
            if(Pass==1)
            {
                assert(Visit.Meter.Seen());Say(FLedger::EPlate::Gauge);
                Say(Named?FLedger::EPlate::Public:FLedger::EPlate::Seal);
            }
            Epoch=Run;Epoch.Tick(52.,State,Fed);
            for(int I=0;I<52*Rate;++I)
            {
                const auto Old=Run.Brake;const auto Sent=Run.Sent();const int Held=Run.Load();
                Run.Tick(H,State,Fed);Visit.Meter.Watch(H,true,true);
                const auto& A=Run.Brake;
                Seen[int(A.Beat())]=true;
                assert(A.Received()+A.Cargo()==Run.Sent());
                assert(A.Received()+A.Cargo()+Run.Load()+Run.Stock()==Run.Made());
                assert(A.Down()>=0. && A.Down()<=1. && A.Shoe()>=0. && A.Shoe()<=1.);
                assert(A.Transfer()>=0. && A.Transfer()<=1.);
                assert(Near(A.Deck()+A.Counter(),1.326-2.514));
                Fast=std::max(Fast,std::abs(A.Deck()-Old.Deck())*Rate);
                Counter=std::max(Counter,std::abs(A.Counter()-Old.Counter())*Rate);
                assert(Fast<1.04 && Counter<1.04 && std::abs(A.Shoe()-Old.Shoe())<3.6*H);
                if(A.Beat()==Phase::Lower || A.Beat()==Phase::Return)
                {
                    if(A.Down()>.025 && A.Down()<.975)assert(A.Shoe()>.94);
                    if(A.Beat()==Phase::Lower)assert(A.Cargo()==Last && A.Down()>=Old.Down());
                    if(A.Beat()==Phase::Return)assert(!A.Cargo() && A.Down()<=Old.Down());
                }
                if(A.Cargo() && A.Transfer()>0.)assert(Near(A.Deck(),-2.514));
                if(Sent!=Run.Sent())
                {
                    assert(Old.Free() && Held>0 && Held==A.Cargo() && !Run.Load() && A.Beat()==Phase::Check);
                    Last=Held;++Loads;Double+=Held==2;
                    assert(A.Deck()==1.326 && !A.Down());
                }
                if(A.Received()!=Old.Received())
                {
                    assert(Old.Beat()==Phase::Pass && Old.Transfer()>.99 && Near(Old.Deck(),-2.514));
                    assert(Last && Old.Cargo()==Last && !A.Cargo() && A.Received()==Old.Received()+Last);
                    ++Landings;Last=0;
                }
            }
            auto& Slow=Epoch.Brake;auto& Now=Run.Brake;
            assert(Now.Beat()==Slow.Beat() && Now.Cargo()==Slow.Cargo() && Now.Received()==Slow.Received());
            assert(Near(Now.Age(),Slow.Age()) && Near(Now.Down(),Slow.Down()) && Near(Now.Transfer(),Slow.Transfer()));
        }
        assert(Loads>=8 && Landings>=Loads-1 && bool(Double)==Named);
        for(bool Ph:Seen)assert(Ph);
        std::printf("%d Hz %s: %d loads, %d pairs, %d landings, max %.4f m/s\n",Rate,Named?"wash":"dry",Loads,Double,Landings,Fast);
    }
#endif
}
