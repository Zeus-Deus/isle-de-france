#pragma once
#include "PilotChart.h"
#include "Tow.h"
#include <cmath>
#include <queue>
#include <utility>
#include <vector>

namespace Lemuria
{
// The way back to the moored launch for somebody afloat off the beach. She
// lies too shallow to climb from the water, and the straight line there runs
// over coral heads. One field of distances around them, in metres, for as long
// as she stays put. The result is stick input, as with the tow.
struct FHoming
{
    static constexpr double Cell=.25,West=-62.,South=-92.,Room=.68,Shy=.14;
    static constexpr int Nx=672,Ny=356;
    std::vector<float> Far;
    double HullX=0.,HullY=0.,FootX=0.,FootY=0.;

    static bool Open(const FPilotChart& Chart,const FLaunchHull& H,double X,double Y)
    {
        // Room for the shoulders, past a coral head and past her corners alike.
        for(double A:{-Shy,0.,Shy})for(double B:{-Shy,0.,Shy})
        {
            const auto P=FTow::Local(H,X+A,Y+B);
            if(!FTow::Free(P.X,P.Y) || Chart.Depth(X+A,Y+B)<Room)return false;
        }
        return true;
    }
    bool Ready(const FLaunchHull& H) const
    {
        return !Far.empty() && std::hypot(H.X-HullX,H.Y-HullY)<.05;
    }
    static int At(double X,double Y)
    {
        const int I=int(std::floor((X-West)/Cell)),J=int(std::floor((Y-South)/Cell));
        return I<0 || J<0 || I>=Nx || J>=Ny?-1:J*Nx+I;
    }
    static double MidX(int K){return West+(K%Nx+.5)*Cell;}
    static double MidY(int K){return South+(K/Nx+.5)*Cell;}
    void Plan(const FPilotChart& Chart,const FLaunchHull& H)
    {
        HullX=H.X;HullY=H.Y;
        // Where the wader stands to take hold of the ladder.
        const double A=std::cos(H.Yaw),B=std::sin(H.Yaw);
        FootX=H.X-.52*A+1.81*B;FootY=H.Y-.52*B-1.81*A;
        std::vector<char> Water(Nx*Ny);
        for(int K=0;K<Nx*Ny;++K)Water[K]=Open(Chart,H,MidX(K),MidY(K));
        Far.assign(Nx*Ny,1.e6f);
        using FItem=std::pair<float,int>;
        std::priority_queue<FItem,std::vector<FItem>,std::greater<FItem>> Next;
        // Any open water within reach of the foot of the ladder will do.
        for(int K=0;K<Nx*Ny;++K)
        {
            const double D=std::hypot(MidX(K)-FootX,MidY(K)-FootY);
            if(Water[K] && D<1.6){Far[K]=float(D);Next.push({Far[K],K});}
        }
        while(!Next.empty())
        {
            const auto [D,K]=Next.top();Next.pop();
            if(D>Far[K])continue;
            const int I=K%Nx,J=K/Nx;
            for(int V=-1;V<=1;++V)for(int U=-1;U<=1;++U)
            {
                if((!U && !V) || I+U<0 || J+V<0 || I+U>=Nx || J+V>=Ny)continue;
                const int To=K+V*Nx+U;
                if(!Water[To] || (U && V && (!Water[K+U] || !Water[K+V*Nx])))continue;
                const float Cost=D+float(Cell*(U && V?1.41421356:1.));
                if(Cost<Far[To]-1.e-4f){Far[To]=Cost;Next.push({Cost,To});}
            }
        }
    }
    double Left(double X,double Y) const {const int K=At(X,Y);return K<0?1.e6:Far[K];}
    bool Sees(double X,double Y,double ToX,double ToY) const
    {
        const double D=std::hypot(ToX-X,ToY-Y);
        for(double T=0.;T<=D;T+=.12){const int K=At(X+(ToX-X)*T/std::max(D,.01),Y+(ToY-Y)*T/std::max(D,.01));if(K<0 || Far[K]>1.e5f)return false;}
        return true;
    }
    // Close enough to put the feet down and walk the rest.
    bool Near(double X,double Y) const {return std::hypot(X-FootX,Y-FootY)<4.5 && Sees(X,Y,FootX,FootY);}
    FTow::FStroke Toward(double X,double Y) const
    {
        double GoalX=FootX,GoalY=FootY;
        int K=At(X,Y);
        if(K>=0 && Far[K]>1.e5f)
        {
            // Over a head or beside the hull. The nearest open water first.
            double Best=1.e9;int Out=-1;
            for(int V=-24;V<=24;++V)for(int U=-24;U<=24;++U)
            {
                const int To=At(X+U*Cell,Y+V*Cell);
                if(To<0 || Far[To]>1.e5f)continue;
                const double D=std::hypot(MidX(To)-X,MidY(To)-Y);
                if(D+.02*Far[To]<Best){Best=D+.02*Far[To];Out=To;}
            }
            if(Out>=0){GoalX=MidX(Out);GoalY=MidY(Out);}
        }
        else if(K>=0)
        {
            // Down the field, and straight for the furthest step in sight.
            for(int N=0;N<48;++N)
            {
                int Best=K;
                for(int V=-1;V<=1;++V)for(int U=-1;U<=1;++U)
                {
                    const int To=At(MidX(K)+U*Cell,MidY(K)+V*Cell);
                    if(To>=0 && Far[To]<Far[Best])Best=To;
                }
                if(Best==K || (N && !Sees(X,Y,MidX(Best),MidY(Best))))break;
                K=Best;GoalX=MidX(K);GoalY=MidY(K);
            }
        }
        const double D=std::hypot(GoalX-X,GoalY-Y);
        if(std::hypot(FootX-X,FootY-Y)<.3)return {0.,0.,true};
        return {(GoalX-X)/std::max(.3,D),(GoalY-Y)/std::max(.3,D),false};
    }
};
}
