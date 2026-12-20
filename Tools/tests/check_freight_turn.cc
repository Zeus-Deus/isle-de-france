#include "Refuge.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace Lemuria;

// A fresh guide from below the floor must reacquire the narrow end of
// the stair before ascending, even under the old pressure register.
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
    using F=FFreightStair;
    int Trips=0;
    for(int Rate:{15,30,60,90})for(bool Drained:{false,true})
    {
        Map.Branch={true,Drained,true,true};
        const double H=1./Rate;
        auto Test=[&](double X,double Y,double Eye,bool Back,bool Rescue=false)
        {
            FRefuge Court;Court.Inside=true;Court.Support=1.;Court.Gate.Head=1.;
            Court.Gate.Phase=FSluice::EPhase::Inner;Court.Gate.Downstream=true;Court.Gate.Raise[1]=1.;
            FSwimmer S;S.Active=S.Equipped=true;const double Gas=Rescue?.21:.73;S.Reserve=Gas;
            const auto Place=FWeir::World(X,Y);S.X=Place.X;S.Y=Place.Y;S.Z=FWeir::Level+Eye;
            assert(Map.Free(X,Y,Eye,true,Court.Gate));
            const auto Guide=[&](){return Court.Guide(S,Back,Map.Branch);};
            if(!Rescue)assert(Guide());
            bool Top=false,Entry=false,Turn=false;double Time=0.;
            for(int I=0;I<Rate*106;++I)
            {
                auto Prior=S;Time+=H;
                const bool Interrupt=!Rescue && (I==Rate || I==Rate*8 || I==Rate*17);
                auto View=Court.Step(S,Map,C,Waves,Hull,Time,H,Interrupt?.18:0.,0.,false,false,true,true);
                assert(Court.TurnCount<=int(sizeof(Court.Turns)/sizeof(Court.Turns[0])) && std::isfinite(View.Yaw+View.Pitch));
                assert(!S.Wet && S.Reserve==Gas && Court.Standing() && Court.Inside && S.Clear>1.36);
                assert(std::abs(S.Z-Prior.Z)<H*.61 && std::hypot(S.X-Prior.X,S.Y-Prior.Y)<H*1.1);
                auto P=FWeir::Local(S.X,S.Y);const double Z=S.Z-FWeir::Level;
                assert(Map.Free(P.X,P.Y,Z,true,Court.Gate));
                if(P.X>108.64 && P.Y>8.)Top=true;
                if(P.X>108.64 && P.Y< -1.4)Turn=true;
                if(P.X>102.2 && P.X<102.9){assert(std::abs(P.Y-(Drained?-2.:-6.32))<.32);Entry=true;}
                if(Interrupt){assert(!Court.Following());assert(Guide());}
                if(Back && P.X<90.)
                {
                    assert(Entry && Court.Following() && P.Y>4.58 && Z>1.8);
                    if(Eye< -1.7 && X<108.5)assert(Turn && Top);
                    ++Trips;return;
                }
                if(!Back && !Court.Following())
                {
                    assert(Top && Turn && Z< -1.80 && std::hypot(P.X-F::Walk,P.Y-F::Toe)<.13);
                    ++Trips;return;
                }
            }
            const auto P=FWeir::Local(S.X,S.Y);
            std::fprintf(stderr,"Stalled %.2f %.2f %.2f from %.2f %.2f %.2f back %d goal %d\n",P.X,P.Y,S.Z-FWeir::Level,X,Y,Eye,Back,Court.Target);
            assert(false && "cannot reacquire the stair");
        };
        Test(105.08,5.75,-1.90,true);Test(105.08,5.75,-1.90,true,true);
        Test(104.75,-5.60,1.94,false);
        for(double X:{103.61,105.57})for(double Y:{-9.90,-3.,-1.,2.,8.,10.20})Test(X,Y,-1.90,true);
        for(double X:{108.88,109.70})for(double Y=-2.91;Y<=9.77;Y+=.57)Test(X,Y,F::WalkEye(X,Y,-1.90),true);
        for(double X=105.67;X<=108.90;X+=.44)
        {
            for(double Y:{-2.70,-1.73})Test(X,Y,-1.90,true);
            if(X>107.5)for(double Y:{8.44,9.60})Test(X,Y,1.94,true);
        }
        std::printf("%d Hz %s: %d cumulative interrupted walks including rescue\n",Rate,Drained?"low":"upper",Trips);
    }
    assert(Trips>600);
}
