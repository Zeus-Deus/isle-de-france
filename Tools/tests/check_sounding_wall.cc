#include <cassert>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <vector>
#if __has_include("Overhang.h")
#include "Overhang.h"
#endif

// Do not permit a false ceiling, invisible lid on the ocean, side door
// through the rock, or a one-way trap on reversing a partially open lock.
int main(int argc,char** argv)
{
#if !__has_include("Overhang.h")
    (void)argc;(void)argv;std::fputs("no sounding wall\n",stderr);return 1;
#else
    assert(argc==5);using namespace Lemuria;
    std::ifstream A(argv[1],std::ios::binary);
    std::vector<unsigned char> Bytes((std::istreambuf_iterator<char>(A)),{});
    FOverhang Cut;FSluice Gate;
    assert(!Cut.Bind(nullptr,0) && !Cut.Bind(Bytes.data(),Bytes.size()-1));
    for(int I:{0,3,7,9,13,16,22})
    {
        Bytes[I]^=1;assert(!Cut.Bind(Bytes.data(),Bytes.size()));Bytes[I]^=1;
    }
    assert(Cut.Bind(Bytes.data(),Bytes.size()));
    assert(Cut.Sample(-10.,0.,false)<-5. && Cut.Sample(-7.,-1.6,false)<-2.6);
    assert(Cut.Sample(20.,0.,true)>6. && Cut.Sample(87.,-2.,true)>9.);
    for(double X=-16.;X<113.;X+=.081)
    {
        const auto Mark=FWeir::World(X,1.42),Back=FWeir::Local(Mark.X,Mark.Y);
        assert(std::abs(Back.X-X)+std::abs(Back.Y-1.42)<1.e-9);
        assert(Cut.Free(X,0.,11.38,false,Gate));
        if(X> -2. && X<102.)assert(!Cut.Free(X,0.,Cut.Sample(X,0.,true)-.03,false,Gate));
        if(X> -1. && X<54.)assert(!Cut.Free(X,.12,3.,true,Gate) || X<7.5);
    }
    for(double X=-28.;X<9.5;X+=.034)assert(Cut.Free(X,0.,-1.45,X> -3.,Gate));
    assert(!Cut.Free(-10.,0.,-10.,false,Gate));
    assert(!Cut.Free(-3.3,4.,0.,false,Gate));
    for(int J=0;J<2;++J)
    {
        const double X=FSluice::Stop(J);
        assert(Cut.Free(X-1.88,-1.68,-1.45,true,Gate));
        assert(!Cut.Free(X,.05,-1.6,true,Gate));
        assert(Gate.Pull(J,X-1.88,-1.68,-1.45,-26.,-8.,true));
        for(int I=0;I<300;++I)Gate.Step(.04,X-1.88,true);
        assert(Gate.Through(J));
        assert(Cut.Free(X,.05,-1.6,true,Gate));
        assert(!Cut.Free(X,1.34,-1.6,true,Gate));
        assert(!Cut.Free(X,0.,-.43,true,Gate));
    }
    assert(!Cut.Free(38.,0.,-.13,true,Gate));
    assert(!Cut.Free(33.,8.,-1.25,true,Gate));
    assert(!Cut.Free(30.,2.,-1.94,true,Gate));
    assert(!Cut.Free(60.5,0.,-1.45,true,Gate));
    assert(!Cut.Free(70.,0.,-1.45,true,Gate));
    const double Line[][2]={{19.,0.},{56.,0.},{59.,2.7},{63.,2.7},{68.,-2.10},{76.,-2.10}};
    for(int K=1;K<6;++K)for(int I=0;I<=500;++I)
    {
        const double T=I*.002,X=Line[K][0]*T+Line[K-1][0]*(1.-T),Y=Line[K][1]*T+Line[K-1][1]*(1.-T);
        assert(Cut.Free(X,Y,-1.45,true,Gate));
    }
    for(double X=75.;X<100.1;X+=.02)
    {
        const double Y=X<87.9?-2.1:X<88.8?-2.1+(X-87.9)*7.7/.9:5.6;
        assert(Cut.Free(X,Y,Cut.WalkEye(X,Y),true,Gate));
    }
    for(int I=0;I<22;++I)assert(std::abs(Cut.Floor(79.+I*.36+.17,-2.1)+3.20-.16*(I+1))<.001);
    assert(std::abs(Cut.WalkEye(88.,-2.1)-1.94)<.001);
    assert(!Cut.Free(90.35,1.4,1.94,true,Gate));assert(!Cut.Free(101.4,5.6,1.94,true,Gate));
    std::puts("Bound volcanic roof, aperture, isolated street, baffles and 22 risers; test actual swimming and gear separately.");
#endif
}
