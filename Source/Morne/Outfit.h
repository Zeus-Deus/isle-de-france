#pragma once
#include "Boarding.h"

namespace Lemuria
{
// Only the clock reverses. Both directions use the same pickup, swivel,
// catch and withdrawal; stowing leaves each item in its original cradle.
struct FOutfit
{
    static constexpr double Length=10.8;
    double Time=0.,Aim=0.;
    bool Worn() const { return Time==Length; }
    bool Busy() const { return Time!=Aim; }
    bool Stowed() const { return Time==0. && !Busy(); }
    struct FPoint { double X,Y,Z; };
    struct FKey
    {
        double At;
        FPoint Pickup,Waist;
        double Bend,Turn;
        FPoint Pole;
    };
    // Measured paths in the moving boat, centimetres. Hold the bottle aft
    // of the arm while the hose takes the outside route around the elbow.
    static constexpr FKey Lift[]={
        {5.08,{-80.2,59.1,0.},{-80.2,-11.5,83.5},25.,4.,{-.14,-.69,-.74}},
        {5.34,{-80.2,57.,.9},{-80.2,-11.5,83.5},25.,6.,{-.14,-.69,-.74}},
        {5.78,{-80.2,47.8,16.3},{-67.,-10.8,92.6},16.,18.,{-.21,-.57,-.8}},
        {6.33,{-86.6,25.3,42.8},{-41.8,-4.8,100.8},5.,-34.,{-.23,-.68,.7}},
        {6.92,{-86.6,4.,62.},{-38.7,.6,103.6},0.,-134.,{.43,.67,.67}},
        {7.49,{-86.6,-19.9,74.6},{-38.7,6.8,103.6},0.,-167.,{-.31,.8,.54}},
        {8.40,{-86.6,-19.9,74.6},{-38.7,6.8,103.6},0.,-167.,{-.31,.8,.54}},
        {9.06,{-73.5,-19.9,74.6},{-73.5,6.8,103.6},0.,-139.,{-.73,.17,.66}}};
    double Phase(double A,double B) const {return FBoarding::Ease(A,B,Time);}
    static FPoint Blend(FPoint A,FPoint B,double T)
    {
        return {A.X+(B.X-A.X)*T,A.Y+(B.Y-A.Y)*T,A.Z+(B.Z-A.Z)*T};
    }
    FKey Action() const
    {
        int K=1;
        while(K+1<int(sizeof(Lift)/sizeof(FKey)) && Time>Lift[K].At)++K;
        const auto& A=Lift[K-1];const auto& B=Lift[K];
        const double U=Phase(A.At,B.At);
        FKey Result{Time,Blend(A.Pickup,B.Pickup,U),Blend(A.Waist,B.Waist,U),
            FBoarding::Mix(A.Bend,B.Bend,U),FBoarding::Mix(A.Turn,B.Turn,U),Blend(A.Pole,B.Pole,U)};
        if(Time<5.08)
        {
            const double Bow=Phase(.06,.68)-Phase(1.26,1.70)+Phase(4.28,5.08);
            Result.Waist.Z=83.5+24.35*(1.-Phase(.06,.68));
            Result.Bend=25.*Bow;
        }
        return Result;
    }
    void Change(){Aim=Worn()?0.:Length;}
    void Advance(double& X,double& Y,double Dt)
    {
        // Finish a manual approach before reaching. The final 24 cm are
        // still footsteps; the eye never snaps to the handling pose.
        const auto Start=Action().Waist;
        const double Gap=std::hypot(Start.X-X,Start.Y-Y);
        if(Gap>.001)
        {
            const double Take=std::min(1.,84.*Dt/Gap);
            X+=(Start.X-X)*Take;Y+=(Start.Y-Y)*Take;return;
        }
        Time+=std::clamp(Aim-Time,-1.18*Dt,Dt);
        if(std::abs(Aim-Time)<1.e-7)Time=Aim;
        const auto Foot=Action().Waist;X=Foot.X;Y=Foot.Y;
    }
};
}
