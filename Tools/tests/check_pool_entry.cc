#include <cassert>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <vector>
#include "Refuge.h"

// A returning swimmer has just seated the glass. The surface must pass
// across the mask in a controlled dip, not in two near-plane steps.
int main(int argc,char** argv)
{
    using namespace Lemuria;
    assert(argc==5);
    std::ifstream File(argv[1],std::ios::binary);
    const std::vector<unsigned char> Bytes(std::istreambuf_iterator<char>(File),{});
    FOverhang Map;assert(Map.Bind(Bytes.data(),Bytes.size()));
    const FPilotChart Chart;const FFetch Wave;const FLaunchHull Hull;
    double Peak=0.,Longest=0.,Lowest=10.;int Trials=0;
    for(int Rate:{15,24,28,40,60,90,120})for(double Start:{0.,.9,4.2,9.,31.})for(bool Assisted:{true,false})
    {
        const double Dt=1./Rate;
        FRefuge Trip;Trip.Inside=true;
        FSwimmer S;const auto A=FWeir::World(76.,-2.1);
        assert(S.Enter(A.X,A.Y,FWeir::Level+.154,16.,true,FRefuge::Surface(76.,-2.1,Start)));
        if(Assisted)assert(Trip.Guide(S,true));
        double T=Start;
        auto Move=[&](bool Seal,bool Down){Trip.Step(S,Map,Chart,Wave,Hull,T,Dt,0.,0.,Down,false,true,Seal);T+=Dt;};
        for(int I=0;I<Rate/2;++I){Move(true,!Assisted);assert(!S.Wet && S.Z>FWeir::Level+.08);}
        if(!Assisted){Move(false,false);assert(!Trip.Following() && S.Z>FWeir::Level+.11);}
        int Stamp=0;double Cross=0.,Last=S.Surface-S.Z;
        while(T-Start<4.2 && S.Z-FWeir::Level> -1.08)
        {
            Move(false,!Assisted);const double Depth=S.Surface-S.Z;
            if(Depth>-.065 && Last<.065)
            {
                ++Stamp;Peak=std::max(Peak,(Depth-Last)*Rate);
                assert(Depth>Last);Cross+=Dt;
            }
            Last=Depth;
        }
        assert(S.Wet && S.Z-FWeir::Level<=-1.08 && Stamp>0);
        Longest=std::max(Longest,T-Start);Lowest=std::min(Lowest,Cross);++Trials;
    }
    std::printf("%d guided and manual dips, peak relative speed %.3f m/s; shortest crossing %.3f s; longest to depth %.3f s\n",Trials,Peak,Lowest,Longest);
    assert(Peak<.52 && Lowest>.30 && Longest<3.25);
}
