#pragma once
#include "Ledger.h"
#define LEMURIA_PAPER_FEED 1

namespace Lemuria
{
// In metres in the same frame as the street. The two sheets lean back
// from the path. UV0 on the paper runs right, down; its centre bows 1 mm.
struct FRunSight
{
    struct FPoint {double X,Y,Z;};
    using EPlate=FLedger::EPlate;
    static constexpr double X=105.64,Z=1.485,Tilt=22.;
    static constexpr double Y(int I){return I?-1.43:-4.;}
    static constexpr bool AtWeighing(FPoint Eye)
    {
        return Eye.X>=103.88 && Eye.X<=104.95 && Eye.Y>=-5.99 && Eye.Y<=-5.31 &&
               Eye.Z>=1.83 && Eye.Z<=2.03;
    }
    static EPlate Read(FPoint Eye,FPoint Aim,bool Offered)
    {
        if(!std::isfinite(Eye.X+Eye.Y+Eye.Z+Aim.X+Aim.Y+Aim.Z) || Eye.X>105.32 || Eye.X<104.12 ||
           Eye.Z<1.78 || Eye.Z>2.07)return EPlate::None;
        constexpr double C=.9271838545667873,S=.37460659341591224;
        const double Forward=C*Aim.X-S*Aim.Z;
        if(Forward<=.00001 || Aim.X<=0.)return EPlate::None;
        const double T=(C*(X-Eye.X)+S*(Eye.Z-Z)-.016)/Forward;
        const double DX=Eye.X+T*Aim.X-X,DZ=Eye.Z+T*Aim.Z-Z;
        const double V=.5-(S*DX+C*DZ)/.326;
        if(!(T>0. && V>.023 && V<.977))return EPlate::None;
        for(int I=0;I<2;++I)
        {
            if(std::abs(Eye.Y-Y(I))>.56)continue;
            const double U=.5+(Eye.Y-Y(I)+T*Aim.Y)/.502;
            if(!(U>.026 && U<.974))continue;
            if(I)return EPlate::Filter;
            if(!Offered)return EPlate::Gauge;
            // Enforce the unprinted gutter. Holding on an edge, a word in
            // the question, or the instruction below it isn't consent.
            if(V<.790 || V>.908)break;
            if(U>.046 && U<.477)return EPlate::Public;
            if(U>.521 && U<.951)return EPlate::Seal;
        }
        return EPlate::None;
    }
};

// Finish the leaf already under the rollers before taking a fresh one.
// Never accept a knock on moving stock or replay an old answer on entry.
struct FPressRoll
{
    int From=0,To=0;
    double Travel=1.,Mark=0.;

    void Set(int Leaf){From=To=Leaf;Travel=1.;Mark=0.;}
    double Feed() const {return Travel*Travel*(3.-2.*Travel);}
    bool Held(int Leaf) const {return Travel==1. && To==Leaf;}
    double Selection() const {return Mark;}
    bool Tick(double Dt,int Leaf,FLedger::EPlate Focus)
    {
        if(!std::isfinite(Dt) || !(Dt>0.))return false;
        const bool Start=Travel==1. && Leaf!=To;
        if(Start){From=To;To=Leaf;Travel=0.;}
        Travel=std::min(1.,Travel+Dt/.396);
        Mark=0.;
        if(Held(3) && To==Leaf)
        {
            if(Focus==FLedger::EPlate::Public)Mark=-1.;
            if(Focus==FLedger::EPlate::Seal)Mark=1.;
        }
        return Start;
    }
};
}
