#include "ContactDial.h"
#include "Refuge.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace Lemuria;

// The laundry approaches the back of the grate within listening range.
// A quiet upward look there is not a reading from the return.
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
    Map.Branch={true,false,true,true};
    constexpr double X=101.237129409,Y=6.278723439,Z=1.601378187;
    for(int Rate:{30,60,90,120})
    {
        const double H=float(1./Rate);
        FRefuge Court;Court.Inside=Court.AtReturn=true;Court.Support=1.;Court.Gate.Head=1.;
        Court.Gate.Phase=FSluice::EPhase::Inner;Court.Gate.Downstream=true;Court.Gate.Raise[1]=1.;
        FSwimmer S;S.Active=S.Equipped=true;S.Reserve=.71;S.Z=FWeir::Level+1.94;
        const auto Start=FWeir::World(FGardenPlan::Axis,FGardenPlan::DoorY);S.X=Start.X;S.Y=Start.Y;
        double Time=0.;
        auto Step=[&](double East=0.,double North=0.)
        {
            Court.Step(S,Map,C,Waves,Hull,Time,H,East*FWeir::Cos-North*FWeir::Sin,
                       East*FWeir::Sin+North*FWeir::Cos,false,false,true,true);
            Time+=H;
            const auto A=FWeir::Local(S.X,S.Y);
            assert(Map.Free(A.X,A.Y,S.Z-FWeir::Level,true,Court.Gate));
            assert(Court.Standing() && !S.Wet && S.Surface+.072<S.Z && !Court.Resealing);
            return A;
        };
        for(int J=0;J<5;++J)
        {
            assert(Court.Guide(S,false,Map.Branch));
            for(int I=0;I<Rate*60 && Court.Following();++I)Step();
            assert(!Court.Following());
        }
        for(int I=0;I<3*Rate;++I)Step();
        for(int I=0;I<9*Rate;++I)Step(0.,1.);
        for(int I=0;I<2*Rate;++I)Step();
        for(int I=0;I<std::lround(1.53*Rate);++I)Step(-1.,0.);
        for(int I=0;I<3*Rate;++I)Step();
        FContactDial Meter;
        for(int I=0;I<2*Rate;++I)
        {
            const auto A=Step();
            assert(FFreightStair::Below(A.X,S.Z-FWeir::Level) && S.Effort<.12 && !Court.Following());
            // Facing west with full support and no bow. The ray crosses the
            // west backing below the slab despite the nearly perfect aim.
            const double Eye=A.X-.10,Height=S.Z-FWeir::Level+.0093*S.Effort*std::sin(Court.Steps*2.*3.141592653589793/.45);
            const double DX=X-Eye,DY=Y-A.Y,DZ=Z-Height,Pitch=55./FRefuge::Degrees;
            const double Dot=(-DX*std::cos(Pitch)+DZ*std::sin(Pitch))/std::hypot(DX,DY,DZ);
            const double K=(103.04-Eye)/DX;
            assert(K>0. && K<1. && Height+K*DZ<-.515 && Height+K*DZ> -3.79);
            assert(std::hypot(DX,DY)<2.3 && Dot>.99);
            assert(!Meter.Settle(H,Eye,A.Y,Dot,true,true));
        }
        assert(!Meter.Heard && Meter.Quiet==0.);
        // Look along the face normal at the outer edge of the front range.
        const double Angle=19./FRefuge::Degrees;
        auto Look=[&](double Range)
        {
            return Meter.Settle(H,X-Range*std::cos(Angle),Y-Range*std::sin(Angle),1.,true,true);
        };
        int Calls=0;
        for(int I=0;I<Rate;++I)assert(!Look(2.301));
        for(int I=0;I<Rate;++I)if(Look(2.299))++Calls;
        assert(Calls==1 && Meter.Heard);
        assert(!Look(4.99) && Meter.Heard);
        assert(!Look(5.01) && !Meter.Heard);
        for(int I=0;I<Rate;++I)if(Look(1.4))++Calls;
        assert(Calls==2 && Meter.Heard);
        std::printf("%d Hz: silent below, one answer per approach above.\n",Rate);
    }
}
