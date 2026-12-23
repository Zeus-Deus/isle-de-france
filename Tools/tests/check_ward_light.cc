#include "WorkLight.h"
#include "WardDesk.h"
#include <cassert>
#include <cstdio>

// A wide light to see the backstitch, not a search beam in Oren's eyes.
int main()
{
    using namespace Lemuria;
    for(double Y:{FWardDesk::Y,-4.92})
    {
        double Peak=0.;
        for(int I=0;I<500;++I)
        {
            auto A=FWorkLight::Meter(true,103.1+.005*I,Y,-1.9);
            auto B=FWorkLight::Meter(true,103.105+.005*I,Y,-1.9);
            Peak=std::max(Peak,std::abs(A.Lumens-B.Lumens));
            if(I>439)assert(A.Lumens>=26. && A.Lumens<44. && A.Outer>19. && "search head over the linen");
            assert(A.Lumens>0. && A.Outer<24.);
        }
        assert(Peak<.9);
    }
    assert(FWorkLight::Meter(false,105.4,1.38,-1.9).Lumens==2140.);
    assert(FWorkLight::Meter(true,109.29,1.38,-1.44).Lumens==168.);
    assert(FWorkLight::Meter(true,105.,1.38,1.94).Lumens==168.);
    std::puts("Close inspection for printer and rose thread, isolated from the stair and upper walk.");
}
