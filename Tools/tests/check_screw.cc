#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include "LaunchHull.h"
using namespace Lemuria;
int main()
{
#ifndef MORNE_LAUNCH_HELM
    std::fputs("launch has no motor, inertia or tiller\n",stderr);
    return 1;
#else
    auto Flat=[](double,double,double){return 0.;};
    for(int Rate:{15,20,24,28,40,60,90,120,165})
    {
        double Dt=1./Rate;
        FLaunchHull H;H.Yaw=H.X=H.Y=0.;H.Rider=1.;H.AtX=-.085;H.AtY=.292;
        for(int i=0;i<Rate*17;++i)
        {
            H.Drive(Dt,1.,0.,0.,0.);H.Float(Flat,i*Dt,Dt);
            assert(std::abs(H.Pitch)<.129 && std::abs(H.Roll)<.089 && std::abs(H.Z)<.16);
        }
        assert(H.Surge>8.3 && H.Surge<11.2 && H.X>103. && std::abs(H.Y)<.02);
        assert(H.Pitch>.012 && H.Z>.014 && H.Revs>3500);
        const double cruise=H.Surge,trim=H.Pitch,height=H.Z;
        auto Reverse=H;auto Drift=H;auto Left=H;auto Right=H;
        for(int i=0;i<Rate*9;++i)
        {
            Drift.Drive(Dt,0.,0.,0.,.26);
            Reverse.Drive(Dt,-1.,0.,0.,0.);
            for(FLaunchHull* K:{&Left,&Right})
            {
                K->Drive(Dt,.82,K==&Left?-1.:1.,0.,0.);K->Float(Flat,i*Dt,Dt);
                assert(std::abs(K->YawRate)<.67 && std::abs(K->Pitch)<.148 && std::abs(K->Roll)<.134);
            }
            if(i==Rate/2)assert(Drift.Surge>5. && Drift.X>H.X+2.);
        }
        std::printf("%3d Hz: forward %.2f/s, %.3f m/%.2f deg trim, drift %.2f, reverse %.2f, turn %.1f deg %.2f/s\n",Rate,cruise,height,trim*57.29578,Drift.X-H.X,Reverse.Surge,Left.Yaw*57.29578,Left.Surge);
        assert(Drift.Surge<.65 && Drift.Y>1.8 && Drift.Y<2.8);
        assert(Reverse.Surge<-.75 && Reverse.Surge>-3.1);
        assert(Left.Yaw<-1.8 && Left.Yaw>-4.7 && std::abs(Left.Yaw+Right.Yaw)<.002);
        assert(Left.Surge>.45*cruise && Left.Surge<.91*cruise && Left.Y<-9.);
        assert(Drift.Revs<1150 && Drift.X>H.X+9.);
    }
#endif
}
