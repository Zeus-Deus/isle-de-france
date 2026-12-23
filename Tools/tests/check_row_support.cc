// An upper-hall stride can reach over the lower door even with the row sealed.
#include "Quay.h"
#include "Refuge.h"
#include "Boarding.h"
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
    using W=FWeir;
    FLaunchHull Hull;Hull.X=W::Berth().X;Hull.Y=W::Berth().Y;
    constexpr double H=1.f/60;
    int Bad=0;
    for(bool Open:{false,true})for(bool Low:{false,true})
    {
        Map.Branch={true,Low,true,true,Open};
        FRefuge Court;Court.Inside=true;Court.Support=1.;Court.Gate.Head=1.;
        Court.Gate.Phase=FSluice::EPhase::Inner;Court.Gate.Downstream=true;Court.Gate.Raise[1]=1.;
        FSwimmer S;S.Active=S.Equipped=true;S.Reserve=.71;S.Time=126.;
        const auto Start=W::World(99.95,5.60);S.X=Start.X;S.Y=Start.Y;S.Z=W::Level+1.94;
        FQuay Q;double Time=0.,Face=24.,Look=24.;
        auto Step=[&](double Side=0.)
        {
            const auto View=Court.Step(S,Map,C,Waves,Hull,Time,H,-Side*W::Sin,Side*W::Cos,false,false,true,true);
            Time+=H;
            if(View.Follow)Look+=H*std::clamp(std::remainder(View.Yaw-W::Heading-Look,360.)*4.4,-61.,61.);
            const double Limit=85.-60.*FBoarding::Ease(.24,1.21,std::hypot(S.U,S.V));
            Face+=H*std::clamp(std::remainder(Look-Face,360.)*4.8,-Limit,Limit);
            const auto A=W::Local(S.X,S.Y);
            assert(Map.Free(A.X,A.Y,S.Z-W::Level,true,Court.Gate) && A.Y>=FGardenPlan::SouthEnd);
            assert(Court.Standing() && Court.Inside && !S.Wet && std::abs(S.Z-W::Level-1.94)<1.e-6);
            Q.Tick(100.*A.X,100.*A.Y,Face,100.*(S.U*W::Cos+S.V*W::Sin),100.*(S.V*W::Cos-S.U*W::Sin),H,100.*(S.Z-W::Level));
            return A;
        };
        for(int Leg=0;Leg<4;++Leg)
        {
            assert(Court.Guide(S,false,Map.Branch));
            for(int I=0;I<1800 && Court.Following();++I)Step();
            assert(!Court.Following());
        }
        Look=0.;for(int I=0;I<240;++I)Step();
        double Peak=0.,Lowest=200.;int Extended=0,Errors=0;
        for(int I=0;I<600;++I)
        {
            const auto A=Step(I<420?-1.:0.);
            const double X=100.*A.X,Y=100.*A.Y,Hip=Q.SupportHeight(X,Y,Face,100.*(S.Z-W::Level)-71.);
            assert(std::abs(S.Ground-W::Level-.32)<1.e-6);
            Lowest=std::min(Lowest,Hip);
            bool Broken=!(Hip>=32.);
            if(Q.Gait.Swing>=0 && Q.Gait.Step.AimY< -1100.)
            {
                ++Extended;
                if(std::abs(Q.Ground(Q.Gait.Step.AimX,Q.Gait.Step.AimY)-32.)>1.e-6)Broken=true;
            }
            for(int Leg=0;Leg<2;++Leg)
            {
                const auto& Boot=Q.Boot[Leg];
                if(!(Boot.Z>=31.999))Broken=true;
                if(Boot.Moving)continue;
                const auto Axis=FFooting::Rest(X,Y,Face,Leg);
                const double Reach=std::hypot(Axis.X-Boot.X,Axis.Y-Boot.Y,Hip-Boot.Z-10.);
                Peak=std::max(Peak,Reach);
                if(!(Reach<=82.81 && std::abs(Boot.Z-32.)<1.e-6))Broken=true;
            }
            Errors+=Broken;
        }
        assert(Low || Extended>0);
        assert(std::abs(W::Local(S.X,S.Y).Y-FGardenPlan::SouthEnd)<.005);
        std::printf("open=%d low=%d extended=%d peak span=%.3f cm minimum hip=%.3f cm invalid frames=%d\n",
                    Open,Low,Extended,Peak,Lowest,Errors);
        Bad+=Errors;
        // Supporting a sole does not make the wall a door. The same plan
        // sample is on the washhouse floor for the lower traveller.
        for(double Y:{-11.01,-11.12,-11.30})
        {
            const double X=FGlassRow::Door;
            assert(!Map.Free(X,Y,1.94,true,Court.Gate) && Map.Free(X,Y,-1.90,true,Court.Gate)==Open);
            assert(std::abs(Map.Floor(X,Y,-1.90)+3.52)<1.e-6 && std::abs(Map.WalkEye(X,Y,-1.90)+1.90)<1.e-6);
            if(std::abs(Map.Floor(X,Y,1.94)-.32)>1.e-6 || std::abs(Map.WalkEye(X,Y,1.94)-1.94)>1.e-6)++Bad;
        }
    }
    if(Bad)std::puts("Upper stride took support from the storey below");
    return Bad?1:0;
}
