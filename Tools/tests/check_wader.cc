#include <cassert>
#include <cstdio>
#include <cmath>
#include "StepBath.h"
#if __has_include("Wader.h")
#include "Wader.h"
#endif
int main()
{
#if !__has_include("Wader.h")
    std::fputs("only the absent sole pushes water at the boarding approach\n",stderr);return 1;
#else
    using L=Lemuria::FWader;
    for(int Rate:{15,24,28,60,120})
    {
        double Peak=0.,Speed=0.,Error=0.;Shore::FStepBath Pool;
        L Prev{};double Dt=1./Rate;
        for(int I=0;I<Rate*7;++I)
        {
            const double T=Dt*I,X=42.-.2*T,Y=-4.-.94*T,Surface=.024*std::sin(T*5.2),Ground=-.72-.11*std::sin(.39*T);
            L F=L::Contact(X,Y,Ground,X,Y,Ground+.10,X,Y-.23,Ground+.48,X,Y-.06,Ground+.90,Surface);
            assert(F.Z<Surface-.32 && F.Z>Surface-.602 && std::abs(F.X-X)<.001);
            const double TrueY=Y-.23+.17*(Surface-Ground-.48)/.42;
            Error=std::max(Error,std::abs(F.Y-TrueY));
            if(I)Speed=std::max(Speed,std::hypot(F.X-Prev.X,F.Y-Prev.Y)/Dt);
            Prev=F;
            using C=Shore::FStepBath::FContact;
            Pool.Recenter(F.X,F.Y);
            Pool.Advance(Dt,C{float(F.X-.14),float(F.Y),float(Surface-F.Z),0.f,-1.f},C{float(F.X+.14),float(F.Y),float(Surface-F.Z),0.f,-1.f});
            Peak=std::max(Peak,double(Pool.Peak));
        }
        assert(Error<.001 && Speed<1.4 && Peak>.00095 && Peak<.061 && Pool.Clamps==0 && Pool.Ticks>500);
        std::printf("%d Hz wader column max drift %.4f, travel %.3f, peak %.4f m, %d ticks\n",Rate,Error,Speed,Peak,Pool.Ticks);
    }
    auto Old=L::Contact(2.,-3.,-.04,2.,-3.,.06,2.,-3.23,.44,2.,-3.06,.86,.011);
    assert(Old.X==2. && Old.Y==-3. && Old.Z==-.04);
    auto Dry=L::Contact(2.,-3.,1.,2.,-3.,1.1,2.,-3.23,1.48,2.,-3.06,1.90,.05);
    assert(Dry.X==2. && Dry.Y==-3. && Dry.Z==1.);
    for(double T=0.;T<.91;T+=.001)
    {
        auto A=L::Contact(0.,0.,0.,0.,0.,.10,0.,-.23,.48,0.,-.06,.9,T);
        auto B=L::Contact(0.,0.,0.,0.,0.,.10,0.,-.23,.48,0.,-.06,.9,T+.001);
        assert(std::abs(A.Y-B.Y)<.003 && std::abs(A.Z-B.Z)<.003);
    }
#endif
}
