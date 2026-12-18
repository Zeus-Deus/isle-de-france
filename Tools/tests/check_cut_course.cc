#include "Crew.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>

// Do not steer a crossing past the known soundings in a single action.
// A second bearing, *from* the cut, carries the same wheel to the float.
int main(int argc,char** argv)
{
#if !__has_include("Weir.h")
    (void)argc;(void)argv;std::fputs("no sounding berth\n",stderr);return 1;
#else
    using namespace Lemuria;
    assert(argc==4);
    auto File=[](const char* Path){std::ifstream F(Path,std::ios::binary);assert(F);return std::vector<unsigned char>((std::istreambuf_iterator<char>(F)),{});};
    auto Bed=File(argv[1]),Water=File(argv[2]),Stone=File(argv[3]);
    FPilotChart C;FFetch Waves;assert(C.Bind(Bed.data(),Bed.size()) && C.BindRocks(Stone.data(),Stone.size()) && Waves.Bind(Water.data(),Water.size()));
    FPassage Idle;FLaunchHull Foot;assert(!Idle.Sound(Foot) && !Idle.Guided);
    const auto Berth=FWeir::World(-28.,0.);
    const auto Float=FWeir::World(-7.,-1.6);
    int Runs=0;
    for(int Rate:{15,24,28,40,60,90})for(int Heading=0;Heading<13;++Heading)
    {
        double D=1./Rate,T=Heading*37.28;
        FCrew P;auto& H=P.Hull;auto& A=P.Pass;
        H.X=FPassage::CutX+.7*std::cos(T);H.Y=FPassage::CutY+.5*std::sin(T);H.Yaw=Heading*.497;
        H.Rider=1.;P.State=FCrew::EState::Helm;P.Fold=1.;P.X=-8.5;P.Y=29.2;P.Z=16.5;
        assert(A.Sound(H) && A.Guided && A.Sounding);
        for(int I=0;A.Guided && I<Rate*70;++I)
        {
            auto Old=H;
            P.Tick(C,Waves,T,D,0.,0.,true);T+=D;
            assert(A.Clearance(H,C)>5. && !A.Struck);
            assert(std::hypot(H.X-Old.X,H.Y-Old.Y)<11.*D);
            assert(std::hypot(H.X-Float.X,H.Y-Float.Y)>12.);
            if(I==Rate*4)
            {
                P.Tick(C,Waves,T,D,0.,.26,true);T+=D;
                assert(!A.Guided && !A.Sounding && A.Sound(H));
                P.Tick(C,Waves,T,D,0.,0.,false);assert(!A.Guided && !A.Sounding);
                assert(A.Sound(H));
            }
        }
        assert(!A.Guided && !A.Sounding && H.Surge<.36 && !P.ClearRail(C));
        assert(P.Stop());
        for(int I=0;P.Operating() && I<8*Rate;++I){P.Tick(C,Waves,T,D,0.,0.,true);T+=D;}
        assert(P.State==FCrew::EState::Deck && P.ClearRail(C));
        const double Miss=std::hypot(H.X-Berth.X,H.Y-Berth.Y);
        if(Miss>3.)std::printf("miss %.2f at heading %d rate %d\n",Miss,Heading,Rate);
        assert(Miss<3. && H.Distance>65. && H.Distance<141.);
        if(Heading==4)
        {
            assert(P.Start());
            for(int I=0;!P.Running() && I<4*Rate;++I){P.Tick(C,Waves,T,D,0.,0.,true);T+=D;}
            assert(P.Guide(false) && !A.Sounding && !A.Outbound);
            for(int I=0;A.Guided && I<Rate*260;++I)
            {
                P.Tick(C,Waves,T,D,0.,0.,true);T+=D;assert(!A.Struck && A.Clearance(H,C)>.01);
            }
            assert(!A.Guided && std::hypot(H.X-FLaunchHull::MoorX,H.Y-FLaunchHull::MoorY)<2.);
        }
        ++Runs;
    }
    std::printf("%d onward passages with interruption, six returns via the stern; inspect visibility in game.\n",Runs);
#endif
}
