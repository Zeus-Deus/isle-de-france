#include "Refuge.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace Lemuria;

// A real descent, not a change of scene. The same plan coordinate can be
// reached at two dry elevations. Outside is still under the Indian Ocean.
int main(int argc,char** argv)
{
    assert(argc==5);
    using FData=std::vector<unsigned char>;
    auto File=[](const char* Path){std::ifstream F(Path,std::ios::binary);return FData(std::istreambuf_iterator<char>(F),{});};
    const auto Wall=File(argv[1]),Bed=File(argv[2]),Cap=File(argv[3]),Rock=File(argv[4]);
    FPilotChart C;FFetch Waves;FOverhang Map;FSluice Gate;
    assert(C.Bind(Bed.data(),Bed.size()) && C.BindRocks(Rock.data(),Rock.size()));
    assert(Waves.Bind(Cap.data(),Cap.size()) && Map.Bind(Wall.data(),Wall.size()));
    Map.Branch={true,false,true};
    auto Walk=[&](double X,double Y,double Z){return Map.Free(X,Y,Z,true,Gate);};
    assert(Walk(105.,-2.22,1.94));
    assert(!Walk(108.27,9.02,1.94) && !Walk(105.,-2.22,-1.90));
#ifdef LEMURIA_FREIGHT_STAIR
    Map.Branch.Freight=true;
#endif
    assert(Walk(108.27,9.02,1.94) && "the long walk stops at a wall");
    assert(Walk(105.,-2.22,-1.90) && Walk(105.,-2.22,1.94));
    assert(!Walk(105.,-2.22,-.43) && !Walk(108.16,4.2,.23) && !Walk(109.29,4.,1.94));
    assert(!Walk(105.,6.,-.12) && !Walk(102.67,-6.32,-1.90) && !Walk(109.29,9.02,-1.90));
    assert(!Map.Free(105.,-2.22,1.94,false,Gate) && !Map.Free(105.,-2.22,-1.90,false,Gate));
    Map.Branch.Street=false;assert(!Walk(109.29,9.02,1.94));Map.Branch.Street=true;
    FLaunchHull Hull;const auto B=FWeir::Berth();Hull.X=B.X;Hull.Y=B.Y;
    for(int Rate:{15,24,30,40,60,90,120,165})
    {
        double T=0.,H=1./Rate,Steep=0.;int Reached=0;
        FRefuge Court;Court.Inside=true;Court.Support=1.;Court.Gate.Head=1.;
        Court.Gate.Phase=FSluice::EPhase::Inner;Court.Gate.Downstream=true;Court.Gate.Raise[1]=1.;
        FSwimmer S;S.Active=S.Equipped=true;S.Reserve=.71;S.Z=FWeir::Level+1.94;
        const auto Start=FWeir::World(104.78,4.20);S.X=Start.X;S.Y=Start.Y;
        auto Go=[&](double X,double Y,double Expected)
        {
            int End=0;
            for(int I=0;I<Rate*23;++I)
            {
                auto From=FWeir::Local(S.X,S.Y);const double Old=S.Z;
                const double U=X-From.X,V=Y-From.Y,D=std::hypot(U,V);
                const double Scale=1./std::max(.28,D);
                auto Aim=Court.Step(S,Map,C,Waves,Hull,T,H,(U*FWeir::Cos-V*FWeir::Sin)*Scale,
                                    (V*FWeir::Cos+U*FWeir::Sin)*Scale,false,false,true,true);
                T+=H;auto P=FWeir::Local(S.X,S.Y);const double Z=S.Z-FWeir::Level;
                assert(!Aim.Follow && !Court.Following() && Court.Inside && Court.Standing());
                assert(!S.Wet && S.Reserve==.71 && Court.Pressure(S)==0. && S.Surface<S.Z-.13);
                assert(S.Clear>1.37 && S.Clear<1.88 && Map.Sample(P.X,P.Y,true)>Z+1.);
                assert(Walk(P.X,P.Y,Z) && !Map.Free(P.X,P.Y,Z,false,Gate));
                Steep=std::max(Steep,std::abs(S.Z-Old)*Rate);
                if(D<.018 && std::abs(Z-Expected)<.012 && ++End>Rate/3){++Reached;return;}
            }
            const auto Stop=FWeir::Local(S.X,S.Y);
            std::fprintf(stderr,"Stalled %.3f,%.3f %.3f toward %.3f,%.3f %.3f\n",Stop.X,Stop.Y,S.Z-FWeir::Level,X,Y,Expected);
            assert(false);
        };
        Go(104.78,9.02,1.94);Go(109.29,9.02,1.94);
        Go(109.29,-2.22,-1.90);Go(105.06,-2.22,-1.90);
        Go(105.06,5.75,-1.90);Go(105.06,-8.65,-1.90);
        Go(105.06,-2.22,-1.90);Go(109.29,-2.22,-1.90);
        Go(109.29,9.02,1.94);Go(104.78,9.02,1.94);Go(104.78,4.20,1.94);
        assert(Reached==11 && Steep<.62 && Court.Steps>74.);
        std::printf("%d Hz round trip: %.3f m, peak eye %.4f m/s\n",Rate,Court.Steps,Steep);
    }
}
