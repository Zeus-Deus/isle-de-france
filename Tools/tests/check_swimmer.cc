#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
#if __has_include("Swimmer.h")
#include "Swimmer.h"
#endif
int main(int argc,char** argv)
{
#if !__has_include("Swimmer.h")
    (void)argc;(void)argv;std::fputs("no supported transition from the berm to deep water\n",stderr);return 1;
#else
    using namespace Lemuria;assert(argc==3);
    std::ifstream A(argv[1],std::ios::binary),B(argv[2],std::ios::binary);
    std::vector<unsigned char> bed((std::istreambuf_iterator<char>(A)),{}),cap((std::istreambuf_iterator<char>(B)),{});
    FPilotChart C;FFetch Waves;assert(C.Bind(bed.data(),bed.size())&&Waves.Bind(cap.data(),cap.size()));
    for(int Rate:{15,24,28,60})
    {
        double T=0.,D=1./Rate;FSwimmer S;
        assert(!S.Enter(0.,-7.,.42,.59,false));assert(!S.Active);
        assert(S.Enter(0.,-19.,.41,C.Depth(0.,-19.),false));
        double MinDepth=999.,MaxEye=0.,MaxSpeed=0.,Near=999.;int Flashes=0;
        auto Go=[&](double Seconds,double Y,double Down,double Up,bool Here=true)
        {
            for(int i=0;i<int(Seconds*Rate+.5);++i)
            {
                const auto Old=S;
                S.Step(C,Waves,T,D,0.,Y,Down,Up,Here);T+=D;
                if(!Here){assert(S.X==Old.X && S.Y==Old.Y && S.Z==Old.Z && S.Reserve==Old.Reserve);continue;}
                if(!S.Active)break;
                MaxEye=std::max(MaxEye,std::abs(S.Z-Old.Z)*Rate);MaxSpeed=std::max(MaxSpeed,std::hypot(S.X-Old.X,S.Y-Old.Y)*Rate);
                assert(S.Z+ C.Depth(S.X,S.Y)>.308 && S.Reserve>=0.);
                Near=std::min(Near,S.Z+C.Depth(S.X,S.Y));
                MinDepth=std::min(MinDepth,S.Z);Flashes+=S.Wet!=Old.Wet;
            }
            if(argc==3 && Rate==15)std::printf("t=%.3f xy=(%.3f %.3f) lens %.3f bed %.3f wet=%d active=%d reserve %.3f recovering=%d\n",T,S.X,S.Y,S.Z,S.Ground,S.Wet,S.Active,S.Reserve,S.Recover);
        };
        Go(49.,-1.,0.,0.);assert(S.Active && S.Y< -62. && !S.Wet && S.Z>.016);
        Go(3.,-.55,1.,0.);assert(S.Wet && S.Z< -1.1 && S.Reserve<.97);
        Go(7.,-1.,1.,0.,false);assert(S.Wet);
        Go(3.1,0.,0.,1.);assert(!S.Wet && S.Z>.005);
        Go(2.,0.,0.,0.);assert(S.Reserve>.95);
        Go(12.,-1.,1.,0.);assert(S.Wet);Go(39.,0.,1.,0.);assert(S.Recover && !S.Wet);
        Go(8.,0.,0.,0.);assert(!S.Recover && !S.Wet);
        Go(110.,1.,0.,0.);assert(!S.Active && C.Depth(S.X,S.Y)<1.02 && S.Y> -40.);
        std::printf("%dHz eye rate %.3f m/s speed %.3f deepest %.3f bottom margin %.3f changes %d\n",Rate,MaxEye,MaxSpeed,-MinDepth,Near,Flashes);
        assert(Flashes==4 && MaxEye<2.1 && MaxSpeed<1.78);
    }
#endif
}
