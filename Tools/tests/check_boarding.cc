#include <cassert>
#include <cmath>
#include <cstdio>
#if __has_include("Boarding.h")
#include "Boarding.h"
#endif
int main(int argc,char**)
{
#if !__has_include("Boarding.h")
    (void)argc;std::fputs("no supported sequence from the seabed across the gunwale\n",stderr);return 1;
#else
    using B=Lemuria::FBoarding;
    for(double Depth:{62.,75.,86.})
    {
        double Reach=0.,Speed=0.,Knee=0.,Space=1.e5;int Rungs=0;bool Catch=false;
        auto Last=B::At(0.,-Depth);
        assert(Last.Foot[0].Z==-Depth && Last.Foot[1].Z==-Depth && !Last.Hold && Last.Load==0.);
        for(int i=1;i<=B::Steps*120;++i)
        {
            double T=i/120.;const auto P=B::At(T,-Depth);
            assert(!P.Foot[0].Moving || !P.Foot[1].Moving);
            if(argc>1 && Depth==75.)std::printf("p %.5f %.5f %.5f %.5f %.5f %.5f %.5f %.5f %.5f %.5f %.5f %d %.6f %.6f %.6f\n",T,P.Y,P.Z,P.HipY,P.HipZ,P.EyeY,P.EyeZ,P.Foot[0].Y,P.Foot[0].Z,P.Foot[1].Y,P.Foot[1].Z,P.Hold,std::sin(B::Splay(T)),std::cos(B::Splay(T)),B::Lean(T));
            for(int j:{0,1})
            {
                const auto F=P.Foot[j],Old=Last.Foot[j];
                if(!F.Moving && !Old.Moving)assert(std::hypot(F.Z-Old.Z,F.Y-Old.Y)<.001);
                if(!F.Moving && F.Y<-117. && F.Y>-135.)for(int n=0;n<5;++n)
                    if(std::abs(F.Z+40.9-24.*n)<.001)Rungs|=1<<n;
                const double Span=std::hypot(F.Y-P.HipY,F.Z+10.-P.HipZ);
                Knee=std::max(Knee,Span);Space=std::min(Space,Span);
                if(P.Hold){Catch=true;Reach=std::max(Reach,std::hypot(std::hypot(P.HipY+106.+j,P.HipZ+48.-99.263),11.2));}
            }
            Speed=std::max(Speed,std::hypot(P.EyeY-Last.EyeY,P.EyeZ-Last.EyeZ)*120./B::Period);
            Last=P;
        }
        std::printf("board %.0f cm: rungs %d, arm %.2f legs %.2f..%.2f cm peak eye %.2f cm/s\n",Depth,Rungs,Reach,Space,Knee,Speed);
        assert(Catch && Rungs==31 && Reach<59.8 && Knee<83. && Space>29. && Speed<216.);
        assert(!Last.Hold && Last.Load==1. && Last.Foot[0].Z==16.5 && Last.Foot[1].Z==16.5 && std::abs(Last.Y+30.)<.01);
    }
    assert(B::Inside(-52.,-30.) && B::Inside(-8.5,29.2) && B::Inside(118.,-42.2));
    assert(!B::Inside(-52.,-82.) && !B::Inside(73.,29.) && !B::Inside(174.,-39.) && !B::Inside(-80.,60.));
#endif
}
