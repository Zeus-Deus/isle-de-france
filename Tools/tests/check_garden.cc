#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <vector>
#if __has_include("Garden.h")
#include "Garden.h"
#endif

// Decode the runtime table, not a resampling of the intended planting bed.
int main(int argc,char** argv)
{
#if !__has_include("Garden.h")
    (void)argc;(void)argv;std::fputs("only bare sand under the swimmer; no colony clearance\n",stderr);return 1;
#else
    assert(argc==3);using namespace Lemuria;
    std::ifstream A(argv[1],std::ios::binary),B(argv[2],std::ios::binary);
    std::vector<unsigned char> bed((std::istreambuf_iterator<char>(A)),{}),stock((std::istreambuf_iterator<char>(B)),{});
    FPilotChart C;FGarden G;assert(C.Bind(bed.data(),bed.size()));
    const auto Read=[&](){return G.Load(stock.data(),stock.size(),C);};
    assert(!G.Load(stock.data(),stock.size()-1,C));stock[0]^=1;assert(!Read());stock[0]^=1;
    stock[8]^=0x40;assert(!Read());stock[8]^=0x40;assert(Read());
    assert(G.Count()==1866);int Density[6]={};int Protected=0;double MaxCrown=0.,Jump=0.;
    for(int I=0;I<G.Count();++I)
    {
        const auto& R=G[I];++Density[R.Kind];
        const double Depth=G.Depth(C,R.X,R.Y);
        assert(Depth>=1.55 && Depth<=-R.Z-.20*R.Scale);
        const double Lift=-R.Z-Depth;MaxCrown=std::max(Lift,MaxCrown);
        if(Lift>.26)++Protected;
        for(int J=0;J<30;++J)
        {
            const double X=R.X+std::sin(J*1.41)*J*.1,Y=R.Y+std::cos(J*1.41)*J*.1;
            const double At=G.Depth(C,X,Y),Next=G.Depth(C,X+.007,Y-.007);
            assert(At<=C.Depth(X,Y)+1.e-6);
            if(std::abs(At-Next)>Jump)
            {
                Jump=std::abs(At-Next);
                if(Jump>.06)std::printf("ridge %.4f, %.4f survey %.4f to %.4f contact %.4f to %.4f\n",X,Y,C.Depth(X,Y),C.Depth(X+.007,Y-.007),At,Next);
            }
        }
    }
    const int Want[]={435,526,205,238,448,14};assert(std::equal(Density,Density+6,Want));
    for(auto X:{0.,-50.,-84.,-577.})assert(G.Depth(C,X,-49.)==C.Depth(X,-49.));
    std::printf("%d colonies, %d raised contacts, max lift %.4f m, peak 1 cm step %.4f m\n",G.Count(),Protected,MaxCrown,Jump);
    assert(Protected>1800 && Jump<.08 && MaxCrown<3.);
    stock.back()=255;assert(!Read());assert(!G.Count());
#endif
}
