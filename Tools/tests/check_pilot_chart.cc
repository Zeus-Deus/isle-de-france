#include <cassert>
#include <cmath>
#include <cstdio>
#include <vector>
#include <fstream>
#if __has_include("PilotChart.h")
#include "PilotChart.h"
#endif
int main(int argc,char** argv)
{
#if !__has_include("PilotChart.h")
    (void)argc;(void)argv;std::fputs("no survey reader: the propeller has no ground\n",stderr);return 1;
#else
    assert(argc==2);std::ifstream File(argv[1],std::ios::binary);
    std::vector<unsigned char> Bytes((std::istreambuf_iterator<char>(File)),{});
    Lemuria::FPilotChart Chart;
    assert(!Chart.Bind(nullptr,0) && !Chart.Bind(Bytes.data(),31));
    assert(!Chart.Bind(Bytes.data(),Bytes.size()-2));
    assert(Chart.Bind(Bytes.data(),Bytes.size()));
    const double Idle=Chart.Depth(45.75,-7.2),Shelf=Chart.Depth(-445.,-761.);
    std::printf("water column: outboard %.3f, cascade %.2f, abyss %.2f m\n",Idle,Shelf,Chart.Depth(-501.,-1043.));
    assert(std::abs(Idle-.7384)<.003 && std::abs(Shelf-164.4573)<.03);
    assert(std::abs(Chart.Depth(-501.,-1043.)-164.684)<.03 && Chart.Depth(-480.,-996.)>190.);
    assert(Chart.Depth(-788.,-1100.)<=0. && Chart.Depth(501.,-77.)<=0. && Chart.Depth(0.,120.)<=0.);
    assert(Chart.Depth(41.8,5.9)<0. && Chart.Depth(0.,0.)<.08 && Chart.Depth(NAN,NAN)<=0.);
    for(int I:{0,6,9,15,20,25,29})
    {
        Bytes[I]^=0x40;assert(!Chart.Bind(Bytes.data(),Bytes.size()));
        assert(Chart.Depth(-445.,-761.)<=0.);Bytes[I]^=0x40;
    }
#endif
}
