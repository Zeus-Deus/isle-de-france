#pragma once
#include "ExpeditionState.h"
#include "Knock.h"
#define LEMURIA_WARD_DESK 1

namespace Lemuria
{
// Only look at the thread when the horse has slid clear of the screen.
// This is an observation, not an item: no need to have met its maker.
class FWardDesk
{
public:
    using FPoint=FRunSight::FPoint;
    static constexpr double X=106.105,Y=1.38,Z=-2.355,Travel=.76;
    static constexpr double FootWidth=.76;
    struct FView
    {
        FPoint Eye{},Aim{};
        bool Standing=false,Still=false,Clear=false;
    };
    struct FEvent {bool Hit=false,Saw=false,Changed=false,Print=false;};
    FPressRoll Paper;
    static FPoint Knot(double Open){return {106.90656026-Travel*Open,-5.44465081,-2.31046565};}
    static bool Face(const FView& V)
    {
        const auto& P=V.Eye;const auto& D=V.Aim;
        if(!V.Standing || !V.Clear || !(P.X>=104.58 && P.X<=105.86 && std::abs(P.Y-Y)<.51 &&
           P.Z>=-2.03 && P.Z<=-1.78 && D.X>0.))return false;
        // Same pin and paper pitch as the two presses upstairs.
        const FPoint Local{P.X-X+FRunSight::X,P.Y-Y+FRunSight::Y(0),P.Z-Z+FRunSight::Z};
        return FRunSight::Read(Local,D,false)==FLedger::EPlate::Gauge;
    }
    static bool Darn(const FView& V,double Open)
    {
        const auto& P=V.Eye;const auto& D=V.Aim;
        if(!V.Standing || !V.Clear || !(Open>=.998 && Open<=1. && P.X>=105.12 && P.X<=105.64 &&
           P.Y>=-5.02 && P.Y<=-4.75 && P.Z>=-1.98 && P.Z<=-1.82))return false;
        const auto K=Knot(Open);
        const double A=K.X-P.X,B=K.Y-P.Y,C=K.Z-P.Z;
        const double Dot=D.X*A+D.Y*B+D.Z*C;
        return Dot>.996*std::hypot(A,B,C)*std::hypot(D.X,D.Y,D.Z);
    }
    bool Reading() const {return Looking;}
    bool Busy() const {return Active;}
    double Reach() const
    {
        if(!Active)return 0.;
        const double T=std::min({1.,Age/FKnock::Seat,(FKnock::End-Age)/(FKnock::End-FKnock::Withdraw)});
        return T*T*(3.-2.*T);
    }
    void Cancel()
    {
        Looking=false;Wait=Study=0.;
        if(Active && !Returning && !Struck && Age<=FKnock::Withdraw)
        {
            Returning=true;Age=std::min(Age,FKnock::Seat);
        }
    }
    bool Ready(const FWardVisit& Ward) const
    {
        return Looking && !Active && Wait>=.36 && Ward.CanAsk() && Paper.Held(Ward.Card());
    }
    bool Begin(const FWardVisit& Ward,bool WithinReach)
    {
        if(!WithinReach || !Ready(Ward))return false;
        Active=true;Struck=Returning=false;Age=0.;return true;
    }
    FEvent Tick(FWardVisit& Ward,double Dt,const FView& View,double Open,bool Working,double GapMm)
    {
        FEvent E;
        if(!std::isfinite(Dt) || !(Dt>0.))return E;
        if(!Set){Paper.Set(Ward.Card());Set=true;}
        const bool Quiet=View.Still && Dt<=.10;
        Looking=Face(View);
        const bool Attend=Looking && Quiet && !Working && Paper.Held(Ward.Card());
        Wait=Attend?std::min(1.,Wait+Dt):0.;
        Study=Quiet && !Active && Darn(View,Open)?std::min(1.,Study+Dt):0.;
        if(Study>=.78 && !Ward.Seen())E.Saw=Ward.Mend();
        if(Active)
        {
            if(!Struck && !Returning && !Attend)Cancel();
            // Measure the installed pad after reaching full extension. A tap
            // on a blank or a vanished target is only an unfinished gesture.
            if(!Struck && !Returning && Age>=FKnock::Seat)
            {
                if(GapMm>=0. && GapMm<=.25 && Ward.Ask())Struck=E.Hit=true;
                else Cancel();
            }
            Age+=Returning?-Dt:Dt;
            if(Age<=0. || Age>=FKnock::End)Active=false;
        }
        E.Print=Paper.Tick(Dt,Ward.Card(),FLedger::EPlate::None);
        E.Changed=E.Hit || E.Saw;return E;
    }
private:
    double Age=0.,Wait=0.,Study=0.;
    bool Looking=false,Active=false,Struck=false,Returning=false,Set=false;
};
}
