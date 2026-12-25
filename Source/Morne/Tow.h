#pragma once
#include "LaunchHull.h"
#include <algorithm>
#include <cmath>

namespace Lemuria
{
// In metres. A short visibility graph around the gunwales. The result is
// stick input; the ordinary swimmer still solves current, trim and contact.
struct FTow
{
    struct FPoint { double X,Y; };
    struct FStroke { double X,Y;bool Arrived; };
    static constexpr FPoint Port={-.52,-2.01};
    static FPoint Local(const FLaunchHull& H,double East,double North)
    {
        double A=std::cos(H.Yaw),B=std::sin(H.Yaw);
        return {A*(East-H.X)+B*(North-H.Y),A*(North-H.Y)-B*(East-H.X)};
    }
    static bool Free(double X,double Y)
    {
        // Aft of the transom only the narrow outboard occupies the water.
        // Leave the two quarters open; keep a margin around the skeg.
        if(X< -2.23 && std::abs(Y)>.96)return true;
        return X< -2.78 || X>4.1 || Y< -1.60 || Y>1.49;
    }
    // The tapered hull itself, for somebody wading. Port toe room at the
    // ladder is not the same as the outboard's swept volume.
    static bool Beside(double X,double Y)
    {
        if(X< -2.73 || X>4.05 || std::abs(Y)>1.55)return true;
        if(X< -1.99)return std::abs(Y)>.52;
        const double Taper=std::clamp((X-1.16)/2.87,0.,1.);
        return std::abs(Y)>1.21-Taper*Taper*.94 && !(Y<0. && std::abs(X+.52)<.58 && Y> -1.50);
    }
    // How far inside that limit, by the shortest way out. Zero in open water.
    static double Inside(double X,double Y)
    {
        if(Free(X,Y))return 0.;
        double Out=std::min({X+2.78,4.1-X,Y+1.60,1.49-Y});
        if(X< -2.23)Out=std::min(Out,.96-std::abs(Y));
        if(std::abs(Y)>.96)Out=std::min(Out,X+2.23);
        return std::max(0.,Out);
    }
    // Wading follows the tapered hull closer than this box. Somebody who
    // floats off between the two may go anywhere but further in.
    static bool Open(const FLaunchHull& H,double FromX,double FromY,double ToX,double ToY)
    {
        const auto To=Local(H,ToX,ToY);
        if(Free(To.X,To.Y))return true;
        const auto From=Local(H,FromX,FromY);
        const double Was=Inside(From.X,From.Y);
        return Was>0. && Inside(To.X,To.Y)<=Was+1.e-9;
    }
    static bool Clear(FPoint A,FPoint B)
    {
        double T=0.,Out=1.;
        auto Clip=[&](double Start,double Delta,double Low,double High)
        {
            if(std::abs(Delta)<1.e-10)return Start>=Low && Start<=High;
            const double U=(Low-Start)/Delta,V=(High-Start)/Delta;
            T=std::max(T,std::min(U,V));Out=std::min(Out,std::max(U,V));
            return T<=Out;
        };
        return !Clip(A.X,B.X-A.X,-3.04,4.32) || !Clip(A.Y,B.Y-A.Y,-1.79,1.72);
    }
    static FStroke Line(const FLaunchHull& H,double X,double Y,bool Home,double GoalX,double GoalY)
    {
        const FPoint Start=Local(H,X,Y),Goal=Home?Port:Local(H,GoalX,GoalY);
        const FPoint P[]={Start,{-3.51,-2.29},{4.8,-2.29},{4.8,2.25},{-3.51,2.25},Goal};
        const auto Gap=[](FPoint A,FPoint B){return std::hypot(A.X-B.X,A.Y-B.Y);};
        if(Gap(Start,Goal)<(Home?.135:.26))return {0.,0.,true};
        FPoint Aim=Goal;
        if(!Clear(Start,Goal))
        {
            if(Start.X>=-3.04 && Start.X<=4.32 && Start.Y>=-1.79 && Start.Y<=1.72)
            {
                // A manual swimmer can be closer than the turning margin.
                Aim=Start;
                if(Start.Y< -1.60)Aim.Y=-2.2;
                else if(Start.Y>1.49)Aim.Y=2.2;
                else Aim.X=Start.X<0.?-3.6:4.9;
            }
            else
            {
                double Cost[]={1.e6,1.e6,1.e6,1.e6,1.e6,0.};
                // At most two corners for a single convex hull.
                for(int Step=0;Step<2;++Step)
                    for(int I=1;I<=4;++I)for(int J=1;J<=5;++J)
                        if(I!=J && Clear(P[I],P[J]))Cost[I]=std::min(Cost[I],Gap(P[I],P[J])+Cost[J]);
                for(int J=1;J<=4;++J)
                    if(Clear(Start,P[J]) && Cost[J]+Gap(Start,P[J])<Cost[0])
                    {Cost[0]=Cost[J]+Gap(Start,P[J]);Aim=P[J];}
            }
        }
        const double A=std::cos(H.Yaw),B=std::sin(H.Yaw),D=std::max(.64,Gap(Start,Aim));
        const double Ahead=(Aim.X-Start.X)/D,Across=(Aim.Y-Start.Y)/D;
        return {A*Ahead-B*Across,B*Ahead+A*Across,false};
    }
};
}
