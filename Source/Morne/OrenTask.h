#pragma once
#include "BrakeRun.h"
#include "OrenKeys.h"

namespace Lemuria
{
// Read what the post transmits. The only clocks are the existing brake
// and the continuous shift clock; there is no action to restart on approach.
struct FOrenTask
{
private:
    using V=FWorkerPose::V;
    static constexpr double HalfRad=.008726646259971648;
    static V Scaled(V A,double T){return {A.X*T,A.Y*T,A.Z*T};}
    static double Length(V A){return std::sqrt(A.X*A.X+A.Y*A.Y+A.Z*A.Z);}
    struct Quat {V Axis;double W;};
    static Quat Exp(V A)
    {
        double N=Length(A);
        return {Scaled(A,N>0.?std::sin(HalfRad*N)/N:0.),std::cos(HalfRad*N)};
    }
    static V Blend(V A,V B,double U)
    {
        if(U<=0.)return A;
        if(U>=1.)return B;
        auto [X,W]=Exp(A);
        auto [Y,H]=Exp(B);
        double D=X.X*Y.X+X.Y*Y.Y+X.Z*Y.Z+W*H;
        if(D<0.){Y=Scaled(Y,-1.);H=-H;D=-D;}
        double L=1.-U,R=U;
        if(D<.999999)
        {
            double T=std::acos(D);
            L=std::sin(T*L);R=std::sin(T*R);
        }
        // atan2 and the unit axis both cancel the common 1/sin(T).
        V Sum{L*X.X+R*Y.X,L*X.Y+R*Y.Y,L*X.Z+R*Y.Z};
        double N=Length(Sum);
        return N>0.?Scaled(Sum,std::atan2(N,L*W+R*H)/(HalfRad*N)):V{};
    }
    static double Ramp(double A,double B,double T)
    {
        double U=std::clamp((T-A)/(B-A),0.,1.);
        return U*U*(3.-2.*U);
    }
    // Set is the sound of oak against stone. Invert the actual eased descent
    // to stretch the anticipation with a heavy load, not the blink or recovery.
    static double BeatTime(const FBrakeRun& Run)
    {
        using E=FBrakeRun::EBeat;
        switch(Run.Beat())
        {
        case E::Lower:return 6.2*(std::sin(std::asin(std::clamp(2.*Run.Down()-1.,-1.,1.))/3.)-.5);
        case E::Set:return Run.Age();
        case E::Pass:return .91+Run.Age();
        case E::Return:return 3.55+Run.Age();
        default:return -10.;
        }
    }
    static double Begin(const FBrakeRun& Run)
    {
        // Sometimes he recognises the next load a tooth earlier.
        return -1.84-.065*double(Run.Received()%4);
    }
public:
    static bool Occupied(const FBrakeRun& Run)
    {
        double T=BeatTime(Run);
        return T>Begin(Run) && T<4.85;
    }
    static void Sample(const FBrakeRun& Run,double Clock,FWorkerPose& P)
    {
        using namespace OrenKeys;
        P=FWorkerPose{};
        P.Root={106.69,2.36,-3.52150};P.Yaw=180.;
        const double T=BeatTime(Run);
        const double Start=Begin(Run);
        Key From=Wait,To=Wait;
        double U=0.;
        if(T< -1.10){To=Raise;U=Ramp(Start,-1.10,T);}
        else if(T< -.62){From=Raise;To=Listen;U=Ramp(-1.10,-.62,T);}
        else if(T< -.20){From=Listen;To=Touch;U=Ramp(-.62,-.20,T);}
        else if(T<1.27){From=Touch;To=Ease;U=Ramp(Run.Cargo()==2?.39:.30,1.27,T);}
        else if(T<3.36){From=Ease;To=Check;U=Ramp(1.27,2.74,T);}
        else if(T<4.09){From=Check;To=Step;U=Ramp(3.36,4.09,T);}
        else {From=Step;U=Ramp(4.09,4.85,T);}
        const auto& A=Keys[From];const auto& B=Keys[To];
        for(unsigned I=0;I<sizeof(Joint)/sizeof(int);++I)P.Turn[Joint[I]]=Blend(A.Turn[I],B.Turn[I],U);
        auto Mix=[U](double X,double Y){return X+(Y-X)*U;};
        for(int Side=0;Side<2;++Side)
        {
            // Fixed hinge axes: interpolation in curl angle is exact slerp.
            const double Curl=Mix(A.Curl[Side],B.Curl[Side]);
            for(int Digit=0;Digit<5;++Digit)
            {
                int I=23+Digit*6+Side;
                V Axis=Flex[Digit][Side];
                P.Turn[I]=Scaled(Axis,Curl);
                P.Turn[I+2]=Scaled(Axis,1.46*Curl);
                P.Turn[I+4]=Scaled(Axis,.72*Curl);
            }
        }
        // Roll the left thumb clear, then let its pad land last. Straight
        // interpolation nicks the line just before and after the pinch.
        if(To==Check || From==Check)
        {
            double Near=To==Check?U:1.-U;
            double Square=Near*Near,Fourth=Square*Square;
            P.Turn[47].Z+=18.*(1.-Near)*Fourth*Fourth;
        }
        // A little rise at the collar and a slow rebalancing of the neck.
        // Fade all free motion out *before* Listen, including the idle blink.
        const double Rest=From==Wait?1.-U:To==Wait?U:0.;
        const double Breath=Rest*std::sin(1.38*Clock+.25*std::sin(.67*Clock));
        P.Turn[3].Y-=.39*Breath;
        P.Turn[13].Y+=.51*Breath;
        P.Turn[18].X+=Rest*.92*std::sin(.56*Clock);
        P.Turn[18].Z+=Rest*1.7*std::sin(.31*Clock+.51*std::sin(.72*Clock));
        double Phase=std::fmod(Clock+.47*std::sin(.83*Clock)+1.,4.68);
        double Idle=Rest*Ramp(0.,.11,Phase)*(1.-Ramp(.13,.28,Phase));
        double Shut=Ramp(-.12,-.018,T)*(1.-Ramp(.17,.36,T));
        double Lid=Mix(A.Lid,B.Lid),Brow=Mix(A.Brow,B.Brow);
        Lid+=(22.-Lid)*(Idle+Shut);
        Brow+=(1.-Brow)*Shut;
        P.Turn[53].Y=P.Turn[56].Y=Lid;
        P.Turn[54].Y=P.Turn[57].Y=-.36*Lid;
        P.Turn[55].Y=Brow;P.Turn[58].Y=.43*Brow;
    }
};
}
