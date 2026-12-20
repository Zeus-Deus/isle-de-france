#pragma once
#include <cmath>
#include <algorithm>

namespace Lemuria
{
// In the local deck plane a transfer is an arc around the supporting ankle,
// never a straight interpolation through it. Choose the leading shoe on a
// lateral step. A moving foot can't steal the other foot's turn at rest.
struct FFooting
{
    struct FToe
    {
        double X=0.,Y=0.,Z=16.5,Yaw=0.;
        bool Moving=false;
    } Soles[2];
    struct FStep
    {
        double FromX,FromY,AimX,AimY,FromAngle,Delta,Age,Duration;
    } Step{};
    int Swing=-1,Last=1;
    static constexpr double Degree=.017453292519943295;
    static FToe Rest(double X,double Y,double Yaw,int I)
    {
        const double Side=I?10.1:-10.1;
        return {X-std::sin(Yaw*Degree)*Side,Y+std::cos(Yaw*Degree)*Side,16.5,Yaw};
    }
    void Place(double X,double Y,double Yaw)
    {
        for(int I=0;I<2;++I)Soles[I]=Rest(X,Y,Yaw,I);
        Swing=-1;Last=1;
    }
    // Both the walking step and the turn onto the ladder have a planted
    // centre. Travel around that centre when a straight chord clips it.
    static FToe Around(const FToe& From,const FToe& Aim,const FToe& Stand,double Phase)
    {
        if(Phase<=0.)return From;
        if(Phase>=1.)return Aim;
        const double U=Phase*Phase*(3.-2.*Phase);
        const double A=From.X-Stand.X,B=From.Y-Stand.Y;
        const double C=Aim.X-Stand.X,D=Aim.Y-Stand.Y;
        const double Arc=std::atan2(A*D-B*C,A*C+B*D);
        const double Px=A+(C-A)*U,Py=B+(D-B)*U;
        const double At=std::atan2(B,A)+Arc*U;
        const double Radius=std::max(16.,std::hypot(Px,Py));
        const double K=std::clamp((std::abs(Arc)-1.)*.95,0.,1.);
        const double Direct=std::atan2(Py,Px);
        const double Angle=K>.99999?At:Direct+K*std::remainder(At-Direct,6.283185307179586);
        const double Z=From.Z+(Aim.Z-From.Z)*U+7.5*std::sin(3.141592653589793*U);
        return {Stand.X+Radius*std::cos(Angle),Stand.Y+Radius*std::sin(Angle),Z,
                From.Yaw+U*std::remainder(Aim.Yaw-From.Yaw,360.),true};
    }
    FToe TurnToRail(int Leg,double Phase) const
    {
        const auto End=Rest(-52.,-30.,90.,Leg);
        if(Phase>=1.)return End;
        const double Angle=std::atan2(Soles[0].Y-Soles[1].Y,Soles[0].X-Soles[1].X);
        const int Lead=Angle>0.?0:1;
        const auto Other=Rest(-52.,-30.,90.,1-Leg);
        const double Radius=Lead?-17.:17.;
        const FToe Split={-52.+Radius*std::cos(.5*Angle),-30.+Radius*std::sin(.5*Angle),16.5,90.+.5*Angle/Degree};
        if(Leg!=Lead)return Around(Soles[Leg],End,Split,3.*Phase-1.);
        if(Phase<.5)return Around(Soles[Leg],Split,Soles[1-Leg],3.*Phase);
        return Around(Split,End,Other,3.*Phase-2.);
    }
    int Walk(double X,double Y,double Yaw,double Vx,double Vy,double Dt,bool Deck=true)
    {
        return WalkOn(X,Y,Yaw,Vx,Vy,Dt,Deck,
            [](double& A,double& B,const FToe&,double Rx,double Ry,double Shift){A+=Rx*Shift;B+=Ry*Shift;});
    }
    // Choose a reachable landing before comparing the two possible steps.
    // The target stays fixed throughout the swing, including a mid-step stop.
    template<class Surface>
    int WalkOn(double X,double Y,double Yaw,double Vx,double Vy,double Dt,bool Deck,Surface Plant)
    {
        if(Swing<0)
        {
            double Score=0.;
            for(int I=0;I<2;++I)
            {
                const auto& Boot=Soles[I];const auto& Stand=Soles[1-I];
                const auto Near=Rest(X,Y,Yaw,I);
                const double Gap=std::hypot(Near.X-Boot.X,Near.Y-Boot.Y);
                const double Twist=std::remainder(Yaw-Boot.Yaw,360.);
                if(Gap<9.5 && std::abs(Twist)<28.)continue;
                const double Lead=std::min(.165,14./std::max(1.,std::hypot(Vx,Vy)));
                const double Tx=Deck?std::min(124.,Near.X+Lead*Vx):Near.X+Lead*Vx;
                const double Ty=Deck?std::clamp(Near.Y+Lead*Vy,-60.,Tx>17.?-16.:60.):Near.Y+Lead*Vy;
                const double Side=I?1.:-1.,Rx=-std::sin(Yaw*Degree)*Side,Ry=std::cos(Yaw*Degree)*Side;
                // The next landing has its own side of the supporting shoe.
                const double Clearance=(Tx-Stand.X)*Rx+(Ty-Stand.Y)*Ry;
                const double Adjust=std::max(0.,17.-Clearance);
                double Ax=Tx,Ay=Ty;
                Plant(Ax,Ay,Stand,Rx,Ry,Adjust);
                // A lateral correction in place mustn't steal a full stride
                // from the trailing foot. Keep deliberate pivots possible.
                if(!Deck && std::abs(Twist)<42. &&
                   ((Ax==Boot.X && std::abs(Vx)>35. && std::abs(Vy)<20.) ||
                    (Ay==Boot.Y && std::abs(Vy)>35. && std::abs(Vx)<20.)))continue;
                const double Travel=std::hypot(Ax-Boot.X,Ay-Boot.Y);
                const double Urgency=Gap+.084*std::abs(Twist)+(I!=Last?6.:0.)-Adjust*.83;
                if(Urgency<=Score || (Travel<(Deck?2.:9.5) && std::abs(Twist)<(Deck?12.:28.)))continue;
                Score=Urgency;Swing=I;
                const double Transfer=Travel<18.?.082:Travel<30.?.102:.155;
                const double Duration=Deck?std::clamp(Travel/195.,.178,.32):std::clamp(Travel/324.,Transfer,.224);
                Step={Boot.X,Boot.Y,Ax,Ay,Boot.Yaw,Twist,0.,Duration};
            }
            if(Swing<0)return -1;
        }
        auto& Boot=Soles[Swing];const auto& Stand=Soles[1-Swing];
        Step.Age=std::min(1.,Step.Age+Dt/Step.Duration);
        Boot=Around({Step.FromX,Step.FromY,16.5,Step.FromAngle},
                    {Step.AimX,Step.AimY,16.5,Step.FromAngle+Step.Delta},Stand,Step.Age);
        if(Boot.Moving)return -1;
        Boot.X=Step.AimX;Boot.Y=Step.AimY;Boot.Z=16.5;
        Last=Swing;Swing=-1;return Last;
    }
};
}
