#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
#include "Swimmer.h"
#if __has_include("Inlet.h")
#include "Inlet.h"
#endif

// Do not test a deep dive through a rock. Traverse the shelf, clear it,
// then demonstrate the same breath limit, recovery and walk up the sand.
int main(int argc,char** argv)
{
#if !__has_include("Inlet.h")
    (void)argc;(void)argv;std::fputs("no clearance over the near shelf\n",stderr);return 1;
#else
    using namespace Lemuria;assert(argc==4);
    std::ifstream A(argv[1],std::ios::binary),B(argv[2],std::ios::binary),R(argv[3],std::ios::binary);
    std::vector<unsigned char> bed((std::istreambuf_iterator<char>(A)),{}),cap((std::istreambuf_iterator<char>(B)),{}),stone((std::istreambuf_iterator<char>(R)),{});
    FPilotChart C;FFetch Waves;assert(C.Bind(bed.data(),bed.size())&&Waves.Bind(cap.data(),cap.size())&&C.BindRocks(stone.data(),stone.size()));
    for(int Rate:{15,24,28,60})
    {
        double T=0.,D=1./Rate;FSwimmer S;int Changes=0;double Low=2.,Closest=2.,Drop=2.,Speed=0.;
        assert(S.Enter(0.,-17.35,.49,C.Depth(0.,-17.35),false));
        auto Go=[&](double Duration,double Y,double LowKey,double Rise,bool Own=true)
        {
            for(int I=0;I<std::round(Duration*Rate) && S.Active;++I)
            {
                const auto Old=S;
                S.Step(C,Waves,T,D,0.,Y,LowKey,Rise,Own);T+=D;
                assert(S.Z+C.RadiusDepth(S.X,S.Y)>.309);
                if(!Own)assert(S.X==Old.X && S.Y==Old.Y && S.Z==Old.Z && S.Reserve==Old.Reserve);
                Changes+=Old.Wet!=S.Wet;Speed=std::max(Speed,std::abs(S.Z-Old.Z)*Rate);
                Closest=std::min(Closest,S.Z+C.Depth(S.X,S.Y));
                if(S.Y> -35.)Low=std::min(Low,S.Z);
                else Drop=std::min(Drop,S.Z);
            }
        };
        Go(2.,-1.,0.,0.);Go(6.7,-1.,1.,0.);assert(S.Wet && S.Y< -24.);
        Go(4.,0.,1.,0.);assert(S.Wet && S.Z>-.49 && S.Active && S.Clear>.425);
        Go(2.4,0.,0.,1.);assert(S.Active && !S.Wet);Go(61.,-1.,0.,0.);assert(S.Active && S.Y< -85.);
        Go(3.2,0.,1.,0.);assert(S.Wet && S.Z< -1.1 && S.Reserve<.97);
        Go(7.,0.,1.,0.,false);Go(33.,0.,1.,0.);assert(!S.Wet && S.Recover);
        Go(6.,0.,0.,0.);assert(!S.Recover && !S.Wet);
        Go(110.,1.,0.,0.);assert(!S.Active && C.Sand(S.X,S.Y)<.92 && S.Y> -26.);
        std::printf("%dHz wet crossings %d, max rate %.3f, shallow/deep z %.3f %.3f, nearest %.3f, exit %.2f\n",Rate,Changes,Speed,Low,Drop,Closest,S.Y);
        assert(Changes==4 && Speed<2.1 && Low<-.38 && Drop< -1.1);
    }
#endif
}
