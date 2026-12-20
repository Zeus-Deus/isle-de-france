#include "WorkLight.h"
#include <cassert>
#include <cmath>
#include <cstdio>
int main()
{
    using L=Lemuria::FWorkLight;
    for(double Y:{-4.,-1.43})
    {
        double Peak=0.;
        for(int I=0;I<900;++I)
        {
            auto A=L::Meter(true,101.+.005*I,Y,1.94);
            auto B=L::Meter(true,101.005+.005*I,Y,1.94);
            assert(A.Lumens>=26. && A.Lumens<=168. && A.Outer<24.);
            Peak=std::max(Peak,std::abs(A.Lumens-B.Lumens));
            if(I>720)assert(A.Lumens<44. && A.Outer>19. && "search head over the print");
        }
        assert(Peak<.9);
    }
    // At 5.72 the beam is already inside the older return's falloff.
    auto Return=L::Meter(true,105.,5.72,1.94);assert(std::abs(Return.Lumens-131.508743)<.00001);
    auto Away=L::Meter(true,105.,10.48,1.94);assert(Away.Lumens==168.);
    auto Sea=L::Meter(false,105.,-4.,1.94);assert(Sea.Lumens==2140.);
    std::puts("Close inspection light at both sheets; street, gate and open sea still independent.");
}
