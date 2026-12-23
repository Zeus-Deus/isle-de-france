// Exit the washhouse through the work door. The room above has the same
// plan coordinates but no door. Keep supporting boots west of the pool.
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
    FLaunchHull Hull;const auto B=FWeir::Berth();Hull.X=B.X;Hull.Y=B.Y;
    FSluice Gate;
    auto Free=[&](double X,double Y,double Eye){return Map.Free(X,Y,Eye,true,Gate);};
    Map.Branch={true,false,true,true};
    assert(Free(104.7,-9.91,-1.90) && !Free(104.7,-10.65,-1.90));
#ifdef LEMURIA_GLASS_ROW
    Map.Branch.Glass=true;
#endif
    assert(Free(104.7,-10.65,-1.90) && "the old washhouse wall still blocks the new cut");
    assert(Free(104.7,-10.65,1.94) && !Free(104.7,-11.12,1.94));
    assert(!Free(104.7,-10.65,-1.73) && !Free(104.7,-10.65,-2.16));
    assert(!Free(104.18,-10.65,-1.90) && !Free(105.22,-10.65,-1.90));
    assert(!Free(106.8,-13.36,-.46) && !Free(106.8,-13.36,1.94));
    assert(!Free(95.,-10.43,1.94) && !Free(97.74,-11.85,-1.45));
    assert(!Free(80.5,-13.13,1.94) && !Free(96.44,-14.92,1.94));
    assert(!Free(98.67,-14.15,1.94) && !Free(33.,-10.91,1.94));
    // Nobody walks through the trader, or squeezes along the wall behind her.
    for(double Y=-10.6;Y<-9.3;Y+=.02)assert(!Free(41.54,Y,1.94));
    assert(Free(40.5,-10.1,1.94) && Free(42.6,-10.1,1.94));
    assert(!Free(33.,-14.65,1.94) && !Free(21.,-11.85,1.94));
    assert(!Free(40.,-11.85,NAN) && !Free(109.69,-13.36,INFINITY));
    assert(!Map.Free(40.,-11.85,1.94,false,Gate));
    for(int Lane:{0,1})
    {
        double Y=Lane?-14.15:-12.60,Sign=Lane?-1.:1.,First=Lane?108.82:105.58,Base=Lane?-2.08:-3.52;
        int Count=Lane?15:9;
        for(int I=0;I<Count;++I)
        {
            double Lip=First+Sign*I*.36,Z=Base+.16*I;
            assert(std::abs(Map.Floor(Lip-.001*Sign,Y)-Z)<1.e-6);
            assert(std::abs(Map.Floor(Lip,Y)-Z-.16)<1.e-6);
            assert(std::abs(Map.Floor(Lip+.18*Sign,Y)-Z-.16)<1.e-6);
            for(int J=-20;J<=20;++J)
            {
                const double X=Lip+.009*J*Sign,Eye=Z+1.62+.16*(.5+.025*J);
                assert(std::abs(Map.WalkEye(X,Y)-Eye)<1.e-6);
                for(double D:{-.12,0.,.12})assert(Free(X,Y+D,Eye));
            }
        }
    }
    struct FPoint {double X,Y;};
    const FPoint Walk[]={ {104.70,-2.22},{104.70,-9.84},{104.70,-12.60},{109.69,-12.60},
        {109.69,-14.15},{101.16,-14.15},{101.16,-11.85},{97.74,-11.85},{97.74,-14.98},
        {97.24,-14.98},{97.74,-14.98},{97.74,-11.85},{81.92,-11.85},{81.92,-14.71},
        {77.09,-14.71},{77.09,-11.85},{61.67,-11.85},{56.,-11.85},{56.,-10.06},
        {46.19,-10.06},{46.19,-11.85},{34.63,-11.85},{34.63,-10.06},
        {28.18,-10.06},{28.18,-11.85},{28.18,-13.84},{56.,-13.84},{56.,-11.85},{23.60,-11.85} };
    for(int Rate:{15,30,37,60,101,165})for(bool Drained:{false,true})
    {
        Map.Branch.LowWater=Drained;
        const double H=float(1./Rate);
        FRefuge Court;Court.Inside=true;Court.Support=1.;Court.Gate.Head=1.;
        Court.Gate.Phase=FSluice::EPhase::Inner;Court.Gate.Downstream=true;Court.Gate.Raise[1]=1.;
        FSwimmer S;S.Active=S.Equipped=true;S.Reserve=.71;
        const auto Start=FWeir::World(105.06,-2.22);S.X=Start.X;S.Y=Start.Y;S.Z=FWeir::Level-1.90;
        double Time=0.;
        auto At=[&](){return FWeir::Local(S.X,S.Y);};
        auto Step=[&](double X,double Y,bool Lower)
        {
            const auto Old=S;
            const auto View=Court.Step(S,Map,C,Waves,Hull,Time,H,X*FWeir::Cos-Y*FWeir::Sin,
                                       X*FWeir::Sin+Y*FWeir::Cos,Lower,false,true,true);
            Time+=H;
            assert(!View.Follow && !Court.Following() && Court.Inside && Court.Standing());
            assert(Free(At().X,At().Y,S.Z-FWeir::Level));
            assert(!Court.Resealing && !S.Wet && S.Reserve==.71 && S.Surface+.072<S.Z && Court.Pressure(S)==0.);
            assert(S.Clear>1.36 && S.Clear<1.88 && std::hypot(S.X-Old.X,S.Y-Old.Y)<=H*1.03);
            assert(std::abs(S.Z-Old.Z)<H*.61 && Court.Support==1.);
            assert(Court.Gate.Through(1) && Court.Gate.Head==1.);
        };
        auto Reach=[&](FPoint Goal)
        {
            for(int I=0;I<Rate*51;++I)
            {
                const double DX=Goal.X-At().X,DY=Goal.Y-At().Y,D=std::hypot(DX,DY);
                if(D<.013)break;
                Step(DX/std::max(.32,D),DY/std::max(.32,D),false);
            }
            for(int I=0;I<Rate*2;++I)Step(0.,0.,I>=Rate);
            if(std::hypot(At().X-Goal.X,At().Y-Goal.Y)>.026)
                std::fprintf(stderr,"%d Hz: stuck at %.5f,%.5f (%.4f) heading for %.3f,%.3f\n",Rate,At().X,At().Y,S.Z-FWeir::Level,Goal.X,Goal.Y);
            assert(std::hypot(At().X-Goal.X,At().Y-Goal.Y)<.026);
            assert(std::abs(S.Clear-1.62)<.005);
        };
        for(const auto& P:Walk)Reach(P);
        for(auto I=std::rbegin(Walk);I!=std::rend(Walk);++I)Reach(*I);
        assert(S.Distance>300. && std::abs(S.Z-FWeir::Level+1.90)<.01);
        std::printf("%d Hz, %d: both stairs, kitchen, court, market, return: %.3f m\n",Rate,int(Drained),S.Distance);
    }
}
