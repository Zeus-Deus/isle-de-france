#pragma once
#include "Knock.h"
#include "ProofVisit.h"
#define LEMURIA_PROOF_BENCH 1

namespace Lemuria
{
// Copy bench in the public aisle. The frame is hinged along its spine.
// A release at the left of the board trips the spring only after contact;
// the visitor can leave while the leaf is still travelling.
class FProofBench
{
public:
    using FPoint=FRunSight::FPoint;
    enum class ETarget { None,Study,Release };
    struct FView
    {
        FPoint Eye{},Aim{};
        bool Visit=false,Still=false,Clear=false,Fitted=false,PinClear=false;
    };
    struct FEvent {bool Hit=false,Landed=false,Changed=false;};
    // Survey metres. +U goes to the visitor's right, +V up the slant.
    static constexpr double X=48.57,Y=-10.928,Z=1.485,Tilt=32.;
    static constexpr double C=.848048096156426,S=.529919264233205;
    static constexpr double LatchY=-11.074,Pin=-.353;
    static constexpr double Offset=.143,Span=.96,Clearance=.26;
    static constexpr FPoint Board(double U,double V,double Front=0.)
    {
        return {X-U,Y+V*S-Front*C,Z+V*C+Front*S};
    }
    static constexpr FPoint Middle(bool NumberOut){return Board(NumberOut?-Offset:Offset,0.);}
    static constexpr FPoint Button(){return {X-Pin,LatchY-.01266*C,Z+.01266*S};}
    static bool Near(FPoint Eye)
    {
        return Eye.X>X-.50 && Eye.X<X+.50 && Eye.Y>=-12.31 && Eye.Y<=-11.52 && Eye.Z>1.82 && Eye.Z<2.06;
    }
    static bool On(const FView& View,FPoint Mark,double Width,double Height)
    {
        const auto& P=View.Eye;const auto& D=View.Aim;
        const double Slope=C*D.Y-S*D.Z;
        if(!Near(P) || !std::isfinite(D.X+D.Y+D.Z) || !(Slope>.0001 && D.Y>0.))return false;
        const double T=(C*(Mark.Y-P.Y)-S*(Mark.Z-P.Z))/Slope;
        const double U=Mark.X-P.X-T*D.X,V=(P.Y+T*D.Y-Mark.Y)*S+(P.Z+T*D.Z-Mark.Z)*C;
        return T>0. && std::abs(U)<Width && std::abs(V)<Height;
    }
    bool Correct() const {return Left;}
    ETarget Looking() const {return Target;}
    bool Busy() const {return Active;}
    bool Moving() const {return Travel<Span;}
    double Angle() const
    {
        const double T=std::clamp((Travel-Clearance)/(Span-Clearance),0.,1.);
        // A short unloaded traverse between the sprung cheeks, eased at
        // both ends. Don't let a returning finger pass through the leaf.
        const double Sweep=180.*T*T*(3.-2.*T);
        return Moving()?(Left?180.-Sweep:Sweep):(Left?180.:0.);
    }
    double Reach() const
    {
        if(!Active)return 0.;
        const double T=std::clamp(std::min(Age/FKnock::Seat,(FKnock::End-Age)/(FKnock::End-FKnock::Withdraw)),0.,1.);
        return T*T*(3.-2.*T);
    }
    void Cancel()
    {
        Target=ETarget::None;Wait=Study=0.;
        if(Active && !Returning && !Struck){Returning=true;Age=std::min(Age,FKnock::Seat);}
    }
    bool Ready(const FProofVisit&) const {return !Active && !Moving() && Target==ETarget::Release && Wait>=.23;}
    bool Begin(const FProofVisit& V,bool WithinReach)
    {
        if(!WithinReach || !Ready(V))return false;
        Active=true;Returning=Struck=false;Age=0.;return true;
    }
    FEvent Tick(FProofVisit& V,double Dt,const FView& View,bool Attended,bool Seated,double GapMm)
    {
        FEvent E;
        if(!std::isfinite(Dt) || !(Dt>0.))return E;
        const bool Quiet=Attended && Dt<=.10 && Seated && !Moving() && View.Fitted && View.Visit && View.Still && View.Clear;
        const bool PinHit=Quiet && View.PinClear && On(View,Button(),.049,.049);
        const bool Read=Quiet && !Active && On(View,Middle(Left),.095,.084);
        Target=PinHit?ETarget::Release:Read?ETarget::Study:ETarget::None;
        Wait=PinHit?std::min(1.,Wait+Dt):0.;
        Study=Read?std::min(1.,Study+Dt):0.;
        if(Study>=.71)E.Changed=V.Glass(Left);
        if(Moving())
        {
            Travel=std::min(Span,Travel+Dt);
            if(!Moving()){Left=!Left;E.Landed=true;}
        }
        if(Active)
        {
            if(!Struck && !Returning && !PinHit)Cancel();
            if(!Struck && !Returning && Age>=FKnock::Seat)
            {
                if(GapMm>=0. && GapMm<=.25){E.Hit=Struck=true;Travel=0.;Wait=0.;}
                else Cancel();
            }
            Age+=Returning?-Dt:Dt;
            if(Age<=0. || Age>=FKnock::End)Active=false;
        }
        return E;
    }
private:
    double Wait=0.,Study=0.,Age=0.,Travel=Span;
    ETarget Target=ETarget::None;
    bool Active=false,Returning=false,Struck=false,Left=false;
};
}
