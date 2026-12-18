#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
#if __has_include("Apron.h")
#include "Apron.h"
#endif
int main(int argc,char** argv)
{
#if !__has_include("Apron.h")
    (void)argc;(void)argv;std::fputs("no reef attachment reader\n",stderr);return 1;
#else
    using namespace Lemuria;assert(argc==4);
    auto File=[](const char* Path){std::ifstream F(Path,std::ios::binary);assert(F);return std::vector<unsigned char>((std::istreambuf_iterator<char>(F)),{});};
    auto Chart=File(argv[1]),Bed=File(argv[2]),Rock=File(argv[3]);
    FPilotChart C;FGarden G;FApron A;assert(C.Bind(Chart.data(),Chart.size()));
    assert(G.Load(Bed.data(),Bed.size(),C));
    assert(!A.Load(nullptr,0,G) && !A.Load(Bed.data(),Bed.size(),G));
    assert(A.Load(Rock.data(),Rock.size(),G) && A.Count()==490);
    assert(!A.Load(Rock.data(),Rock.size()-1,G) && !A.Count());
    for(int Offset:{0,4,8,12,16,20,24,28,32,36})
    {
        auto Bad=Rock;for(int J=0;J<4;++J)Bad[Offset+J]=255;
        assert(!A.Load(Bad.data(),Bad.size(),G) && !A.Count());
    }
    auto Next=Rock;
    std::memcpy(Next.data()+40,Next.data()+8,32);assert(!A.Load(Next.data(),Next.size(),G));
    float Wrong=1.0f;std::memcpy(Next.data()+36,&Wrong,4);
    std::memcpy(Next.data()+40,Rock.data()+40,32);Wrong=.005f;
    float X;std::memcpy(&X,Next.data()+12,4);X+=Wrong;std::memcpy(Next.data()+12,&X,4);
    assert(!A.Load(Next.data(),Next.size(),G));
    assert(A.Load(Rock.data(),Rock.size(),G));int N[]={140,90,69,18,66,107};
    for(int I=0;I<A.Count();++I)--N[A[I].Kind];
    for(int K:N)assert(K==0);
    std::printf("%d anchored ledges, invalid input and detached relief rejected\n",A.Count());
#endif
}
