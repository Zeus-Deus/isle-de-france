#pragma once
#include "NeriTask.h"
#define LEMURIA_PORTER 1

namespace Lemuria
{
// One stoppered jar: full towards the greens, empty back to the dry goods.
// It is always in a pair of hands or on one of the two rests. The round goes
// on when nobody is there; somebody standing in the way only delays it.
class FPorterRun
{
public:
    enum class EWork : std::uint8_t { Rest, Take, Lift, Carry, Set };
    static constexpr double West=43.70,Lane=-11.67,Span=9.10,East=West+Span;
    static constexpr double Pause=9.40,Taking=1.87,Lifting=.36,Setting=2.24;
    EWork Work() const {return Job;}
    bool Westbound() const {return ToWest;}
    bool Waiting() const {return Halt==EHalt::Stood;}
    double Age() const {return Travel;}
    double Progress() const {return std::clamp(Travel/Length(Job),0.,1.);}
    double Left() const {return Length(Job)-Travel;}
    // Seconds of walking he is committed to if somebody steps out now.
    double Coast() const
    {
        if(Job!=EWork::Carry || Halt==EHalt::Stood)return 0.;
        if(Halt==EHalt::Slowing)return std::max(0.,Mark-Travel);
        return FCarrierStep::Settled(Travel+.34,ToWest)>0.?std::min(.90,Left()):Left();
    }
    FCarrierStep Step() const
    {
        // Outbound in the fitted walk is eastbound in the hall.
        return FCarrierStep::Sample(Job==EWork::Carry?Travel:Job==EWork::Set?FCarrierStep::Journey:0.,ToWest);
    }
    void Tick(double Dt,bool Blocked)
    {
        if(!std::isfinite(Dt) || !(Dt>0.))return;
        Dt=std::min(Dt,86400.);
        while(Dt>0.)
        {
            // Walking is split finely enough to notice somebody step out.
            const double H=Job==EWork::Carry && (Blocked || Halt!=EHalt::None)?std::min(Dt,1./120.):Dt;
            Dt-=Advance(H,Blocked);
            if(Halt==EHalt::Stood && Blocked)return;
        }
    }
private:
    enum class EHalt : std::uint8_t { None, Slowing, Stood, Starting };
    EWork Job=EWork::Rest;
    EHalt Halt=EHalt::None;
    bool ToWest=true;
    double Travel=0.,From=0.,Mark=0.,Beat=0.;
    static constexpr double Slow=1.7,Start=.9;
    static double Length(EWork W)
    {
        return W==EWork::Rest?Pause:W==EWork::Take?Taking:W==EWork::Lift?Lifting:W==EWork::Set?Setting:FCarrierStep::Journey;
    }
    double Advance(double H,bool Blocked)
    {
        if(Job==EWork::Carry)
        {
            if(Halt==EHalt::None && Blocked)
            {
                // Finish the step. Stop only where both soles are down, and
                // never so late that the last turn has to be cut short.
                Mark=FCarrierStep::Settled(Travel+.34,ToWest);
                if(Mark>0.){Halt=EHalt::Slowing;From=Travel;Beat=0.;}
            }
            if(Halt==EHalt::Slowing)
            {
                const double Gap=Mark-From,Time=Slow*Gap;
                Beat+=H;const double U=std::min(1.,Beat/Time);
                Travel=From+Gap*(U*U*(3.-2.*U))+Time*U*(1.-U)*(1.-U);
                if(U>=1.){Travel=Mark;Halt=EHalt::Stood;Beat=0.;}
                return H;
            }
            if(Halt==EHalt::Stood)
            {
                // A breath after the way clears, not a twitch at each step.
                Beat=Blocked?0.:Beat+H;
                if(Beat>.45){Halt=EHalt::Starting;Beat=0.;}
                return H;
            }
            if(Halt==EHalt::Starting)
            {
                const double U=std::min(1.,(Beat+.5*H)/Start);
                Beat+=H;Travel+=H*U*U*(3.-2.*U);
                if(Beat>=Start)Halt=EHalt::None;
                if(Travel<Length(Job))return H;
            }
        }
        const double Rest=std::max(0.,Length(Job)-Travel);
        if(H+1.e-9<Rest){Travel+=H;return H;}
        const double Used=std::min(H,Rest);
        Travel=0.;Halt=EHalt::None;
        switch(Job)
        {
        case EWork::Rest:Job=EWork::Take;break;
        case EWork::Take:Job=EWork::Lift;break;
        case EWork::Lift:Job=EWork::Carry;break;
        case EWork::Carry:Job=EWork::Set;break;
        case EWork::Set:Job=EWork::Rest;ToWest=!ToWest;break;
        }
        return Used;
    }
};

// The grip, the arms and the carrying height are the fitted ones. Only the
// frame changes: the works' walk turned a quarter to run along the counters.
struct FPorterTask : FNeriTask
{
    static FWorkerPose::V Hall(FWorkerPose::V A)
    {
        return {FPorterRun::West+(A.Y+3.12),FPorterRun::Lane-(A.X-106.92),A.Z};
    }
    static void Sample(const FPorterRun& Run,double Seconds,FWorkerPose& P)
    {
        using Job=FPorterRun::EWork;
        P=FWorkerPose{};
        const auto S=Run.Step();P.Walk(S);
        const Job J=Run.Work();
        const double U=Run.Progress();
        const bool Take=J==Job::Take,Set=J==Job::Set,Walk=J==Job::Carry,Lift=J==Job::Lift;
        const double Up=Lift?Ease(U,0.,1.):Walk?1.:Set?1.-Ease(U,.045,.36):0.;
        const double Reach=Take?Ease(U,0.,.51):Set?1.-Ease(U,.612,.987):(Lift || Walk?1.:0.);
        const double Weight=Run.Westbound()?1.:0.;
        const double Phase=std::isfinite(Seconds)?Seconds*1.61:0.;
        const double Breath=std::sin(Phase);
        const double Check=J==Job::Rest?Ease(Run.Left(),3.10,.08):Take?1.-Reach*Reach:0.;
        const double Beat=S.Swing;
        const double Lean=Reach*(15.-(13.5+2.6*Weight)*Up)+4.*Check+.62*Breath+Beat*Beat*(Walk?1.3:1.75);
        const double Twist=(Walk?9.2:12.5)*Beat+2.7*Check;
        const Vec Pivot={-.033677895,0.,.994501829};
        constexpr Vec Back[]={{-.0655412,0.,1.0578932},{-.0439524,0.,1.1317568},{-.032967,0.,1.2363008}};
        Rot Chest=Turn({S.Pelvis.X,S.Pelvis.Y,S.Pelvis.Z});Vec Spine=Pivot;
        for(int K=0;K<3;++K)
        {
            Spine=Spine+Chest.Apply(Back[K]-(K?Back[K-1]:Pivot));
            const Vec A=Vec{-.61*S.Pelvis.X,Lean-.92*S.Pelvis.Y,Twist}*(K==0?.32:K==1?.38:.30);
            P.Turn[2+K]=A.Value();Chest=Chest*Turn(A);
        }
        Vec At=Mix({.405,0.,1.326-S.Z},
                   {.365+.004*Beat*Beat,-.009*Beat,1.438-.012*Weight-S.Z+.53*(S.Z-.315)},Up);
        if(Lift)At.Z+=.007*Ease(U,.22,.71)*(1.-Ease(U,.71,1.));
        const Rot Tray=Turn({.74*Beat,.6*Beat*Beat,2.4*Beat});
        const Rot Pin=Tray*Turn({0.,14.,0.});
        const Rot World=Turn({0.,0.,S.Yaw}),Quarter=Turn({0.,0.,-90.});
        const Vec Origin=Vec{S.X,S.Y,S.Z}+World.Apply(At);
        const Rot Frame=World*Tray;
        // Frame and jar are one rigid load. Nothing hides either of them.
        for(int K=0;K<2;++K)
        {
            const Vec Seat=Origin+Frame.Apply({0.,0.,K?.022:0.});
            P.Prop[K]={Hall(Seat.Value()),(Quarter*Frame).Log().Value(),true};
        }
        for(int I=0;I<2;++I)
        {
            const double D=I?1.:-1.;
            const double Open=Take?1.-Ease(U,.61+.045*I,.89+.04*I):Set?Ease(U,.421+.018*I,.586+.017*I):0.;
            const Vec Wrist=At+Tray.Apply({0.,D*.186,.094})+
                Pin.Apply({-.080-.016*Open*(1.-Open),D*(.036+.062*Open),-.004*Ease(Open,0.,.35)});
            const Rot Hand=Pin*Turn({-D*33.1995,-43.1785,-D*9.0989});
            const double Swing=-D*Beat;
            Arm(P,I,Chest,Spine,Wrist,Hand,Reach,Swing,Check*(I?.42:1.));
            Fingers(P,I,Reach,Open*(1.72-.72*Open),Swing);
        }
        P.Root=Hall(P.Root);P.Yaw=S.Yaw-90.;
    }
    // Where to look, in hall metres. False while simply walking ahead.
    static bool Focus(const FPorterRun& Run,const FWorkerPose& P,FWorkerPose::V& Mark)
    {
        using Job=FPorterRun::EWork;
        const bool Landing=Run.Work()==Job::Carry && Run.Left()<.56;
        if(Run.Work()==Job::Carry && !Landing)return false;
        if(Run.Work()==Job::Rest && Run.Left()>3.1)return false;
        Mark=Landing?FWorkerPose::V{Run.Westbound()?FPorterRun::West:FPorterRun::East,FPorterRun::Lane+.405,1.40}:P.Prop[1].At;
        return true;
    }
    // The floor he still needs, the jar held out ahead of him, and room to
    // talk over it: any closer and he is only a chest and a lid.
    static double Reach(const FPorterRun& Run)
    {
        if(Run.Work()!=FPorterRun::EWork::Carry)return 0.;
        const double Ahead=std::cos((Run.Step().Yaw-90.)*.017453292519943295);
        return (Run.Westbound()?-.92:.92)*Run.Coast()+.68*Ahead;
    }
    // Kept waiting, he looks at the person, now and then past them, and back.
    static bool Asking(const FPorterRun& Run,double Seconds)
    {
        return Run.Waiting() && std::isfinite(Seconds) && std::fmod(std::abs(Seconds),6.4)<5.1;
    }
    static bool InWay(const FPorterRun& Run,double X,double Y)
    {
        // Ahead of the next two steps and as wide as the load, in the hall.
        if(Run.Work()!=FPorterRun::EWork::Carry || !std::isfinite(X+Y))return false;
        const auto S=Run.Step();const auto At=Hall({S.X,S.Y,S.Z});
        const double Along=(X-At.X)*(Run.Westbound()?-1.:1.);
        return Along>-.30 && Along<2.10 && std::abs(Y-At.Y)<.78;
    }
};
}
