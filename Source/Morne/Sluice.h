#pragma once
#include <algorithm>
#include <cmath>
#include "PullHand.h"

namespace Lemuria
{
// Equalisation is fictional. Mechanical interlock: a pull winds a common
// drive, the old leaf seats, a bypass opens, then the new leaf can lift.
// A returning diver need not operate an unreachable handle from behind.
struct FSluice
{
    enum class EPhase { Shut,Outer,SeaToPool,Inner,PoolToSea,Leave };
    EPhase Phase=EPhase::Shut;
    double Raise[2]={},Handle[2]={},Head=0.,Hold=0.,Reach=0.;
    bool Downstream=false;
    static constexpr double Stop(int J){return 11.+10.*J;}
    static double Ease(double V){return V*V*(3.-2.*V);}
    static double Lift(double V){return 2.90*Ease(V);}
    bool Through(int J) const {return J>=0 && J<2 && Lift(Raise[J])>=2.83;}
    bool Pull(int J,double X,double Y,double Z,double Yaw,double Pitch,bool Equipped)
    {
        if(!Equipped || J<0 || J>1 || (J==0?Phase!=EPhase::Shut:Phase!=EPhase::Outer || !Through(0)))return false;
        const double A=Stop(J)-1.32-X,B=-2.-Y,C=-1.54-Z;
        const double D=std::sqrt(A*A+B*B+C*C);
        constexpr double Rad=.017453292519943295;
        const double Face=(A*std::cos(Yaw*Rad)+B*std::sin(Yaw*Rad))*std::cos(Pitch*Rad)+C*std::sin(Pitch*Rad);
        if(!std::isfinite(Face+D) || D>.96 || A<-.04 || std::abs(C)>.50 || Face<.63*D)return false;
        Phase=J?EPhase::SeaToPool:EPhase::Outer;Hold=FPullHand::Unlock;Reach=FPullHand::Wind;return true;
    }
    void Step(double Dt,double X,bool Here)
    {
        if(!Here || !(Dt>0.))return;
        const auto Slide=[&](int J,bool Open)
        {
            if(!Open && std::abs(X-Stop(J))<2.10)return false;
            Raise[J]=std::clamp(Raise[J]+(Open?.50:-.58)*Dt,0.,1.);
            return Raise[J]==(Open?1.:0.);
        };
        const auto Wait=[&](){Hold=std::max(0.,Hold-Dt);return Hold>0.;};
        // A pull first closes the distance from the sculling wrist. Wind
        // only for the fraction of this update after contact, even at 15 Hz.
        const double Loaded=std::max(0.,Dt-Reach);
        Reach=std::max(0.,Reach-Dt);
        for(int J=0;J<2;++J)
        {
            const bool Draw=(J==0?Phase==EPhase::Outer:Phase==EPhase::SeaToPool || Phase==EPhase::Inner);
            Handle[J]=std::clamp(Handle[J]+(Draw?2.85*Loaded:-1.73*Dt),0.,1.);
        }
        switch(Phase)
        {
        case EPhase::Shut:break;
        case EPhase::Outer:
            if(X<5.4){Phase=EPhase::Leave;break;}
            if(!Wait())Slide(0,true);
            break;
        case EPhase::SeaToPool:
            if(Wait() || !Slide(0,false))break;
            Head=std::min(1.,Head+Dt*.39);
            if(Head==1. && Slide(1,true)){Phase=EPhase::Inner;Downstream=false;}
            break;
        case EPhase::Inner:
            if(X>21.7)Downstream=true;
            // Returning from either the chamber or the race is always
            // possible. The downstream pull works again after reversal.
            if(X<16.45 && (Downstream || X<15.5)){Phase=EPhase::PoolToSea;Hold=.39;}
            break;
        case EPhase::PoolToSea:
            if(Wait() || !Slide(1,false))break;
            Head=std::max(0.,Head-Dt*.39);
            if(Head==0.){Phase=EPhase::Outer;Downstream=false;}
            break;
        case EPhase::Leave:
            if(Slide(0,false))Phase=EPhase::Shut;
            break;
        }
    }
};
}
