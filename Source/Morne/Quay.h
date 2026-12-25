#pragma once
#include "Footing.h"
#include "Running.h"
#include "Overhang.h"
#define LEMURIA_QUAY_SUPPORT 1
#define LEMURIA_FREIGHT_FOOT 1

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
    double Eye=194.;
    double Ground(double X,double Y) const {return FOverhang::Floor(.01*X,.01*Y,.01*Eye)*100.;}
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
    // Both turns run east-west. The flat market is at the same X as the
    // original water steps, so select a flight from both plan coordinates.
    static bool Pool(double X,double Y){return Y> -900. && X>=7900. && X<8692.;}
    static double Nosing(double X,double Y)
    {
        if(Y>=-1180. || Y< -1494.)return 0.;
        if(Y> -1336.)return X>=10522. && X<10882.?10558.:0.;
        return X>=10342. && X<10918.?10882.:0.;
    }
    static double Land(double X,double Y=-210.)
    {
        // A step begun from a nosing will have to rise an entire course
        // in a few millimetres. Seat the unloaded shoe on the tread.
        const double Start=Pool(X,Y)?7900.:Nosing(X,Y);
        if(!Start)return X;
        const double Lip=Start+36.*std::floor((X-Start)/36.);
        // The turning toe sweeps a 17.745 cm radius. A few centimetres
        // either side of the centre are enough to strike a stone riser.
        return Lip+18.;
    }
    static double Across(double X,double Y)
    {
        if(!FFreightStair::Flight(.01*X) || Y< -81. || Y>783.)return Y;
        return 765.+36.*std::floor((Y-765.)/36.)+18.;
    }
    // Each side of the stair backs onto a different floor. The shoe
    // envelope (including the turning toe) must stay inside the cheeks.
    static constexpr double LeftEdge=10866.,RightEdge=10987.;
    static void Seat(double& X,double& Y,const FFooting::FToe& Stand,double Rx,double Ry,double Shift=0.)
    {
        const bool Bend=Nosing(X,Y)!=0.;
        const bool Along=Pool(X,Y) || Bend;
        const bool Flight=FFreightStair::Flight(.01*X) && Y>=-81. && Y<=783.;
        if(!Along && !Flight)
        {
            X=Land(X+Rx*Shift,Y+Ry*Shift);Y=Across(X,Y+Ry*Shift);return;
        }
        auto& Rise=Along?X:Y;
        auto& Width=Along?Y:X;
        const double R=Along?Stand.X:Stand.Y,W=Along?Stand.Y:Stand.X;
        const double Side=Along?Rx:Ry,AcrossStep=Along?Ry:Rx;
        if(Flight)Width=std::clamp(Width,LeftEdge,RightEdge);
        const double Mid=Y> -1336.?-1260.:-1415.;
        if(Bend)Width=std::clamp(Width,Mid-39.,Mid+39.);
        const double Nominal=Along?Land(X,Y):Across(X,Y);
        double Best=1.e6,Landing=Nominal,Out=Width;
        // Choose the closest viable tread and spend only the width needed
        // to keep a turn on the correct side of the loaded boot. Penalise
        // reaching beyond half a going: we may need to turn back mid-step.
        for(int I=-2;I<=2;++I)
        {
            const double Try=Nominal+36.*I,Delta=Try-R;
            if(std::abs(Delta)>72.)continue;
            const double Margin=16.+1.35*std::clamp((std::abs(Delta)-22.)/14.,0.,1.);
            const double Need=Margin-Delta*Side-(Width-W)*AcrossStep;
            if(Need>0. && std::abs(AcrossStep)<.38)continue;
            const double AcrossBy=Need>0.?Need/AcrossStep:0.;
            const double Miss=std::hypot(Try-Rise,AcrossBy)+std::max(0.,std::abs(Try-Rise)-21.);
            if(Flight && (Width+AcrossBy<LeftEdge || Width+AcrossBy>RightEdge))continue;
            if(Bend && std::abs(Width+AcrossBy-Mid)>39.)continue;
            if(Miss>=Best)continue;
            Best=Miss;Landing=Try;Out=Width+AcrossBy;
        }
        Rise=Landing;Width=Out;
    }
    double LastX=0.,LastY=0.,Angle=0.;
    double Heel[2]={};
    // A run lends its shoes to the walk, which takes over from where they are.
    void Run(const FSprint& Way,double X,double Y,double Yaw,double Dt,double EyeHeight)
    {
        Eye=EyeHeight;LastX=X;LastY=Y;Angle=Yaw;
        Gait.Swing=-1;
        for(int I=0;I<2;++I)
        {
            const auto& F=Way.Foot[I];
            Boot[I]={F.X,F.Y,Ground(F.X,F.Y)+F.Lift,Yaw,!F.Down};
            Gait.Soles[I]={F.X,F.Y,16.5,Yaw,false};Heel[I]=F.Heel;
        }
        const double Want=FOverhang::WalkEye(.01*X,.01*Y,.01*Eye)*100.-76.+2.*Way.Gait.Bounce();
        Ceiling=LastCeiling=std::clamp(Want,LastCeiling-Dt*144.,LastCeiling+Dt*102.);
    }
    int Tick(double X,double Y,double Yaw,double U,double V,double Dt,double EyeHeight=194.)
    {
        // A step doesn't end on a frame boundary. Sample the swept hip
        // at the same cadence as the rest of the swimmer's movement.
        const int N=Loaded?std::clamp(int(std::ceil(Dt*120.)),1,24):1;
        int Result=-1;
        const double Turn=std::remainder(Yaw-Angle,360.);
        for(int I=1;I<=N;++I)
        {
            const double T=double(I)/N;
            const int Fall=Advance(LastX+(X-LastX)*T,LastY+(Y-LastY)*T,Angle+Turn*T,U,V,Dt/N,EyeHeight);
            if(Fall>=0)Result=Fall;
        }
        LastX=X;LastY=Y;Angle=Yaw;
        return Result;
    }
    int Advance(double X,double Y,double Yaw,double U,double V,double Dt,double EyeHeight)
    {
        Eye=EyeHeight;
        const bool First=!Loaded;
        if(!Loaded)
        {
            Gait.Place(X,Y,Yaw);Loaded=true;
            auto& Left=Gait.Soles[0];auto& Right=Gait.Soles[1];
            const double Rx=-std::sin(Yaw*FFooting::Degree),Ry=std::cos(Yaw*FFooting::Degree);
            // Seat the trailing boot first. A cross-step may already
            // straddle a riser when we take weight out of the water.
            const bool LeadingLeft=U*Rx+V*Ry<0.;
            auto& Trail=LeadingLeft?Right:Left;
            auto& LeadFoot=LeadingLeft?Left:Right;
            Trail.X=Land(Trail.X,Trail.Y);Trail.Y=Across(Trail.X,Trail.Y);
            Seat(LeadFoot.X,LeadFoot.Y,Trail,LeadingLeft?-Rx:Rx,LeadingLeft?-Ry:Ry);
        }
        // A shoulder can be pushing against a wall while the body
        // descends. Don't spend the next stride walking into that wall.
        if(FFreightStair::Flight(.01*X) && Y> -135. && Y<837.)
            U=std::clamp(U,(10886.-X)/.165,(10972.-X)/.165);
        const bool Bend=Nosing(X,Y)!=0.;
        if(Bend)
        {
            const double Mid=Y> -1336.?-1260.:-1415.;
            V=std::clamp(V,(Mid-14.-Y)/.165,(Mid+14.-Y)/.165);
        }
        const double Lead=std::abs(U)>1. && ((X<8675. && Y> -900.) || Bend)?.093:0.;
        const double Forward=std::abs(V)>1. && FFreightStair::Flight(X*.01) && Y> -98. && Y<800.?.093:0.;
        const int Contact=Gait.WalkOn(X+U*Lead,Y+V*Forward,Yaw,U,V,Dt,false,Seat);
        for(int I=0;I<2;++I)
        {
            auto& Foot=Boot[I];Foot=Gait.Soles[I];
            if(FFreightStair::Flight(.01*X) && Y> -135. && Y<837.)
                Foot.X=std::clamp(Foot.X,LeftEdge,RightEdge);
            Foot.Z=Ground(Foot.X,Foot.Y);
            if(!Foot.Moving)continue;
            const auto& S=Gait.Step;
            const double From=Ground(S.FromX,S.FromY),To=Ground(S.AimX,S.AimY);
            // Clear the next lip before travelling over it, and stay up
            // until the heel has cleared a riser on the way back out.
            const double U0=S.Age*S.Age*(3.-2.*S.Age);
            const double Rise=std::abs(From-To);
            const double Roll=std::min(1.,std::hypot(S.AimX-S.FromX,S.AimY-S.FromY)/19.);
            const double Lift=(Rise>0.?5.1+.079*Rise:1.6+3.5*Roll)*std::sin(S.Age*3.141592653589793);
            const double Headroom=std::clamp((S.Age-(To>From?0.:.40))/.60,0.,1.);
            const double Transfer=From==To?U0:Headroom;
            Foot.Z=std::max(Foot.Z,From+(To-From)*Transfer+Lift);
        }
        // Let the pelvis follow the new foothold rather than snapping
        // up at the speed of the unloaded heel. On the way down flex
        // before the landing: reach the next step as the heel arrives.
        Ceiling=1.e6;
        const double Want=FOverhang::WalkEye(.01*X,.01*Y,.01*Eye)*100.-71.;
        // The eye floats above the bottom of the pool; the boots don't.
        // Reserve knee flex on the slope, fading to nothing at each turn.
        if(X>=7900. && X<=8692. && Y> -900.)
        {
            const double Stair=-320.+91.+16.*((X-7900.)/36.+.5);
            Ceiling=std::min(Want,Stair)-6.6*std::clamp(std::min((X-7900.)/53.,(8692.-X)/53.),0.,1.);
        }
        if(FFreightStair::Flight(.01*X) && Y> -98. && Y<800.)
            Ceiling=Want-6.6*std::clamp(std::min((Y+98.)/53.,(800.-Y)/53.),0.,1.);
        if(Bend)
        {
            const bool Outward=Y> -1336.;
            const double Feet=Outward?X-10522.:10918.-X;
            const double Head=Outward?10882.-X:X-10342.;
            Ceiling=Want-6.6*std::clamp(std::min(Feet,Head)/53.,0.,1.);
        }
        if(Gait.Swing>=0)
        {
            const auto& S=Gait.Step;
            const double Left=S.Duration*(1.-S.Age);
            const auto Axis=FFooting::Rest(X+U*Left*.52,Y+V*Left*.52,Yaw,Gait.Swing);
            const double DX=S.AimX-Axis.X,DY=S.AimY-Axis.Y;
            const double Bound=Ground(S.AimX,S.AimY)+10.+std::sqrt(std::max(0.,82.74*82.74-DX*DX-DY*DY));
            // A stop changes the projected landing immediately, but it
            // shouldn't jerk the pelvis. The real reach still wins below.
            Ceiling=std::min(Ceiling,std::max(LastCeiling-Dt*144.,Bound+Left*95.));
        }
        const double Height=SupportHeight(X,Y,Yaw,Want);
        Ceiling=First?Height:std::min(Height,LastCeiling+Dt*102.);
        LastCeiling=Ceiling;
        return Contact;
    }
};
}
