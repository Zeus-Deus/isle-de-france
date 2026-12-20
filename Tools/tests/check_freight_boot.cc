#include "Quay.h"
#include <cassert>
#include <cstdio>
using namespace Lemuria;

// A returning visitor may turn round with both feet on the steps. Sample
// the same support solver used by the arms, never a camera-only substitute.
int main()
{
    using F=FFreightStair;
    for(int Rate:{15,24,30,40,60,90,120,165})for(int Dir:{-1,1})
    {
        double Peak=0.,Far=0.,Near=120.,Spacing=100.,OldHip=0.,Speed=0.;int N=0;
        FQuay Q;const double H=1./Rate;
        const auto Step=[&](double X,double Y,double Yaw,double V)
        {
            const double Eye=F::WalkEye(.01*X,.01*Y,-1.90)*100.;
            auto Prior=Q;
#ifdef LEMURIA_FREIGHT_FOOT
            N+=Q.Tick(X,Y,Yaw,0.,V,H,Eye)>=0;
#else
            N+=Q.Tick(X,Y,Yaw,0.,V,H)>=0;
#endif
            double Hip=Q.SupportHeight(X,Y,Yaw,Eye-71.);
            if(Prior.Loaded)Speed=std::max(Speed,std::abs(Hip-OldHip)*Rate);
            OldHip=Hip;
            Spacing=std::min(Spacing,std::hypot(Q.Boot[0].X-Q.Boot[1].X,Q.Boot[0].Y-Q.Boot[1].Y));
            for(int I=0;I<2;++I)
            {
                auto S=Q.Boot[I],Old=Prior.Boot[I];
                double Ground=100.*F::Floor(S.X*.01,S.Y*.01,-1.90);
                assert(S.Z+1.e-6>=Ground && (S.Moving || std::abs(S.Z-Ground)<1.e-6));
                if(Prior.Loaded)
                {
                    if(!S.Moving && !Old.Moving)assert(S.X==Old.X && S.Y==Old.Y && S.Z==Old.Z);
                    Peak=std::max(Peak,std::abs(S.Z-Old.Z)*Rate);
                }
                const auto Axis=FFooting::Rest(X,Y,Yaw,I);
                const double Reach=std::hypot(Axis.X-S.X,Axis.Y-S.Y,Hip-S.Z-10.);
                Far=std::max(Far,Reach);Near=std::min(Near,Reach);
                if(!S.Moving && X>10845. && S.Y>=-80. && S.Y<=782.)
                {
                    const double Lip=765.+36.*std::round((S.Y-765.)/36.);
                    assert(std::abs(S.Y-Lip)>17.74 && "loaded toe on the edge of a dry riser");
                }
            }
        };
        for(int I=0;I<12*Rate;++I)Step(10929.,Dir<0?902.-I*H*94.: -226.+I*H*94.,Dir*90.,Dir*94.);
        for(int I=0;I<2*Rate;++I)Step(10929.,Dir<0?-226.:902.,Dir*90.+90.*I*H,0.);
        if(Dir<0)
        {
            Q=FQuay{};
            for(int I=0;I<5*Rate;++I)Step(10506.,550.-I*H*92.,-90.,-92.);
        }
        std::printf("%d Hz %d: %d steps, peak %.3f, spacing %.3f, reach %.3f..%.3f hip %.3f\n",Rate,Dir,N,Peak,Spacing,Near,Far,Speed);
        assert(Spacing>12. && Peak<370. && N>25 && Far<82.81 && Near>32. && Speed<165.);
    }
}
