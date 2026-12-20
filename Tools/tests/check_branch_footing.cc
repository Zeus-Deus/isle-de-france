#include "Overhang.h"
#include <cassert>
#include <fstream>
#include <iostream>
#include <vector>

// The drawing in the book is not the collision mesh. Use the shipped scarp
// and follow the real transverse joint under the rock at full eye height.
int main(int argc,char** argv)
{
    using namespace Lemuria;
    assert(argc==2);
    std::ifstream F(argv[1],std::ios::binary);
    std::vector<unsigned char> Bytes(std::istreambuf_iterator<char>(F),{});
    FOverhang Map;FSluice Gate;
    assert(Map.Bind(Bytes.data(),Bytes.size()));
    const auto Walk=[&](double X,double Y){return Map.Free(X,Y,1.94,true,Gate);};
    assert(Walk(99.95,5.6));
    assert(!Walk(100.95,5.28) && "cannot walk through the existing return bars");
    assert(!Walk(107.55,0.) && !Walk(115.35,2.05) && "the old branch emerged through the scarp");
    assert(!Walk(98.25,3.55) && "no model, no branch");
#if __has_include("GardenPlan.h")
    Map.Branch.Available=true;
#endif
    const auto Crossing=[&](double X,double Y,double U,double V)
    {
        for(int I=0;I<=180;++I)
        {
            const double T=I/180.,A=X+(U-X)*T,B=Y+(V-Y)*T;
            assert(Walk(A,B));
            assert(std::abs(Map.Floor(A,B)-.32)<.001 && std::abs(Map.WalkEye(A,B)-1.94)<.001);
            assert(Map.Sample(A,B,true)>5. && !Map.Free(A,B,1.94,false,Gate));
        }
    };
    Crossing(99.95,5.6,98.25,5.6);
    Crossing(98.25,5.6,98.25,-6.32);
    Crossing(98.25,-6.32,101.41,-6.32);
    assert(!Walk(96.8,3.56) && !Walk(99.78,3.56));
    assert(!Walk(97.36,1.43) && !Walk(97.36,-4.62));
    assert(!Walk(100.,1.4) && !Walk(100.,-4.1));
    assert(!Walk(100.,-2.) && !Walk(102.67,-6.27));
#if __has_include("GardenPlan.h")
    Map.Branch.LowWater=true;
#endif
    Crossing(98.25,-2.,101.41,-2.);
    Crossing(101.41,-2.,101.41,-6.32);
    assert(!Walk(100.,-4.) && !Walk(101.45,3.77));
    std::cout<<"Two continuous walks at sole level; no roof break, no walk through a bed or grate.\n";
}