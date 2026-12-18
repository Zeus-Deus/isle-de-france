#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
#include "Crew.h"
#include "Swimmer.h"
#if __has_include("Tow.h")
#include "Tow.h"
#endif

// From any quarter of an anchored hull, get around, not through, the stem.
// A current keeps running at depth. No direct writes to position or air.
int main(int argc,char** argv)
{
#if !__has_include("Tow.h")
    (void)argc;(void)argv;std::fputs("no swim home to the boat\n",stderr);return 1;
#else
    using namespace Lemuria;assert(argc==4);
    std::ifstream Bed(argv[1],std::ios::binary),Sea(argv[2],std::ios::binary),Rock(argv[3],std::ios::binary);
    std::vector<unsigned char> bed((std::istreambuf_iterator<char>(Bed)),{}),cap((std::istreambuf_iterator<char>(Sea)),{}),stone((std::istreambuf_iterator<char>(Rock)),{});
    FPilotChart C;FFetch Waves;assert(C.Bind(bed.data(),bed.size())&&Waves.Bind(cap.data(),cap.size())&&C.BindRocks(stone.data(),stone.size()));
    for(int Rate:{15,24,28,60})
    {
        double Longest=0.,Error=0.;int Count=0;
        for(int I=0;I<32;++I)for(int J=0;J<3;++J)
        {
            FCrew P;auto& H=P.Hull;H.X=-414.;H.Y=-568.;H.Yaw=I*.79;
            const double A=I*.19634954084936,B=2.62+J*6.,D=1./Rate;
            const double X=1.+B*1.72*std::cos(A),Y=B*std::sin(A),U=std::cos(H.Yaw),V=std::sin(H.Yaw);
            FSwimmer S;double X0=H.X+U*X-V*Y,Y0=H.Y+V*X+U*Y;
            assert(FTow::Free(X,Y) && S.Enter(X0,Y0,.1,C.Depth(X0,Y0),true));
            S.Z=-std::min(.68*C.Depth(X0,Y0),2.1);S.Wet=true;
            const auto Hull=[&](double East,double North,double){const auto Q=FTow::Local(H,East,North);return FTow::Free(Q.X,Q.Y)?C.RadiusDepth(East,North):-1.;};
            const double Prior=S.Reserve;double T=0.;bool Finished=false;
            for(;T<54.;T+=D)
            {
                const auto Want=FTow::Line(H,S.X,S.Y,true,0.,0.);
                assert(std::hypot(Want.X,Want.Y)<=1.00001);
                const auto Old=S;S.Move(Hull,Waves,T,D,Want.X,Want.Y,0.,1.,true);
                assert(std::hypot(S.X-Old.X,S.Y-Old.Y)<=1.7*D && Hull(S.X,S.Y,S.Z)>.5);
                if(Want.Arrived && !S.Wet){Finished=true;break;}
            }
            const auto Q=FTow::Local(H,S.X,S.Y);
            if(!Finished)std::printf("stalled %d %d after %.2f at %.3f %.3f\n",I,J,T,Q.X,Q.Y);
            assert(Finished && S.Reserve<Prior && S.Reserve>.8 && P.ComeAboard(C,Q.X*100.,Q.Y*100.,S.Z*100.));
            Longest=std::max(Longest,T);Error=std::max(Error,std::hypot(Q.X+.52,Q.Y+2.01));++Count;
        }
        std::printf("%d Hz, %d swimmer returns, worst %.3f s / %.3f m\n",Rate,Count,Longest,Error);assert(Error<.24);
    }
#endif
}
