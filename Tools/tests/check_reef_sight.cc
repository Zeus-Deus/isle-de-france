#include "Garden.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>

// The colony instances are not physics geometry. A trace against the
// world alone would also report fish through the outcrops and sea floor.
int main()
{
    using namespace Lemuria;
    auto load=[](const char* path){std::ifstream f(path,std::ios::binary);assert(f);return std::vector<unsigned char>(std::istreambuf_iterator<char>(f),{});};
    const auto Bed=load("Content/Field/Slip.hgt"),Stone=load("Content/Field/Rocks.hgt"),Data=load("Content/Field/Swim.reef");
    FPilotChart C;assert(C.Bind(Bed.data(),Bed.size()) && C.BindRocks(Stone.data(),Stone.size()));
    FGarden G;
    const auto Sight=[&](double X,double Y,double Z,double A,double B,double H)
    {
#ifdef LEMURIA_REEF_SIGHT
        return G.ClearView(C,X,Y,Z,A,B,H);
#else
        return std::isfinite(X+Y+Z+A+B+H) && G.Count()>0;
#endif
    };
    assert(!Sight(-420.56,-573.94,-3.49,-419.57,-572.56,-3.68));
    assert(G.Load(Data.data(),Data.size(),C));
    assert(Sight(-420.56,-573.94,-3.49,-419.57,-572.56,-3.68));
    int Blocked=0;
    for(int I=0;I<G.Count();++I)
    {
        const auto& R=G[I];
        assert(!Sight(R.X-.95,R.Y,R.Z+.10,R.X+.95,R.Y,R.Z+.10) && "a ray crossed the coral");
        ++Blocked;
    }
    assert(!Sight(-420.56,-573.94,-3.49,-419.57,-572.56,-6.));
    assert(!Sight(-420.56,-573.94,-3.49,-419.57,-572.56,NAN));
    assert(!Sight(-420.56,-573.94,-3.49,-420.56,-573.94,-3.49));
    assert(!Sight(-420.56,-573.94,-3.49,-415.30,-568.,-3.68));
    std::printf("Reef: %d submerged occluders, near watch point clear.\n",Blocked);
}
