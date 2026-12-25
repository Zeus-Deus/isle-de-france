#include "Overhang.h"
#include "Refuge.h"
#include "Places.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <iterator>
#include <vector>
using namespace Lemuria;

// Every city stop on the test map must be somewhere a visitor can stand.
// usage: check_places Tongue.cave
int main(int argc,char** argv)
{
    assert(argc==2);
    std::ifstream F(argv[1],std::ios::binary);
    const std::vector<unsigned char> Wall(std::istreambuf_iterator<char>(F),{});
    FOverhang Map;assert(Map.Bind(Wall.data(),Wall.size()));
    Map.Branch.Available=Map.Branch.Street=Map.Branch.Freight=Map.Branch.Glass=true;
    FSluice Gate;Gate.Phase=FSluice::EPhase::Inner;Gate.Raise[1]=1.;Gate.Head=1.;Gate.Downstream=true;
    int Bad=0;
    for(const auto& P:Places)
    {
        if(P.Kind!=FPlace::City)continue;
        const double Eye=FOverhang::WalkEye(P.X,P.Y,P.Eye);
        const bool Free=Map.Free(P.X,P.Y,Eye,true,Gate);
        std::printf("%-22s eye %.2f floor %.2f %s\n",P.Name,Eye,FOverhang::Floor(P.X,P.Y,Eye),Free?"clear":"BLOCKED");
        Bad+=!Free;
    }
    assert(!Bad);
}
