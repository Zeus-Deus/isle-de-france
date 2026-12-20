#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include "Weir.h"
#if __has_include("WorkLight.h")
#include "WorkLight.h"
#endif

// A wide light metered for a long pool must not point the same intensity
// at the pale hardware half a metre from the lens. Test both approaches.
int main()
{
#if !__has_include("WorkLight.h")
    std::puts("no change in the working beam between street and hardware");return 1;
#else
    using Lemuria::FWorkLight;
    auto Cd=[](FWorkLight L){return L.Lumens/(6.283185307179586*(1.-std::cos(.017453292519943295*L.Outer)));};
    auto Open=FWorkLight::Meter(false,35.,.8,-1.45);
    assert(Open.Lumens==2140. && Open.Outer==6. && Open.Rake==0.);
    auto Street=FWorkLight::Meter(true,35.,.8,-1.45);
    assert(Cd(Street)>1100. && Cd(Street)<1800. && Street.Outer>=13. && Street.Rake>4.);
    for(int I=0;I<2;++I)
    {
        auto At=FWorkLight::Meter(true,9.12+10.*I,-1.65,-1.45);
        assert(At.Lumens>60. && At.Outer>16. && At.Outer<18.);
        assert(Cd(At)>200. && Cd(At)<280. && Cd(At)<.21*Cd(Street));
        assert(FWorkLight::Meter(true,9.12+10.*I,1.30,-1.45).Lumens>At.Lumens*2.);
        const auto Branch=FWorkLight::Meter(true,98.25,I?-4.85:1.20,1.94);
        assert(Cd(Branch)<280. && Cd(Branch)>200. && Branch.Outer>16.);
        assert(Cd(FWorkLight::Meter(true,98.25,-2.,1.94))>720.);
    }
    double Flux=0.,Cone=0.,Angle=0.;
    for(double Y:{-2.,-1.65,-.2,0.,.8,2.1,5.6})
    {
        auto Last=Open;
        for(int I=-400;I<10400;++I)
        {
            double X=.01*I;auto Next=FWorkLight::Meter(X>=-3.,X,Y,-1.45);
            Flux=std::max(Flux,std::abs(Next.Lumens-Last.Lumens)*125.);
            Cone=std::max(Cone,std::abs(Next.Outer-Last.Outer)*125.);
            Angle=std::max(Angle,std::abs(Next.Rake-Last.Rake)*125.);
            assert(Next.Lumens>60 && Next.Lumens<=2140. && Next.Outer>=6. && Next.Outer<=18.);
            if(X>8.5)assert(Cd(Next)>200. && Cd(Next)<1800.);
            Last=Next;
        }
    }
    std::printf("At 1.25 m/s, peak change (lm, cone, rake)/s: %.2f %.2f %.2f\n",Flux,Cone,Angle);
    assert(Flux<850. && Cone<4. && Angle<4.);
#endif
}
