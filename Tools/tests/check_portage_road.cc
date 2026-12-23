// Carry down and up by hand. No automatic route through the pressure doors.
#include "Refuge.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace Lemuria;

#ifndef LEMURIA_LADEN_FLOOR
int main(){assert(false && "nothing stops an occupied pair of hands going back under water");}
#else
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
    using F=FHandRoad;
    assert(F::Free(105.155,.12,1.94) && F::Free(105.475,-8.86,-1.90));
    assert(!F::Free(105.475,-8.86,1.94) && !F::Free(103.7,-6.32,1.94));
    for(int Rate:{15,30,37,60,101,165})for(bool Drained:{false,true})
    {
        Map.Branch={true,Drained,true,true};
        const double H=float(1./Rate);
        FRefuge Court;Court.Inside=true;Court.Support=1.;Court.Laden=true;Court.Gate.Head=1.;
        Court.Gate.Phase=FSluice::EPhase::Inner;Court.Gate.Downstream=true;Court.Gate.Raise[1]=1.;
        FSwimmer S;S.Active=S.Equipped=true;S.Reserve=.71;
        auto A=FWeir::World(105.155,.12);S.X=A.X;S.Y=A.Y;S.Z=FWeir::Level+1.94;
        auto At=[&](){return FWeir::Local(S.X,S.Y);};
        double Time=0.;
        auto Step=[&](double X,double Y)
        {
            const auto Old=S;
            const auto Eye=Court.Step(S,Map,C,Waves,Hull,Time,H,X*FWeir::Cos-Y*FWeir::Sin,
                                  X*FWeir::Sin+Y*FWeir::Cos,false,false,true,true);
            Time+=H;
            assert(!Eye.Follow && !Court.Following() && Court.Inside && Court.Standing());
            assert(F::Free(At().X,At().Y,S.Z-FWeir::Level));
            assert(Map.Free(At().X,At().Y,S.Z-FWeir::Level,true,Court.Gate));
            assert(!S.Wet && S.Reserve==.71 && std::hypot(S.X-Old.X,S.Y-Old.Y)<=H*.84);
        };
        auto Walk=[&](double X,double Y)
        {
            for(int I=0;I<Rate*31;++I)
            {
                auto P=At();const double DX=X-P.X,DY=Y-P.Y;
                const double D=std::hypot(DX,DY);
                if(D<.012)break;
                Step(DX/std::max(.32,D),DY/std::max(.32,D));
            }
            for(int I=0;I<Rate*2;++I)Step(0.,0.);
            assert(std::hypot(At().X-X,At().Y-Y)<.026);
            for(bool Back:{false,true})assert(!Court.Guide(S,Back,Map.Branch));
        };
        Walk(104.74,.12);Walk(104.74,9.02);Walk(109.29,9.02);
        Walk(109.29,3.8);
        for(int Sign:{-1,1})
        {
            for(int I=0;I<Rate;++I)Step(Sign,0.);
            assert(At().X>109. && At().X<109.56);
            Walk(109.29,3.8);
        }
        Walk(109.29,-2.22);Walk(105.06,-2.22);Walk(105.06,-8.86);Walk(105.475,-8.86);
        assert(std::abs(S.Z-FWeir::Level+1.90)<.01);
        Walk(105.06,-8.86);Walk(105.06,-2.22);Walk(109.29,-2.22);Walk(109.29,9.02);
        Walk(104.74,9.02);Walk(104.74,-6.32);
        for(int I=0;I<Rate*4;++I)Step(-1.,0.);
        assert(At().X>103.92 && At().X<104.2);
        Walk(104.74,-6.32);Walk(104.74,.12);Walk(105.155,.12);
        assert(std::abs(S.Z-FWeir::Level-1.94)<.01 && S.Distance>64.);
        Court.Laden=false;
        assert(Court.Guide(S,true,Map.Branch));
        std::printf("%d Hz, %d: both seats, stair edges, refusal and release, %.3f m\n",Rate,int(Drained),S.Distance);
    }
}
#endif
