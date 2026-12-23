#pragma once
#include "WorkSight.h"
#define LEMURIA_LOOK_AHEAD 1

namespace Lemuria
{
// Only the head and eyes respond to interruptions. The wrist follows its
// own job. Look down to put a filter on the rack before turning the feet;
// defer a visitor's knock while the dipping vessel is near its low stop.
class FGlance
{
public:
    using V=FWorkerPose::V;
    using FCues=FWorkSight::FCues;
    explicit FGlance(bool Carrier=false):Quick(Carrier),NextBlink(Carrier?1.39:2.91){}
    double Turn() const {return Yaw;}
    double Down() const {return Pitch;}
    double Age() const {return Seconds;}
    bool Attending() const {return Look>0.;}
    static FCues Measure(const FLedger& L)
    {
        FCues C;
        const auto& Water=L.Meter;
        C.Glare=L.Averts();
        const double T=Water.Elapsed();
        C.Occupied=T>=7.55 && T<10.78;
        // Look along the four cuts, then back at the copper in the left hand.
        C.Job=C.Occupied?V{.64,-.26,-.64}:V{1.15,.84-.34*Water.Index(),-.57};
        if(T>10.9 && Water.Diverting())C.Job={.64,-.64,-.14};
        return C;
    }
    static FCues Carrier(const FFilterRun& Run)
    {
        using W=FFilterRun::EWork;
        FCues C;
        C.Occupied=!Run.Present();
        switch(Run.Work())
        {
        case W::Sort:
            C.Job={.78,-.19,-.64};break;
        case W::Carry:case W::Return:
            // Look to the seat as the final step lands, never fixate a
            // guest behind the shoulder during a loaded turn.
            if(Run.Age()<FCarrierStep::Journey-.56)
                C.Job={1.6,.04*std::sin(1.47*Run.Age()),-.28};
            else C.Job={.63,.02,-.56};
            break;
        case W::Release:C.Job={.84,.33,-.46};break;
        case W::Lift:C.Job={1.,-.39,-.27};break;
        default:C.Job={.6,.065,-.65};break;
        }
        return C;
    }
    void Tick(double Dt,const FCues& C,bool Across=false)
    {
        if(!std::isfinite(Dt) || !(Dt>0.))return;
        Dt=std::min(.10,Dt);Seconds+=Dt;
        const auto& G=C.Guest;
        // A person who asks from the side counter is outside the usual
        // passing glance. Don't widen the arrival cone in the street.
        const bool Side=Across && C.Mounted && !C.Occupied;
        const bool Facing=C.Near && (Side?G.X>.10:(G.X>.22 && std::abs(G.Y)<G.X*1.63)) &&
            std::abs(G.Z)<1.9 && std::hypot(G.X,G.Y)<4.4;
        // A new arrival earns one brief glance. Approaching, backing up a
        // centimetre and holding still does not earn one every second.
        if(!Facing)
        {
            Absent+=Dt;Look=Wait=0.;
            if(Absent>1.82)Noticed=false;
        }
        else
        {
            Absent=0.;
            if(C.Tap || !Noticed)
            {
                // Allow the measurer time to turn away from the far lip.
                // Don't accelerate the neck to make up for a late look.
                Noticed=true;Wait=C.Tap?4.1:1.55;Delay=C.Tap?.14:(Quick?.29:.39);
            }
            Wait=std::max(0.,Wait-Dt);Delay=std::max(0.,Delay-Dt);
            Look=std::max(0.,Look-Dt);
            if(C.Glare || C.Occupied)Look=0.;
            else if(Wait>0. && Delay<=0.)
            {
                Look=Wait>1.55?(Quick?1.56:2.08):(Quick?.94:1.16);Wait=0.;
            }
        }
        using S=FWorkSight;
        const bool Fix=C.Mounted && !C.Glare && (Attending() || C.Track);
        const V Mark=C.Glare?V{1.,-.73,-.56}:Attending()?G:C.Job;
        const auto Centre=S::Add(C.Head,S::Scale(S::Add(C.Eye[0],C.Eye[1]),.5));
        const V Ray=Fix?S::Minus(Mark,Centre):Mark;
        const bool Reach=Side && Attending();
        const double Sweep=Reach?84.:47.;
        const double TargetYaw=std::clamp(std::atan2(Ray.Y,Ray.X)*Degrees,-Sweep,Sweep);
        const double TargetPitch=std::clamp(-std::atan2(Ray.Z,std::hypot(Ray.X,Ray.Y))*Degrees,Reach?-24.:-16.,Fix?64.:32.);
        const auto Toward=[Dt](double From,double To,double Speed,double Rate)
        {
            return From+std::clamp((To-From)*(1.-std::exp(-Rate*Dt)),-Speed*Dt,Speed*Dt);
        };
        const double Follow=Attending()?.75:.72;
        Yaw=Toward(Yaw,TargetYaw*Follow,Quick || Reach?131.:114.,7.7);
        Pitch=Toward(Pitch,std::min(42.,(Fix?.76:.63)*TargetPitch),110.,8.9);
        Brow=Toward(Brow,Attending()?-4.1:C.Glare?1.5:-.32,26.,10.4);
        Tilt=Toward(Tilt,Attending()?(Quick?-2.7:2.2):.54*std::sin(1.73*Seconds),13.,6.);
        // The eyes get there first. As the chin catches up the two eyes
        // counter-rotate, each keeping its own line through the moving rim.
        const auto Local=S::Inverse(Skull(),S::Minus(S::Inverse(Neck(),Mark),C.Head));
        for(int I=0;I<2;++I)
        {
            double Horizontal=TargetYaw-Yaw,Vertical=TargetPitch-Pitch;
            if(Fix)
            {
                const auto Sight=S::Minus(Local,C.Eye[I]);
                const double Width=std::hypot(Sight.Y,Sight.Z);
                const double Arc=Width>1.e-9?Degrees*std::atan2(Width,Sight.X)/Width:0.;
                Horizontal=Sight.Y*Arc;Vertical=-Sight.Z*Arc;
            }
            auto& Aim=Eyes[I];
            const double Limit=Reach?22.:Fix?17.:13.6;
            Aim.Z=Toward(Aim.Z,std::clamp(Horizontal,-Limit,Limit),264.,36.);
            Aim.Y=Toward(Aim.Y,std::clamp(Vertical,-8.,Fix?22.:13.4),225.,30.);
        }
        if(Seconds>=NextBlink)
        {
            constexpr double Pause[]={3.11,4.87,2.95,5.08,4.52,3.54,5.87};
            Closing=Seconds;NextBlink+=Pause[(Blink+++(Quick?2:0))%7];
        }
    }
    void Pose(FWorkerPose& P) const
    {
        P.Turn[13]=Neck();P.Turn[18]=Skull();
        const double T=Seconds-Closing;
        const double Lid=.88*Ease(T/.08)*(1.-Ease((T-.14)/.106));
        for(int I=0;I<2;++I)
        {
            const double Drop=std::max(Lid,std::clamp(.035+Eyes[I].Y*.013,0.,.26));
            P.Turn[53+I*3]={0.,25.*Drop,0.};
            P.Turn[54+I*3]={0.,-9.*Drop,0.};
            P.Turn[55+I*3]={0.,Brow*(I?1.:.43),0.};
            P.Turn[59+I]=Eyes[I];
        }
    }
private:
    static constexpr double Degrees=57.29577951308232;
    static double Ease(double T){T=std::clamp(T,0.,1.);return T*T*(3.-2.*T);}
    bool Quick=false,Noticed=false;
    unsigned Blink=0;
    double Seconds=0.,NextBlink=0.,Closing=-1.,Absent=0.,Wait=0.,Delay=0.,Look=0.;
    V Neck() const {return {.34*Tilt,.41*Pitch,.43*Yaw};}
    V Skull() const {return {.66*Tilt,.59*Pitch,.57*Yaw};}
    V Eyes[2]={{0.,6.,0.},{0.,6.,0.}};
    double Pitch=9.,Yaw=0.,Brow=0.,Tilt=0.;
};
}
