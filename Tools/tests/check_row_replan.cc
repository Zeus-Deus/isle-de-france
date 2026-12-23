// Take the return while still walking out of the market's shared aisle.
#include "Refuge.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace Lemuria;

int main(int argc,char** argv)
{
    assert(argc==5);
    using FData=std::vector<unsigned char>;
    auto File=[](const char* Path){std::ifstream F(Path,std::ios::binary);return FData(std::istreambuf_iterator<char>(F),{});};
    const auto Wall=File(argv[1]),Bed=File(argv[2]),Cap=File(argv[3]),Rock=File(argv[4]);
    FPilotChart C;FFetch Waves;FOverhang Map;
    assert(C.Bind(Bed.data(),Bed.size()) && C.BindRocks(Rock.data(),Rock.size()));
    assert(Waves.Bind(Cap.data(),Cap.size()) && Map.Bind(Wall.data(),Wall.size()));
    using W=FWeir;using G=FGlassRow;
    FLaunchHull Hull;Hull.X=W::Berth().X;Hull.Y=W::Berth().Y;
    int Failed=0;
    for(bool Low:{false,true})for(int Rate:{30,60,90,120})for(int Variant:{0,1,2})
    {
        Map.Branch={true,Low,true,true,true};
        FRefuge Court;Court.Inside=true;Court.Support=1.;Court.Gate.Head=1.;
        Court.Gate.Phase=FSluice::EPhase::Inner;Court.Gate.Downstream=true;Court.Gate.Raise[1]=1.;
        FSwimmer S;S.Active=S.Equipped=true;S.Reserve=.71;S.Time=126.;
        const auto Start=W::World(28.18,-12.60);S.X=Start.X;S.Y=Start.Y;S.Z=W::Level+1.94;
        double Time=0.;const double H=1.f/Rate;
        auto At=[&](){return W::Local(S.X,S.Y);};
        auto Step=[&](double North=0.)
        {
            const auto Old=S;
            const auto View=Court.Step(S,Map,C,Waves,Hull,Time,H,-North*W::Sin,North*W::Cos,false,false,true);
            Time+=H;
            assert(Map.Free(At().X,At().Y,S.Z-W::Level,Court.Inside,Court.Gate));
            assert(std::hypot(S.X-Old.X,S.Y-Old.Y)<H*(Court.Standing()?1.08:1.55));
            return View;
        };
        for(int I=0;I<Rate*16/15;++I)Step(1.);
        assert(At().Y<=-11.70 && At().Y> -11.74);
        if(Variant==1)S.Rest(); // identical position, no momentum
        if(Variant==2)Step(1.); // already out of the strip before asking
        assert(Court.Guide(S,true,Map.Branch));
        assert(Court.Mark().X==(Variant==2?G::MarketWest:G::MarketEast));
        int Jam=0,Ticks=0,Changes=0;
        while(At().X<29.10 && Ticks<Rate*30)
        {
            const auto Before=Court.Mark();
            assert(Step().Follow && Court.Following() && Court.Reverse && Court.Standing() && !S.Wet);
            ++Ticks;
            if(At().X>29.03 && At().X<=29.04 && At().Y> -11.70)++Jam;
            if(Before.X!=Court.Mark().X || Before.Y!=Court.Mark().Y)++Changes;
            if(Ticks==1 && !Variant)
            {
                assert(At().Y> -11.70 && S.V*W::Cos-S.U*W::Sin>.5);
                auto Manual=Court;auto Walker=S;
                assert(!Manual.Step(Walker,Map,C,Waves,Hull,Time,H,W::Cos,W::Sin,false,false,true).Follow);
                assert(!Manual.Following());
            }
        }
        std::printf("%d Hz low=%d variant=%d jam=%.3fs exit=%.3fs turns=%d\n",Rate,Low,Variant,double(Jam)/Rate,double(Ticks)/Rate,Changes);
        if(Jam>=Rate || Ticks>=3*Rate || Changes>2)++Failed;
        assert(At().X>=29.10 && Court.Mark().X==G::MarketEast);
        // Never issue a second guide. Follow both flights, the lower door,
        // freight stair, original garden crossing and the pressure leaves.
        bool West=false,East=false,Sill=false,Freight=false,Cross=false;
        for(int I=0;I<Rate*310 && Court.Following();++I)
        {
            assert(Step().Follow);
            const auto A=At();
            if(A.X>106. && A.X<107. && std::abs(A.Y-G::In)<.14)West=true;
            if(West && A.X>106. && A.X<107. && std::abs(A.Y-G::Out)<.14)East=true;
            if(East && A.Y> -10.6 && A.Y< -10.3 && S.Z-W::Level< -1.8)Sill=true;
            if(Sill && A.X>108.85 && A.Y>1.)Freight=true;
            if(Freight && A.X>102.2 && A.X<102.9 && std::abs(A.Y-(Low?FGardenPlan::WetCross:FGardenPlan::DryCross))<.32)Cross=true;
        }
        assert(Cross && Court.Home && !Court.Inside && At().X< -14. && !Court.Gate.Through(0) && !Court.Gate.Through(1));
    }
    if(Failed)std::printf("%d returns missed the counter budget\n",Failed);
    return Failed?1:0;
}
