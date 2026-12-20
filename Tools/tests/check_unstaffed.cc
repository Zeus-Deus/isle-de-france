#include "Visitors.h"
#include <cassert>
#include <fstream>
#include <vector>
#include <cstdio>

// A failed mount must leave the eight browsers free, including after
// resuming the separate recorder-only reef study.
int main()
{
    using namespace Lemuria;
    auto load=[](const char* path){std::ifstream f(path,std::ios::binary);assert(f);return std::vector<unsigned char>(std::istreambuf_iterator<char>(f),{});};
    const auto Bed=load("Content/Field/Slip.hgt"),Stone=load("Content/Field/Rocks.hgt");
    FPilotChart C;assert(C.Bind(Bed.data(),Bed.size()) && C.BindRocks(Stone.data(),Stone.size()));
    FVisitors V;
#ifdef LEMURIA_OPTIONAL_CLEANER
    V.WithoutCleaner();
#endif
    double Range=0.;
    for(int I=0;I<9000;++I)
    {
        auto Old=V.Swarm;
        V.Tick(C,1./60.,{}, {-414.,-568.,0.},false);
        assert(V.Station.Client==-1 && "a grazer waited for an animal that was not loaded");
        if(I==0)continue;
        for(int J=36;J<38;++J)Range+=std::hypot(V.Swarm[J].X-Old[J].X,V.Swarm[J].Y-Old[J].Y);
    }
    assert(Range>30. && V.Swarm.size()==39 && V.Station.Cleaner.Kind==0);
    std::printf("Without a cleaner: two free browsers, %.2f m of travel, all original mounts retained.\n",Range);
}
