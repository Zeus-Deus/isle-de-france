// This test uses only public, pre-station state. A passing grazer is not a visit.
#include "Visitors.h"
#include "Garden.h"
#include <cstdio>
#include <fstream>
#include <vector>

using namespace Lemuria;
int main(int argc,char** argv)
{
    if (argc!=4) return 2;
    auto Read=[](const char* File)
    {
        std::ifstream F(File,std::ios::binary);
        return std::vector<unsigned char>((std::istreambuf_iterator<char>(F)),{});
    };
    const auto Bed=Read(argv[1]),Plants=Read(argv[2]),Stone=Read(argv[3]);
    FPilotChart Chart;
    FGarden Garden;
    if (!Chart.Bind(Bed.data(),Bed.size()) || !Chart.BindRocks(Stone.data(),Stone.size()) ||
        !Garden.Load(Plants.data(),Plants.size(),Chart)) return 2;
    FVisitors V;
    int Hold[8]{},Longest=0;
    for (int Frame=0;Frame<60*90;++Frame)
    {
        const auto Last=V.Swarm;
        V.Tick(Chart,1./60.,{}, {-414.,-568.,0.},false);
        for (int I=V.School;I<V.Turtle;++I)
        {
            const auto& S=V.Swarm[I];
            const auto& P=Last[I];
            const double Speed=60.*std::hypot(S.X-P.X,S.Y-P.Y,S.Z-P.Z);
            const double Gap=std::hypot(S.X+419.57,S.Y+572.56,S.Z+3.72);
            int& N=Hold[I-V.School];
            N=(Gap<.055 && S.Pitch>12. && Speed<.032) ? N+1 : 0;
            Longest=std::max(N,Longest);
        }
    }
    std::printf("Longest continuous nose-up station hold: %.3f s (need 1.8 s)\n",Longest/60.);
    return Longest>=108 ? 0 : 1;
}
