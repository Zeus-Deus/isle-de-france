#include "Refuge.h"
#include <cassert>
#include <fstream>
#include <cstdio>
#include <vector>
using namespace Lemuria;

// A working two-door room, not a way through the ocean wall. Either approach
// must support interruption and a dry retreat without walking through a press.
int main(int argc,char** argv)
{
    assert(argc==5);
    using FData=std::vector<unsigned char>;
    auto File=[](const char* Path){std::ifstream F(Path,std::ios::binary);return FData(std::istreambuf_iterator<char>(F),{});};
    const auto Wall=File(argv[1]),Bed=File(argv[2]),Cap=File(argv[3]),Rock=File(argv[4]);
    FPilotChart C;FFetch Waves;FOverhang Map;FSluice Gate;
    assert(C.Bind(Bed.data(),Bed.size()) && C.BindRocks(Rock.data(),Rock.size()));
    assert(Waves.Bind(Cap.data(),Cap.size()) && Map.Bind(Wall.data(),Wall.size()));
    Map.Branch={true,false};
    auto Walk=[&](double X,double Y){return Map.Free(X,Y,1.94,true,Gate);};
    assert(!Walk(102.67,-6.32) && !Walk(103.64,-2.));
#if defined(LEMURIA_MEASURING_STREET)
    Map.Branch.Street=true;
#endif
    assert(Walk(102.67,-6.32) && "the high lane faces a wall");
    assert(!Walk(102.63,-4.40) && "walked through the original abacus");
    assert(!Walk(100.,-2.) && !Walk(102.99,-2.) && !Walk(101.23,5.6));
    assert(!Walk(106.4,-5.3) && !Walk(108.23,-4.) && !Walk(104.7,11.6));
#if defined(LEMURIA_MEASURING_STREET)
    FLaunchHull Hull;const auto B=FWeir::Berth();Hull.X=B.X;Hull.Y=B.Y;
    int Returned=0;
    for(int Rate:{15,24,40,60,90})for(bool Drained:{false,true})
    {
        Map.Branch.LowWater=Drained;
        assert(Walk(102.72,-2.)==Drained);
        double T=0.,H=1./Rate;
        FRefuge Court;Court.Inside=true;Court.Support=1.;Court.Gate.Head=1.;
        Court.Gate.Phase=FSluice::EPhase::Inner;Court.Gate.Downstream=true;Court.Gate.Raise[1]=1.;
        FSwimmer S;S.Active=S.Equipped=true;S.Reserve=.71;S.Z=FWeir::Level+1.94;
        auto Place=[&](double X,double Y){auto P=FWeir::World(X,Y);S.X=P.X;S.Y=P.Y;S.U=S.V=S.Rise=0.;};
        auto Step=[&](double E=0.,double N=0.){
            auto Old=S;
            const auto Sight=Court.Step(S,Map,C,Waves,Hull,T,H,E,N,false,false,true);
            T+=H;assert(std::isfinite(Sight.Yaw+Sight.Pitch));
            auto P=FWeir::Local(S.X,S.Y);
            assert(std::hypot(S.X-Old.X,S.Y-Old.Y)<=H*1.22 && S.Reserve==.71);
            assert(!S.Wet && Court.Inside && Court.Standing() && Walk(P.X,P.Y));
            assert(Map.Sample(P.X,P.Y,true)>4.95 && !Map.Free(P.X,P.Y,1.94,false,Gate));
            assert(S.Clear>=1.60 && Court.Touch<0);
        };
        auto Return=[&](double X,double Y){
            Place(X,Y);Court.Cancel();assert(Court.Guide(S,true,Map.Branch));int Count=0;
            while(Court.Following() && FWeir::Local(S.X,S.Y).X>90. && ++Count<Rate*65)Step();
            const auto P=FWeir::Local(S.X,S.Y);
            if(Count>=Rate*65)std::fprintf(stderr,"Stalled from %.3f,%.3f at %.3f,%.3f\n",X,Y,P.X,P.Y);
            assert(Court.Following() && Count<Rate*65 && P.X<=90. && P.Y>4.58);
            Court.Cancel();++Returned;
        };
        const double Lane=Drained?-2.:-6.32;
        Place(101.41,Lane);
        for(int I=0;I<Rate*4;++I)Step(FWeir::Cos,FWeir::Sin);
        auto Here=FWeir::Local(S.X,S.Y);assert(Here.X>104.55 && std::abs(Here.Y-Lane)<.02);
        assert(Court.Guide(S,true,Map.Branch));Step(.25,.25);assert(!Court.Following());
        Return(Here.X,Here.Y);
        Place(101.41,Lane);assert(Court.Guide(S,false,Map.Branch));
        for(int I=0;I<Rate*17 && Court.Following();++I)Step();
        Here=FWeir::Local(S.X,S.Y);
        assert(!Court.Following() && std::hypot(Here.X-104.75,Here.Y+5.6)<.12);
        assert(!Court.Guide(S,false,Map.Branch));
        for(double X=101.94;X<=108.5;X+=.44)for(double Y=-12;Y<12;Y+=.72)
        {
            if(Walk(X,Y))Return(X,Y);
        }
    }
    assert(Returned>600);std::printf("%d withdrawals, both approaches and player interruptions passed.\n",Returned);
#endif
}
