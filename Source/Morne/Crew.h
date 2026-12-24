#pragma once
#include "Boarding.h"
#include "Fetch.h"
#include "Passage.h"
#include "Outfit.h"
#include "Channel.h"

namespace Lemuria
{
// Only the driver's seat can transmit thrust. A deck route supplies the same
// local walking vector as the sticks; it cannot move the boat or open the case.
struct FCrew
{
    enum class EState { Strand,Ladder,Deck,Start,Helm,Stop };
    enum class EStop { None,Case,Wheel,Rail,Bottle };
    EState State=EState::Strand;
    EStop Destination=EStop::None;
    EStop After=EStop::None; // where to go once the case is shut
    FLaunchHull Hull;
    FPassage Pass;
    FOutfit Kit;
    double X=-52.,Y=-169.,Z=0.,Sand=-77.,Tread=0.,Age=0.,Walk=0.,Path=0.,Fold=0.;
    double FromX=0.,FromY=0.,Stall=0.;
    double Latches=0.,Lid=0.,Draw=0.,CaseTime=0.,CaseTarget=0.;
    bool Up=true,Bearing=false,HasPair=false,OpenWater=false;
    bool Fresh=false; // the kit has just gone on, and nobody has left the rack
    int Touch=0,Landings=0;
    bool On() const {return State!=EState::Strand;}
    bool Running() const {return State==EState::Helm;}
    bool Walking() const {return Destination!=EStop::None;}
    bool Reading() const {return CaseTime!=0. || CaseTarget!=0.;}
    double Catch(int Side) const
    {
        const double Begin=.61+.21*Side;
        return FBoarding::Ease(Begin,Begin+.31,CaseTime);
    }
    bool Operating() const {return State==EState::Start || State==EState::Helm || State==EState::Stop;}
    double Range(double A,double B) const {return std::hypot(X-A,Y-B);}
    void Cancel(){Destination=After=EStop::None;Pass.Cancel();Stall=0.;}
    void Suspend()
    {
        Cancel();Hull.Throttle=Hull.Wheel=0.;
        if(Running()){Hull.Surge=Hull.Sway=Hull.YawRate=0.;Hull.Revs=780.;}
    }
    bool Board(double LocalX,double LocalY,double Bottom)
    {
        if(On() || Fold!=0. || std::abs(LocalX+52.)>50. || LocalY> -140. || LocalY< -246. || Bottom< -91. || Bottom> -48.)return false;
        State=EState::Ladder;Age=0.;Tread=0.;Up=true;OpenWater=false;Sand=Bottom;Z=Bottom;
        X=FromX=LocalX;Y=FromY=LocalY;Cancel();return true;
    }
    double PortDepth(const FPilotChart& Chart) const
    {
        const double C=std::cos(Hull.Yaw),S=std::sin(Hull.Yaw);
        return Chart.Depth(Hull.X-.52*C+1.69*S,Hull.Y-.52*S-1.69*C);
    }
    bool Ashore(const FPilotChart& Chart)
    {
        if(State!=EState::Deck || Reading() || !Kit.Stowed() || Range(-52.,-30.)>38. || Fold>0.)return false;
        const double Depth=PortDepth(Chart);
        if(Depth<.48 || Depth>.91)return false;
        Age=0.;Tread=FBoarding::Steps;Sand=-100.*Depth;Up=false;OpenWater=false;FromX=X;FromY=Y;
        State=EState::Ladder;Cancel();return true;
    }
    bool ClearRail(const FPilotChart& Chart) const
    {
        if(Fold!=0. || Hull.Revs>0. || std::hypot(Hull.Surge,Hull.Sway)>.085 || PortDepth(Chart)<1.72)return false;
        const double C=std::cos(Hull.Yaw),S=std::sin(Hull.Yaw);
        for(double Across:{-1.6,-2.01,-2.43})
            for(double Along:{-.78,-.52,-.26})
                if(Chart.RadiusDepth(Hull.X+C*Along-S*Across,Hull.Y+S*Along+C*Across)<1.72)return false;
        return true;
    }
    bool Leave(const FPilotChart& Chart)
    {
        if(State!=EState::Deck || Reading() || Kit.Busy() || Range(-52.,-30.)>38. || !ClearRail(Chart))return false;
        Age=0.;Tread=FBoarding::Steps;Up=false;OpenWater=true;FromX=X;FromY=Y;
        State=EState::Ladder;Cancel();return true;
    }
    bool ComeAboard(const FPilotChart& Chart,double LocalX,double LocalY,double Eye)
    {
        if(On() || std::abs(LocalX+52.)>50. || LocalY> -145. || LocalY< -246. || Eye< -17. || Eye>56. || !ClearRail(Chart))return false;
        State=EState::Ladder;Age=0.;Tread=0.;Up=true;OpenWater=true;
        X=FromX=LocalX;Y=FromY=LocalY;Z=FChannel::Seat(0.).Z;Cancel();return true;
    }
    bool Start()
    {
        if(State!=EState::Deck || Reading() || !Kit.Stowed() || Range(-8.5,29.2)>36.)return false;
        FromX=X;FromY=Y;Age=0.;State=EState::Start;Cancel();return true;
    }
    bool Stop()
    {
        if(!Running())return false;
        Age=0.;State=EState::Stop;Hull.Throttle=0.;Cancel();return true;
    }
    // It fills the view from well back along the gangway, and Inspect takes
    // the remaining steps. Only from behind it: that floor is clear all the way.
    bool AtCase() const
    {
        const double Gap=Range(116.,-39.);
        return Gap<=35. || (X>13. && X<116. && Gap<=78.);
    }
    bool ReadCase(int Plates)
    {
        if(State!=EState::Deck || CaseTime!=CaseTarget || !Kit.Stowed() || !AtCase())return false;
        Cancel();FromX=X;FromY=Y;HasPair=Plates==2;
        CaseTarget=CaseTarget==0.?1.78:CaseTarget<2.?2.96:0.;return true;
    }
    // Called away from the open case: shut it, then go. Asked on to the case
    // itself, open it the rest of the way. A moving lid is let finish opening.
    bool Shut(EStop Next)
    {
        if(State!=EState::Deck || !Reading())return false;
        if(Next==EStop::Case){CaseTarget=CaseTarget>0.?2.96:0.;return true;}
        if(CaseTime<CaseTarget)return true;
        Cancel();CaseTarget=0.;After=Next;return true;
    }
    bool Guide(bool Out)
    {
        if(!Running())return false;
        Pass.Follow(Hull,Out);return true;
    }
    bool Seek(EStop Stop)
    {
        if(State!=EState::Deck || Reading() || Kit.Busy())return false;
        if(Kit.Worn() && Stop!=EStop::Bottle && Stop!=EStop::Rail)return false;
        if(Stop==EStop::Bottle)Fresh=false;
        Destination=Stop;Stall=0.;return true;
    }
    // Dressing ends facing the rack, where the same key would undo it all. It
    // comes off for somebody who asks for the rack, or leaves and comes back.
    bool Dressed() const {return State==EState::Deck && Fresh && Kit.Worn();}
    bool Dress()
    {
        if(State!=EState::Deck || Reading() || Kit.Busy() || Fold>0.)return false;
        const auto Stand=Kit.Action().Waist;
        if(Range(Stand.X,Stand.Y)>24.)return false;
        Cancel();Kit.Change();return true;
    }
    void Stroll(double Dt,double Forward,double Right)
    {
        if(std::hypot(Forward,Right)>.1)Cancel();
        double ToX=0.,ToY=0.;
        if(Walking())
        {
            // Straight only along the port gangway. Cross behind the helm
            // or the bottle rack, not through the instrument console.
            switch(Destination)
            {
                case EStop::Case:ToX=116.;ToY=-39.;break;
                case EStop::Wheel:ToX=-8.5;ToY=29.2;break;
                case EStop::Rail:ToX=-52.;ToY=-30.;break;
                default:ToX=Kit.Action().Waist.X;ToY=Kit.Action().Waist.Y;break;
            }
            const bool Along=ToX>12. || X>12.;
            if(Along && X>12. && ToX<12.){ToX=-8.5;ToY=-33.;}
            if(Along && X<=12. && Y> -27.){ToX=-8.5;ToY=-33.;}
            if(ToX< -36. && Y>9.){ToX=-21.;ToY=-12.;}
            if(X< -40. && ToY>11.){ToX=-19.;ToY=-13.;}
            const double Gap=Range(ToX,ToY);
            if(Gap<.012){Destination=EStop::None;return;}
            const double Rate=std::min(1./Gap,1./(Dt*84.));
            Forward=(ToX-X)*Rate;Right=(ToY-Y)*Rate;
        }
        const double V=84.*Dt/std::max(1.,std::hypot(Forward,Right));
        if(FBoarding::Inside(X+Forward*V,Y))X+=Forward*V;
        if(FBoarding::Inside(X,Y+Right*V))Y+=Right*V;
    }
    void Inspect(double Dt)
    {
        using B=FBoarding;
        // A manual approach can end a pace short of the latches. Take the
        // last step on the clear side of the console before leaning down.
        const double Gap=Range(116.,-39.);
        if(Gap>.001)
        {
            const double U=std::min(1.,84.*Dt/Gap);
            X+=(116.-X)*U;Y+=(-39.-Y)*U;
            if(U<1.)return;
        }
        CaseTime+=std::clamp(CaseTarget-CaseTime,-Dt*1.38,Dt);
        if(std::abs(CaseTime-CaseTarget)<1.e-7)CaseTime=CaseTarget;
        Latches=.5*(Catch(0)+Catch(1));
        Lid=B::Ease(1.16,1.78,CaseTime);Draw=B::Ease(1.86,2.38,CaseTime);
        if(Draw==1. && HasPair)Bearing=true;
    }
    void Climb()
    {
        using B=FBoarding;
        const double Face=B::Ease(0.,.74,Age);
        Tread=std::clamp((Age-.74)/B::Period,0.,double(B::Steps));
        if(!Up)Tread=B::Steps-Tread;
        // Take time to find flotation. Keep hand contact, foot landings,
        // load and the eye on one reversible clock, with no delay on deck.
        if(OpenWater)Tread-=.39*(B::Ease(0.,2.35,Tread)-B::Ease(2.35,5.75,Tread));
        const auto P=OpenWater?FChannel::Seat(Tread):B::At(Tread,Sand);
        X=B::Mix(FromX,-52.,Face);Y=B::Mix(FromY,P.Y,Face);Z=P.Z;
        Hull.Rider=P.Load;
        const int Contact=int(std::floor((Up?Tread:B::Steps-Tread)+.071));
        if(Contact!=Touch){Touch=Contact;if(Contact>0)++Landings;}
        if(Up?Tread>=B::Steps:Tread<=0.)
        {
            Touch=0;State=Up?EState::Deck:EState::Strand;Hull.Rider=Up?1.:0.;Age=0.;
        }
    }
    void Power(const FPilotChart& Chart,double Dt,double Time,double Gas,double Rudder)
    {
        if(Running())
        {
            if(std::hypot(Gas,Rudder)>.10)Pass.Cancel();
            Pass.Step(Hull,Chart,Dt,Time,Gas,Rudder);
            return;
        }
        if(State==EState::Start)
        {
            const double Arm=FBoarding::Ease(0.,.64,Age);
            X=FBoarding::Mix(FromX,-8.5,Arm);Y=FBoarding::Mix(FromY,29.2,Arm);
            Fold=FBoarding::Ease(.28,1.67,Age);
            Hull.Revs=780.*FBoarding::Ease(1.78,2.14,Age);
            if(Age>=2.16){State=EState::Helm;Age=0.;}
            return;
        }
        // Throttle is cut before friction braking. Do not recover the
        // ladder while there is still propeller motion or appreciable way.
        if(std::hypot(Hull.Surge,Hull.Sway)>.085)
        {
            const double Loss=std::exp(-Dt*1.37);
            Hull.Surge*=Loss;Hull.Sway*=Loss;Hull.YawRate*=Loss;
            auto Trial=Hull;Trial.Drive(Dt,0.,0.,0.,0.);
            if(Pass.Clearance(Trial,Chart)>.048)Hull=Trial;
            else Hull.Surge=Hull.Sway=Hull.YawRate=0.;
            Age=0.;
        }
        else
        {
            Hull.Throttle=Hull.Surge=Hull.Sway=Hull.YawRate=0.;
            Hull.Revs=780.*(1.-FBoarding::Ease(0.,.38,Age));
            Fold=1.-FBoarding::Ease(.48,1.76,Age);
            if(Age>=1.82){State=EState::Deck;Age=0.;}
        }
    }
    void Tick(const FPilotChart& Chart,const FFetch& Wave,double Time,double Dt,double Forward,double Right,bool Here)
    {
        if(Dt<=0.)return;
        if(!Here && On()){Suspend();return;}
        const double OldX=X,OldY=Y;
        Age+=Dt;
        if(State==EState::Ladder)Climb();
        else if(State==EState::Deck)
        {
            if(Kit.Busy()){Kit.Advance(X,Y,Dt);Fresh=Kit.Worn();}
            else if(Reading())
            {
                Inspect(Dt);
                if(std::hypot(Forward,Right)>.1)After=EStop::None;
                if(!Reading()){Destination=After;After=EStop::None;Stall=0.;}
            }
            else Stroll(Dt,Forward,Right);
        }
        else if(Operating())Power(Chart,Dt,Time,Forward,Right);
        const auto Rack=Kit.Action().Waist;
        if(State!=EState::Deck || Range(Rack.X,Rack.Y)>24.)Fresh=false;
        const double Travel=std::hypot(X-OldX,Y-OldY);
        Walk=Travel/Dt;Path+=Travel;
        if(Walking())
        {
            Stall=Walk<.7?Stall+Dt:0.;
            if(Stall>.44)Cancel();
        }
        Hull.AtX=X*.01;Hull.AtY=Y*.01;
        Hull.Float(Wave,Time,Dt);
    }
};
}
