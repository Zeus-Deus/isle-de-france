#pragma once
#include <cmath>
#include <algorithm>

namespace Lemuria
{
// In-game reduced order wing. World metres, seconds, radians. This steering
// model is for a fictional descent and not suitable for real navigation.
struct FAir { double X=0,Y=0,Z=0; };
struct FGlide
{
    double X=0,Y=0,Z=0,Yaw=0;
    double Speed=10.2,Sink=1.145,Roll=0,Pitch=0;
    double BankRate=0,Swing=0,Brake=0,Lean=0,Flare=0;
    double Distance=0,Time=0;
    static double Follow(double x,double to,double rate,double dt)
    {
        return to+(x-to)*std::exp(-dt*rate);
    }
    void Substep(double dt,double Turn,double Bar,FAir Air,bool Land)
    {
        Time+=dt;
        Flare=Follow(Flare,Land?1.:0.,3.8,dt);
        Lean=Follow(Lean,std::clamp(Turn,-1.,1.)*(1.-Flare),5.4,dt);
        Brake=Follow(Brake,std::clamp(-Bar,-1.,1.),4.6,dt);
        // Compliance in roll is felt even after the controls recentre.
        const double Want=Lean*(.66-.08*std::abs(Brake));
        BankRate+=dt*(8.1*(Want-Roll)-4.5*BankRate);
        Roll+=dt*BankRate;
        const double Load=1./std::cos(Roll);
        const double Slow=std::max(Brake,0.),Fast=std::max(-Brake,0.);
        const double Trim=10.2+3.46*Fast-3.73*Slow-.37*std::abs(Lean);
        const double Pull=((1.-Flare)*Trim+Flare*3.13-Speed)*(1.09+1.31*Flare);
        Speed+=dt*Pull;
        const double WindAngle=9.81*std::tan(Roll)/Speed;
        Yaw+=dt*WindAngle;
        // Speed polar: stalled and accelerated flight both cost height.
        // The load factor rises in a sustained turn. A transient pitch
        // response turns speed into lift, not free translation on landing.
        const double Loss=1.145+.063*std::pow(Speed-10.2,2.)+.057*(Speed-10.2)+.32*Slow*Slow;
        const double Attitude=-.021*Pull+.032*Brake-.071*Fast+.097*Flare;
        Swing+=dt*(4.4*(Attitude-Pitch)-2.89*Swing);Pitch+=dt*Swing;
        const double Fall=Loss*std::pow(Load,1.63)-.083*std::max(0.,-Pull);
        Sink=Follow(Sink,std::max(.14,Fall*(1.-Flare)+.50*Flare),2.6,dt);
        const double DX=Speed*std::cos(Yaw)+Air.X,DY=Speed*std::sin(Yaw)+Air.Y;
        X+=DX*dt;Y+=DY*dt;Z+=(Air.Z-Sink)*dt;
        Distance+=std::hypot(DX,DY)*dt;
    }
    void Advance(double dt,double Turn,double Bar,FAir Air,bool Land)
    {
        const int N=std::max(1,int(std::ceil(dt*120.-1.e-6)));
        for(int i=0;i<N;++i)Substep(dt/N,Turn,Bar,Air,Land);
    }
};

struct FBrakes { double Turn,Bar; bool Land; };
struct FPass
{
    int Leg=0;
    // The pilot fits along the western strand but a live wing catches
    // the overhanging palms. Approach the broad return from open water.
    static constexpr double SandX=41.65, SandY=3.30;
    static FAir Wind(const FGlide& S)
    {
        const double H=std::clamp(S.Z*.018,0.,1.);
        const double Gust=std::sin(.46*S.Time+.014*S.Y)+.47*std::cos(.218*S.Time+.019*S.X);
        return {-.24+H*(.49+.32*Gust),.29+H*(1.17+.31*Gust),H*(.14*Gust-.07*std::sin(S.Time*.105))};
    }
    FBrakes Controls(const FGlide& S,FAir A,double /*Dt*/,bool Manual,double T,double B)
    {
        constexpr double Pi=3.141592653589793;
        const double X=SandX-S.X,Y=SandY-S.Y;
        const double D=std::hypot(X,Y);
        // Keep enough range in reserve for a manual bank during the turn.
        if(!Leg && S.Y< -45. && (S.Z*8.3-D<119. || S.Z<38.))Leg=1;
        if(Leg && S.Z<1.38 && D<30.)Leg=2;
        if(Manual && Leg!=2)return {T,B,false};
        const double Course=Leg?std::atan2(Y,X):std::atan2(-761.-S.Y,-445.-S.X);
        const double Cross=A.Y*std::cos(Course)-A.X*std::sin(Course);
        const double Aim=Course-std::asin(std::clamp(Cross/S.Speed,-.96,.96));
        const double Delta=std::remainder(Aim-S.Yaw,2.*Pi);
        const double Right=std::clamp(1.47*Delta-.97*S.Roll-.26*S.BankRate,-.81,.81);
        if(!Leg)return {Right,0.,false};
        // A course-hold trims for the glide angle remaining, not a target
        // position or an animation. Guidance never writes the pilot pose.
        const double High=S.Z-.25-D*.124;
        const double Bar=std::clamp(.65+.29*High,0.,1.);
        if(Leg==2)return {0.,0.,true};
        return {Right,std::abs(Delta)>.48?0.:Bar,false};
    }
};

// Only the ground solver can confirm contact. A missed landing retains
// both exposures but must be retried explicitly, never by held input.
#define MORNE_HAS_WING_TRANSFER 1
struct FDeparture
{
    enum class EPhase { Foot, Fit, Ready, Free, Rollout, Missed };
    EPhase Phase=EPhase::Foot;
    FGlide Wing;
    FPass Course;
    double Age=0.,Run=0.;
    bool Released=false,Guide=true,TrimArmed=false;
    static constexpr double FitSeconds=3.725,RunSeconds=.915,BrakeSeconds=1.09;
    bool Active() const { return Phase!=EPhase::Foot; }
    bool Staged() const { return Phase==EPhase::Ready; }
    bool Flying() const { return Phase==EPhase::Free; }
    bool Rollout() const { return Phase==EPhase::Rollout; }
    bool Missed() const { return Phase==EPhase::Missed; }
    bool Begin(bool Exposed,bool AtBag)
    {
        if(Active() || !Exposed || !AtBag)return false;
        *this=FDeparture();Phase=EPhase::Fit;return true;
    }
    bool Undo()
    {
        if(!Active() || Flying() || Rollout())return false;
        *this=FDeparture();return true;
    }
    bool CanLand() const
    {
        return Flying() && Wing.Z<.8 && Wing.Speed<6. && Wing.Sink<1. &&
            std::abs(Wing.Roll)<.29 && std::hypot(Wing.X-FPass::SandX,Wing.Y-FPass::SandY)<9.;
    }
    void Touch() { if(CanLand()){Phase=EPhase::Rollout;Age=0.;} }
    void Miss() { if(Flying()){Phase=EPhase::Missed;Age=0.;} }
    void Step(double Dt,double Forward,double Turn,bool Resume,bool Attended)
    {
        if(!Attended || !Active() || Missed() || Dt<=0.)return;
        Age+=Dt;
        if(Phase==EPhase::Fit)
        {
            if(Age>=FitSeconds){Phase=EPhase::Ready;Age=0.;}
            return;
        }
        if(Staged())
        {
            if(Forward<.16)Released=true;
            Run=std::clamp(Run+(Released && Forward>.55?Dt:-Dt*.56)/RunSeconds,0.,1.);
            if(Run<1.)return;
            Wing.X=-153.45;Wing.Y=794.5;Wing.Z=246.19;Wing.Yaw=-1.52;
            Wing.Speed=6.9;Wing.Sink=.58;Phase=EPhase::Free;Age=0.;
            return;
        }
        if(Rollout())
        {
            if(Age>2.65)*this=FDeparture();
            return;
        }
        // The last running step must not also put the pilot on speed bar.
        // Looking around never affects either heading or steering mode.
        if(Forward<.16)TrimArmed=true;
        const double Bar=TrimArmed?Forward:0.;
        if(std::abs(Turn)>.12 || std::abs(Bar)>.12)Guide=false;
        if(Resume)Guide=true;
        const FAir A=Course.Wind(Wing);
        const auto C=Course.Controls(Wing,A,Dt,!Guide,Turn,Bar);
        Wing.Advance(Dt,C.Turn,C.Bar,A,C.Land);
    }
};

// Positions are in centimetres relative to the moving hip. During the
// braking stride a planted shoe stays where it first took weight, instead
// of being dragged along with the pilot. The trailing shoe closes last.
#define MORNE_HAS_LOADED_STEPS 1
struct FRunout
{
    struct FPlant { double Ahead,Lift,Arc; bool Contact; };
    double Forward=0.,Length=0.,Previous=0.,Phase=0.;
    int Count=0;
    FRunout()=default;
    FRunout(double Speed,double Before,double Now)
    {
        const double End=50.*Speed*FDeparture::BrakeSeconds;
        Count=std::clamp(int(std::round(End/51.)),4,7);
        Length=End/Count;
        auto At=[this](double T)
        {
            double U=std::clamp(T/FDeparture::BrakeSeconds,0.,1.);
            return Count*U*(2.-U)+std::clamp((T-FDeparture::BrakeSeconds)/.34,0.,1.);
        };
        Previous=At(Before);Phase=At(Now);Forward=Length*std::min(double(Count),Phase);
    }
    FPlant Sole(int Side) const
    {
        double Goal=0.,Air=0.;bool Planted=false;
        for(int Step=Side?1:2;Step<=Count+1;Step+=2)
        {
            if(Phase<=Step-1.)break;
            double To=Step<Count?Step*Length:Count*Length+(Side?6.:-6.);
            double U=std::clamp((Phase-Step+1.)/.94,0.,1.);
            Goal+=(To-Goal)*U*U*(3.-2.*U);
            Air=U<1.?std::sin(U*3.141592653589793):0.;
            Planted=Previous<Step-.06 && Phase>=Step-.06;
        }
        return {Goal-Forward,13.2*Air*Air,Air,Planted};
    }
};
}