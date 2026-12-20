#include "Refuge.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace Lemuria;

// Exercise the real path integrator from the dry return. A guide may turn
// or stop at a valve. It may never turn the valve on the player's behalf.
int main(int argc,char** argv)
{
    assert(argc==5);
    using FData=std::vector<unsigned char>;
    auto File=[](const char* Path){std::ifstream F(Path,std::ios::binary);return FData(std::istreambuf_iterator<char>(F),{});};
    const auto Wall=File(argv[1]),Bed=File(argv[2]),Cap=File(argv[3]),Rock=File(argv[4]);
    FPilotChart C;FFetch Waves;FOverhang Map;
    assert(C.Bind(Bed.data(),Bed.size()) && C.BindRocks(Rock.data(),Rock.size()));
    assert(Waves.Bind(Cap.data(),Cap.size()) && Map.Bind(Wall.data(),Wall.size()));
    FLaunchHull Hull;const auto B=FWeir::Berth();Hull.X=B.X;Hull.Y=B.Y;
    for(int Rate:{15,24,40,60,90})for(bool Drained:{false,true})
    {
        double T=0.,H=1./Rate;
        FRefuge Court;Court.Inside=true;Court.Support=1.;Court.Gate.Head=1.;
        Court.Gate.Phase=FSluice::EPhase::Inner;Court.Gate.Downstream=true;Court.Gate.Raise[1]=1.;
        FSwimmer S;S.Active=S.Equipped=true;S.Reserve=.71;S.Z=FWeir::Level+1.94;
        auto Place=[&](double X,double Y){auto P=FWeir::World(X,Y);S.X=P.X;S.Y=P.Y;S.U=S.V=S.Rise=0.;};
        Place(99.95,5.60);Map.Branch={true,Drained};
        auto Guide=[&](bool Back){
#if defined(LEMURIA_BRANCH_LINE)
            return Court.Guide(S,Back,Map.Branch);
#else
            return Court.Guide(S,Back);
#endif
        };
        auto Step=[&](bool Here=true,double East=0.,double North=0.){
            auto Old=S;auto Prev=Court;
            const auto Angle=Court.Step(S,Map,C,Waves,Hull,T,H,East,North,false,false,Here);
            T+=H;assert(std::isfinite(Angle.Yaw+Angle.Pitch));
            assert(std::hypot(S.X-Old.X,S.Y-Old.Y)<=H*1.22 && S.Reserve==.71);
            assert(!S.Wet && Court.Inside && Court.Standing());
            auto P=FWeir::Local(S.X,S.Y);assert(Map.Free(P.X,P.Y,S.Z-FWeir::Level,true,Court.Gate));
            assert(S.Clear>=1.60 && Court.Touch<0);
            if(!Here)assert(S.X==Old.X && S.Y==Old.Y && Court.Target==Prev.Target);
            return Angle;
        };
        auto Inward=[&](double X,double Y,bool Interrupt=false){
            assert(Guide(false) && "the old guide ends at the bars");int Count=0;FRefuge::FSight End;
            while(Court.Following() && ++Count<Rate*32)
            {
                End=Step();
                if(Count==Rate){for(int I=0;I<Rate;++I)Step(false);}
                if(Interrupt && Count==Rate*2){Step(true,.21,-.19);assert(!Court.Following());assert(Guide(false));}
            }
            const auto P=FWeir::Local(S.X,S.Y);
            if(Count>=Rate*32 || std::hypot(X-P.X,Y-P.Y)>.08)
                std::fprintf(stderr,"Stalled at %.3f,%.3f / %.2f,%.2f\n",P.X,P.Y,X,Y);
            assert(!Court.Following() && Count<Rate*32 && std::hypot(X-P.X,Y-P.Y)<.08);
            return End;
        };
        auto G=Inward(98.25,1.20,true);
        assert(std::abs(std::remainder(G.Yaw-FWeir::Heading-157.,360.))<1. && G.Pitch< -29.);
        Inward(98.25,-4.85,true);
        Inward(101.41,Drained?-2.:-6.32);
        assert(!Guide(false));
        auto Return=[&](){
            assert(Guide(true));int Count=0;
            while(Court.Following() && FWeir::Local(S.X,S.Y).X>90. && ++Count<Rate*42)Step();
            const auto P=FWeir::Local(S.X,S.Y);
            if(Count>=Rate*42)std::fprintf(stderr,"Home stalled at %.3f,%.3f\n",P.X,P.Y);
            assert(Court.Following() && Count<Rate*42 && P.X<=90. && P.Y>4.58);
            Court.Cancel();
        };
        Return();
        // Reacquisition anywhere in either transverse passage, including
        // corners on the unlit gallery side. The shortest line can hit soil.
        for(double X=97.8;X<101.83;X+=.37)for(double Y=-6.75;Y<4.58;Y+=.51)
        {
            if(!Map.Branch.Contains(X,Y))continue;
            Place(X,Y);Return();
        }
        std::printf("%d Hz %s walk, interruption and withdrawal passed.\n",Rate,Drained?"low":"high");
    }
}
