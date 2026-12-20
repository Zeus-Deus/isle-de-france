#include "Refuge.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace Lemuria;

// Interrupt a descent with actual strokes, then let the swimmer coast to
// the stone. Both lines must start in clear space, even at a closed end.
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
    using G=FGardenPlan;
    struct FWalk
    {
        FRefuge Court;FSwimmer S;double Time=0.;
        FWeir::FPoint At() const {return FWeir::Local(S.X,S.Y);}
        double Eye() const {return S.Z-FWeir::Level;}
    };
    int Trips=0;
    for(int Rate:{15,30,37,60,101})for(bool Drained:{false,true})
    {
        Map.Branch={true,Drained,true,true};
        const double H=float(1./Rate);
        FWalk Start;
        const auto P=FWeir::World(G::Axis,G::DoorY);
        Start.S.Active=Start.S.Equipped=true;Start.S.Reserve=.71;
        Start.S.X=P.X;Start.S.Y=P.Y;Start.S.Z=FWeir::Level+1.94;
        Start.Court.Inside=Start.Court.AtReturn=true;Start.Court.Support=1.;
        auto& Gate=Start.Court.Gate;Gate.Head=1.;Gate.Phase=FSluice::EPhase::Inner;Gate.Downstream=true;Gate.Raise[1]=1.;
        auto Step=[&](FWalk& W,double X=0.,double Y=0.)
        {
            const auto Old=W.S;
            W.Court.Step(W.S,Map,C,Waves,Hull,W.Time,H,X*FWeir::Cos-Y*FWeir::Sin,
                         X*FWeir::Sin+Y*FWeir::Cos,false,false,true,true);
            W.Time+=H;
            const auto A=W.At();
            assert(Map.Free(A.X,A.Y,W.Eye(),true,W.Court.Gate));
            assert(W.Court.Inside && W.Court.Standing() && !W.S.Wet && W.S.Reserve==.71);
            assert(std::hypot(W.S.X-Old.X,W.S.Y-Old.Y)<H*1.08 && std::abs(W.S.Z-Old.Z)<H*.63);
        };
        auto Walk=[&](FWalk& W,int Seconds,double X=0.,double Y=0.)
        {
            for(int I=0;I<Seconds*Rate;++I)Step(W,X,Y);
            assert(!W.Court.Following());
        };
        auto Rejoin=[&](FWalk Stop,bool ToRegister=false)
        {
            Walk(Stop,6);
            for(bool Back:{false,true})
            {
                FWalk W=Stop;
                assert(W.Court.Guide(W.S,Back,Map.Branch));
                const auto M=W.Court.Mark();
                for(double X:{-.01,.01})for(double Y:{-.01,.01})
                    assert(Map.Free(M.X+X,M.Y+Y,M.Z,true,W.Court.Gate));
                for(int I=0;I<Rate*85 && W.Court.Following() && W.At().X>94.;++I)Step(W);
                const auto A=W.At();
                if(Back)assert(A.X<=94. && A.Y>4.58 && W.Eye()>1.82);
                else
                {
                    assert(!W.Court.Following());
                    if(ToRegister)assert(std::hypot(A.X-G::Walk,A.Y-G::Register)<.15 && W.Eye()>1.82);
                    else assert(std::hypot(A.X-F::Walk,A.Y-F::Toe)<.15 && W.Eye()< -1.8);
                }
                ++Trips;
            }
        };
        for(int J=0;J<4;++J)
        {
            assert(Start.Court.Guide(Start.S,false,Map.Branch));
            for(int I=0;I<Rate*35 && Start.Court.Following();++I)Step(Start);
            assert(!Start.Court.Following());
        }
        assert(std::hypot(Start.At().X-G::Walk,Start.At().Y-G::Register)<.15);
        FWalk Down=Start;
        assert(Down.Court.Guide(Down.S,false,Map.Branch));
        for(int I=0;I<Rate*40 && Down.At().X<108.;++I)Step(Down);
        assert(Down.At().X>=108. && Down.At().Y>8.43);
        const FWalk Top=Down;
        while(Down.At().Y>3. && Down.Time<Top.Time+20.)Step(Down);
        assert(Down.At().Y<=3. && Down.At().X>108.86);
        const FWalk Flight=Down;
        while(Down.At().X>107. && Down.Time<Flight.Time+20.)Step(Down);
        assert(Down.At().X<=107. && Down.Eye()< -1.8);
        const FWalk Turn=Down;
        for(int I=0;I<Rate*12 && Down.Court.Following();++I)Step(Down);
        assert(!Down.Court.Following());
        for(double Side:{-1.,1.})
        {
            FWalk W=Flight;Walk(W,2,Side,0.);Rejoin(W);
            W=Flight;Walk(W,10,0.,Side);Rejoin(W);
            W=Top;Walk(W,2,0.,Side);Rejoin(W);
            W=Turn;Walk(W,2,0.,Side);Rejoin(W);
            W=Down;Walk(W,9,0.,1.);Walk(W,2);Walk(W,2,Side,0.);Rejoin(W);
            W=Down;Walk(W,16,0.,Side);Rejoin(W);
            W=Start;Walk(W,20,0.,Side);Walk(W,4,1.,0.);Rejoin(W,Side<0.);
            Walk(W,4,0.,-Side);Rejoin(W,Side<0.);
        }
    }
    std::printf("%d dry rejoins from stair, turn and aisle walls.\n",Trips);
}
