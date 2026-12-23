#include "Quay.h"
#include "Swimmer.h"
#include <cassert>
#include <cstdio>
using namespace Lemuria;

// A landing must be on the physical tread on either side of the light
// slot. Neither the boot nor the pelvis can follow the old pool across town.
int main()
{
    int Runs=0,Late=0,Taps=0,Slip=0,Cross=0,Edges=0;
    double Lag=0.,Low=100.,High=0.,Peak=0.,Lift=0.,Spacing=100.;
    for(int Rate:{15,30,60,90,120})for(bool First:{false,true})for(int Dir:{-1,1})
    for(int Phase:{-17,-9,-3,3,7,17})for(int Face=-180;Face<180;Face+=15)for(int Turn:{-1,0,1})
    {
        FQuay Q;const double H=1./Rate;double S=(First?10722.:10648.)+Phase,A=Face,OldHip=0.,V=0.;
        ++Runs;
        for(int I=0;I<Rate*8;++I)
        {
            const double T=H*I,Target=T<1.6?Dir*94.:T<2.2?0.:T<4.2?-Dir*94.:0.;
            V=FSwimmer::Advance(V,Target,7.6,H);
            if(I)S+=H*V;
            if(T>=.62 && T<3.6)A+=H*Turn*(85.-60.*FSwimmer::Ease(24.,121.,std::abs(V)));
            const double X=S,Y=First?-1260.:-1415.;
            const double Eye=FOverhang::WalkEye(.01*X,.01*Y,-1.90)*100.;
            const auto Old=Q;
            const int Land=Q.Tick(X,Y,A,V,0.,H,Eye);
            const double Hip=Q.SupportHeight(X,Y,A,Eye-71.);
            if(I)Peak=std::max(Peak,std::abs(Hip-OldHip)*Rate);
            OldHip=Hip;
            if(T>7. && (Land>=0 || Q.Gait.Swing>=0))++Late;
            const auto& Step=Q.Gait.Step;
            if(Land>=0 && std::hypot(Step.AimX-Step.FromX,Step.AimY-Step.FromY)<1.9 && std::abs(Step.Delta)<10.)++Taps;
            const auto& L=Q.Boot[0];const auto& R=Q.Boot[1];
            Spacing=std::min(Spacing,std::hypot(R.X-L.X,R.Y-L.Y));
            const auto Side=A*FFooting::Degree;
            if(!L.Moving && !R.Moving && (R.Y-L.Y)*std::cos(Side)<(R.X-L.X)*std::sin(Side))++Cross;
            for(int J=0;J<2;++J)
            {
                const auto& F=Q.Boot[J];const auto& B=Old.Boot[J];
                if(I && !B.Moving && !F.Moving && (B.X!=F.X || B.Y!=F.Y || B.Z!=F.Z))++Slip;
                if(I)Lift=std::max(Lift,std::abs(F.Z-B.Z)*Rate);
                const double Lip=First?10558.:10882.;
                const double Station=(F.X-Lip)*(First?1.:-1.);
                if(!F.Moving && Station>=-17.74 && Station<=36.*(First?8.:14.)+17.74 &&
                   std::abs(std::remainder(Station,36.))<17.74)++Edges;
                const auto Axis=FFooting::Rest(X,Y,A,J);
                const double Reach=std::hypot(F.X-Axis.X,F.Y-Axis.Y,F.Z+10.-Hip);
                assert(std::isfinite(Reach) && F.Z+1.e-6>=Q.Ground(F.X,F.Y));
                Low=std::min(Low,Reach);High=std::max(High,Reach);
                Lag=std::max(Lag,std::hypot(F.X-X,F.Y-Y));
            }
        }
    }
    std::printf("%d reversals: %d late, %d taps, %d slides, %d crossed. Spacing %.3f lag %.3f leg %.3f..%.3f hip %.3f heel %.3f\n",
                Runs,Late,Taps,Slip,Cross,Spacing,Lag,Low,High,Peak,Lift);std::fflush(stdout);
    std::printf("%d planted soles on a nose\n",Edges);std::fflush(stdout);
    assert(!Edges && "the boot overhangs the step on the way up to Glass Row");
    assert(!Late && !Taps && !Slip && !Cross && Spacing>12. && Lag<59.);
    assert(Low>32. && High<82.81 && Peak<165. && Lift<370.);
}