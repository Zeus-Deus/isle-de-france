#pragma once
#include "Footing.h"
#include "Overhang.h"
#define LEMURIA_QUAY_SUPPORT 1

namespace Lemuria
{
// Footing works in cm. Preserve its planted turn and the arc round the
// other shoe; the stone nosings add a vertical constraint during transfer.
struct FQuay
{
    FFooting Gait;
    FFooting::FToe Boot[2];
    bool Loaded=false;
    double Ceiling=0.,LastCeiling=0.;
    static double Floor(double X,double Y){return FOverhang::Floor(.01*X,.01*Y)*100.;}
    double SupportHeight(double X,double Y,double Yaw,double Wanted) const
    {
        // Take the lower of the two leg reach envelopes. An ankle planted
        // one step behind the hip is farther away than the advancing one.
        for(int I=0;I<2;++I)
        {
            const auto Axis=FFooting::Rest(X,Y,Yaw,I);
            const auto& Toe=Boot[I];
            const double DX=Toe.X-Axis.X,DY=Toe.Y-Axis.Y;
            Wanted=std::min(Wanted,Toe.Z+10.+std::sqrt(std::max(0.,82.74*82.74-DX*DX-DY*DY)));
        }
        return std::min(Wanted,Ceiling);
    }
    static double Land(double X)
    {
        // A step begun from a nosing will have to rise an entire course
        // in a few millimetres. Seat the unloaded shoe on the tread.
        if(X<7900. || X>=8692.)return X;
        const double Lip=7900.+36.*std::floor((X-7900.)/36.);
        // The turning toe sweeps a 17.745 cm radius. A few centimetres
        // either side of the centre are enough to strike a stone riser.
        return Lip+18.;
    }
    int Tick(double X,double Y,double Yaw,double U,double V,double Dt)
    {
        const bool First=!Loaded;
        if(!Loaded)
        {
            Gait.Place(X,Y,Yaw);Loaded=true;
            for(auto& Sole:Gait.Soles)Sole.X=Land(Sole.X);
        }
        const double Lead=std::abs(U)>1. && X<8675.?.093:0.;
        const int Contact=Gait.Walk(X+U*Lead,Y,Yaw,U,V,Dt,false);
        if(Gait.Swing>=0)
        {
            auto& S=Gait.Step;
            S.AimX=Land(S.AimX);
            const auto I=Gait.Swing;
            Gait.Soles[I]=FFooting::Around({S.FromX,S.FromY,16.5,S.FromAngle},
                {S.AimX,S.AimY,16.5,S.FromAngle+S.Delta},Gait.Soles[1-I],S.Age);
        }
        for(int I=0;I<2;++I)
        {
            auto& Foot=Boot[I];Foot=Gait.Soles[I];
            Foot.Z=Floor(Foot.X,Foot.Y);
            if(!Foot.Moving)continue;
            const auto& S=Gait.Step;
            const double From=Floor(S.FromX,S.FromY),To=Floor(S.AimX,S.AimY);
            // Clear the next lip before travelling over it, and stay up
            // until the heel has cleared a riser on the way back out.
            const double U0=S.Age*S.Age*(3.-2.*S.Age);
            const double Lift=(5.1+.079*std::abs(From-To))*std::sin(S.Age*3.141592653589793);
            const double Headroom=std::clamp((S.Age-(To>From?0.:.40))/.60,0.,1.);
            const double Transfer=From==To?U0:Headroom;
            Foot.Z=std::max(Foot.Z,From+(To-From)*Transfer+Lift);
        }
        // Let the pelvis follow the new foothold rather than snapping
        // up at the speed of the unloaded heel. On the way down flex
        // before the landing: reach the next step as the heel arrives.
        Ceiling=1.e6;
        const double Want=FOverhang::WalkEye(.01*X,.01*Y)*100.-71.;
        if(Gait.Swing>=0)
        {
            const auto& S=Gait.Step;
            const double Left=S.Duration*(1.-S.Age);
            const auto Axis=FFooting::Rest(X+U*Left,Y+V*Left,Yaw,Gait.Swing);
            const double DX=S.AimX-Axis.X,DY=S.AimY-Axis.Y;
            const double Bound=Floor(S.AimX,S.AimY)+10.+std::sqrt(std::max(0.,82.74*82.74-DX*DX-DY*DY));
            // The quickest transfer lasts .17 s. Allow a full 16 cm rise
            // plus horizontal reach before the new sole takes weight.
            Ceiling=std::min(Ceiling,Bound+Left*116.);
        }
        const double Bend=SupportHeight(X,Y,Yaw,Want);
        Ceiling=First?Bend:std::min(Bend,LastCeiling+Dt*102.);
        LastCeiling=Ceiling;
        return Contact;
    }
};
}
