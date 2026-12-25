#include "Running.h"
#include <cassert>
#include <cstdio>
using namespace Lemuria;

// A loaded shoe must not slide, a leg must not be asked to stretch, and the
// feet must take turns at any speed and frame rate, including a change of pace.
int main()
{
    // Above the ankle of a flat shoe, with the hips lowered for a run.
    constexpr double Hip=73.,Leg=82.8;
    for(double Rate:{15.,30.,60.,120.})for(double Speed:{260.,330.,420.,520.})for(bool Change:{false,true})
    {
        FRunning R;R.Start(0,Speed);
        double X=0.,Slide=0.,Stretch=0.,Jump=0.,Low=1.e6,T=0.;
        double World[2]={};bool Was[2]={};FRunning::FBoot Old[2]={R.Boot(0),R.Boot(1)};
        int Landings=0,Last=-1,Twice=0,Both=0;
        while(T<12.)
        {
            const double Dt=1./Rate,V=Change?Speed*(1.+.25*std::sin(T*1.7)):Speed;
            X+=V*Dt;T+=Dt;
            const int Land=R.Step(V*Dt,V,Dt);
            if(Land>=0){++Landings;if(Land==Last)++Twice;Last=Land;}
            int Down=0;
            for(int I=0;I<2;++I)
            {
                const auto B=R.Boot(I);
                Down+=B.Down;
                const double Here=X+B.Along;
                if(B.Down && Was[I] && Land!=I)Slide=std::max(Slide,std::abs(Here-World[I]));
                World[I]=Here;Was[I]=B.Down;
                // Heel up over the toe brings the ankle up with it.
                const double Ankle=B.Lift+15.*std::sin(std::clamp(B.Heel,0.,60.)*.017453292519943295);
                Stretch=std::max(Stretch,std::hypot(B.Along,Hip-Ankle));
                Low=std::min(Low,B.Lift);
                if(Rate>=60.)Jump=std::max(Jump,std::abs(B.Along-Old[I].Along)*Rate/V);
                Old[I]=B;
            }
            if(Down==2)++Both;
        }
        std::printf("%3.0f Hz %3.0f cm/s%s: %.2f steps/s, slide %.3f, leg %.1f, foot speed x%.1f, twice %d, both down %d\n",
                    Rate,Speed,Change?" varying":"",Landings/T,Slide,Stretch,Jump,Twice,Both);
        assert(Slide<.6 && Stretch<Leg && Low>=0. && !Twice && !Both);
        assert(Landings/T>2.2 && Landings/T<3.7 && Jump<4.);
    }
    // Round a tree, from a walk's stance: the loaded shoe still holds.
    for(double Rate:{30.,60.})for(double Radius:{350.,700.})
    {
        FSprint R;double X=0.,Y=0.,A=0.,Slide=0.,Far=0.;
        R.Start(-14.,-10.,12.,10.,1.,0.,300.);
        for(int I=0;I<Rate*8;++I)
        {
            const double Dt=1./Rate,V=460.;
            const auto Old=R;
            A+=V*Dt/Radius;X+=std::cos(A)*V*Dt;Y+=std::sin(A)*V*Dt;
            const int Land=R.Step(X,Y,std::cos(A),std::sin(A),-std::sin(A),std::cos(A),V*Dt,V,Dt);
            for(int J=0;J<2;++J)
            {
                const auto& F=R.Foot[J];
                if(F.Down && Old.Foot[J].Down && Land!=J)Slide=std::max(Slide,std::hypot(F.X-Old.Foot[J].X,F.Y-Old.Foot[J].Y));
                if(F.Down && I>Rate)Far=std::max(Far,std::hypot(F.X-X,F.Y-Y));
            }
        }
        std::printf("turn of %.0f cm at %.0f Hz: slide %.3f, farthest loaded shoe %.1f\n",Radius,Rate,Slide,Far);
        assert(Slide<.6 && Far<56.);
    }
}
