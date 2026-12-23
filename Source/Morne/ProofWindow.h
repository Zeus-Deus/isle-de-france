#pragma once
#include "ProofBench.h"
#define LEMURIA_PROOF_WINDOW 1

namespace Lemuria
{
// Only the visitor's side of the window. The bakery keeps its own clock.
// A look at a working baker can reveal the mark, but never asks a question.
class FProofWindow
{
public:
    using FPoint=FRunSight::FPoint;
    struct FView
    {
        FPoint Eye{},Aim{};
        bool Still=false,Face=false,Mark=false,Greeting=false,Listening=false,Paper=false;
    };
    struct FEvent {bool Hit=false,Changed=false,Printed=false;};
    static constexpr double X=98.4,Y=-14.92,Z=1.485;
    FPressRoll Roll;
    bool Busy() const {return Press!=0;}
    int Selected() const {return Focus;}
    double Reach() const
    {
        if(!Busy())return 0.;
        const double T=std::clamp(std::min(Age/FKnock::Seat,(FKnock::End-Age)/(FKnock::End-FKnock::Withdraw)),0.,1.);
        return T*T*(3.-2.*T);
    }
    void Cancel()
    {
        Focus=0;Roll.Mark=Study=Wait=Listen=0.;Waiting=false;
        if(Busy() && !Returning && !Struck){Returning=true;Age=std::min(Age,FKnock::Seat);}
    }
    void Ask(const FProofVisit& V)
    {
        // Never ask about a detail that will only become visible later in
        // this turn. Carry one question at most into the greeting.
        Waiting=!Busy() && V.Seen() && V.Compared() && !V.Confided();Listen=0.;
    }
    bool Ready(const FProofVisit& V) const
    {
        return !Busy() && Focus && Wait>=.36 && V.Confided() && !V.Sent() && Roll.Held(int(FProofVisit::ECard::Bed));
    }
    bool Begin(const FProofVisit& V,bool WithinReach)
    {
        if(!WithinReach || !Ready(V))return false;
        Press=Focus;Age=0.;Returning=Struck=false;return true;
    }
    static FRunSight::EPlate Inspect(const FView& View,bool Choosing)
    {
        if(!View.Paper)return FRunSight::EPlate::None;
        const FPoint Local{View.Eye.X-X+FRunSight::X,View.Eye.Y-Y+FRunSight::Y(0),View.Eye.Z-Z+FRunSight::Z};
        if(std::abs(View.Eye.Y-Y)>.46)return FRunSight::EPlate::None;
        return FRunSight::Read(Local,View.Aim,Choosing);
    }
    FEvent Tick(FProofVisit& V,double Dt,const FView& View,bool Attended,bool MetOren,double GapMm)
    {
        FEvent E;
        if(!std::isfinite(Dt) || !(Dt>0.))return E;
        const auto Before=V.Bits();
        if(!Set){Roll.Set(int(V.Card(MetOren)));Set=true;}
        const bool Quiet=Attended && Dt<=.10 && View.Still;
        Study=Quiet && !Busy() && View.Mark?std::min(1.,Study+Dt):0.;
        if(Study>=.37)V.Loaf();
        if(!Quiet || !View.Greeting || !View.Face)Waiting=false;
        Listen=Waiting && View.Listening?Listen+Dt:0.;
        if(Listen>=.18){V.Ask();Waiting=false;Listen=0.;}
        const bool Choice=Quiet && V.Confided() && !V.Sent() && Roll.Held(int(FProofVisit::ECard::Bed));
        const auto Patch=Choice?Inspect(View,true):FRunSight::EPlate::None;
        const int Next=Patch==FRunSight::EPlate::Public?1:Patch==FRunSight::EPlate::Seal?2:0;
        Wait=Next && Focus==Next?std::min(1.,Wait+Dt):0.;Focus=Next;
        if(Busy())
        {
            if(!Struck && !Returning && Focus!=Press)Cancel();
            if(!Struck && !Returning && Age>=FKnock::Seat)
            {
                if(GapMm>=0. && GapMm<=.25 && V.Send(Press)){E.Hit=Struck=true;Focus=0;Wait=0.;}
                else Cancel();
            }
            Age+=Returning?-Dt:Dt;
            if(Age<=0. || Age>=FKnock::End)Press=0;
        }
        E.Printed=Roll.Tick(Dt,int(V.Card(MetOren)),FRunSight::EPlate::None);
        Roll.Mark=Focus==1?-1.:Focus==2?1.:0.;
        E.Changed=V.Bits()!=Before;
        return E;
    }
private:
    double Study=0.,Wait=0.,Listen=0.,Age=0.;
    bool Set=false,Waiting=false,Returning=false,Struck=false;
    int Press=0,Focus=0;
};
}
