#include <cassert>
#include <array>
#include <cmath>
#include <cstdio>
#include <algorithm>
#if __has_include("Footing.h")
#include "Footing.h"
#endif
int main()
{
#if !__has_include("Footing.h")
    std::fputs("no supported side-step across the travelling sole\n",stderr);return 1;
#else
    using Footing=Lemuria::FFooting;
    for(int Rate:{15,24,28,30,60,120})
    {
        double Closest=100.,Peak=0.,Lag=0.,Slip=0.;int Steps=0;
        for(int Trial=0;Trial<7;++Trial)
        {
            Footing Feet;Feet.Place(-52.,-30.,90.);
            double X=-52.,Y=-30.,Yaw=90.;
            auto Advance=[&](double A,double B,double Want,double Rest)
            {
                const int N=std::max(1,int(std::ceil(std::hypot(A-X,B-Y)*Rate/84.)));
                const double U=(A-X)/N,V=(B-Y)/N;
                for(int I=0;I<N+int(Rest*Rate);++I)
                {
                    const double Dx=I<N?U:0.,Dy=I<N?V:0.;
                    X+=Dx;Y+=Dy;Yaw+=std::clamp(std::remainder(Want-Yaw,360.),-147./Rate,147./Rate);
                    auto Old=Feet;
                    Steps+=Feet.Walk(X,Y,Yaw,Dx*Rate,Dy*Rate,1./Rate)>=0;
                    auto& L=Feet.Soles[0];auto& R=Feet.Soles[1];
                    assert(!L.Moving || !R.Moving);
                    Closest=std::min(Closest,std::hypot(L.X-R.X,L.Y-R.Y));
                    for(int J=0;J<2;++J)
                    {
                        auto& S=Feet.Soles[J];auto& Before=Old.Soles[J];
                        const double D=std::hypot(S.X-Before.X,S.Y-Before.Y,S.Z-Before.Z);
                        if(!S.Moving && !Before.Moving)Slip=std::max(Slip,D);
                        Peak=std::max(Peak,D*Rate);Lag=std::max(Lag,std::hypot(S.X-X,S.Y-Y));
                        assert(std::abs(S.Y)<72. && S.Z>=16.49 && S.Z<28.);
                    }
                }
            };
            const double Look=Trial==0?0.:(Trial-3)*60.;
            Advance(116.,-39.,Look,1.3);Advance(116.,-39.,0.,.9);
            Advance(-8.5,-33.,0.,0.);Advance(-8.5,29.2,0.,.71);
            Advance(-8.5,29.2,Look,.62);Advance(-21.,-12.,-90.,.0);Advance(-52.,-30.,-90.,2.);
        }
        std::printf("%d Hz %d plants; gap %.4f, speed %.3f, trailing %.2f, slip %.3f\n",Rate,Steps,Closest,Peak,Lag,Slip);
        assert(Closest>=15.1 && Peak<415. && Lag<56. && Slip<.0001 && Steps>94);
    }
#endif
}
