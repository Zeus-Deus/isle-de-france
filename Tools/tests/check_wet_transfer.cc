#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
#include "Crew.h"
#if __has_include("Channel.h")
#include "Channel.h"
#endif

// A deep ladder has no imaginary beach below it. The eye follows the loaded
// rungs into the accelerating water, then returns to the same launch.
int main(int argc,char** argv)
{
#if !__has_include("Channel.h")
    (void)argc;(void)argv;std::fputs("no reversible wet transfer beyond the beach\n",stderr);return 1;
#else
    using namespace Lemuria;using E=FCrew::EState;
    assert(argc==4);
    std::ifstream Bed(argv[1],std::ios::binary),Sea(argv[2],std::ios::binary),Rock(argv[3],std::ios::binary);
    std::vector<unsigned char> bed((std::istreambuf_iterator<char>(Bed)),{}),cap((std::istreambuf_iterator<char>(Sea)),{}),stone((std::istreambuf_iterator<char>(Rock)),{});
    FPilotChart C;FFetch Waves;assert(C.Bind(bed.data(),bed.size())&&Waves.Bind(cap.data(),cap.size())&&C.BindRocks(stone.data(),stone.size()));
    for(int Rate:{15,24,28,60})for(bool Kit:{false,true})
    {
        double T=0.,D=1./Rate;FCrew P;auto& H=P.Hull;
        assert(!P.Leave(C));P.State=E::Deck;P.X=-52.;P.Y=-30.;P.Z=16.5;H.Rider=1.;assert(!P.Leave(C));
        H.X=-414.;H.Y=-568.;H.Yaw=-2.2;
        if(Kit)P.Kit.Time=P.Kit.Aim=FOutfit::Length;
        assert(P.PortDepth(C)>1.86 && !P.Ashore(C) && P.Leave(C));
        assert(P.OpenWater && !P.Up && !P.Dress() && !P.Start());
        double Speed=0.,Reach=0.;int Changes=0;bool Hold=false;
        auto Climb=[&]()
        {
            auto Last=FChannel::Seat(P.Tread);
            while(P.State==E::Ladder && T<16.)
            {
                P.Tick(C,Waves,T,D,0.,0.,true);T+=D;
                const auto B=FChannel::Seat(P.Tread);
                assert(B.Load>=0. && B.Load<=1. && std::abs(H.Rider-B.Load)<.00001);
                if(P.Tread<.01)assert(B.Foot[0].Moving && B.Foot[1].Moving && !B.Hold);
                Speed=std::max(Speed,Rate*std::hypot(B.EyeZ-Last.EyeZ,B.EyeY-Last.EyeY));
                for(int j:{0,1})Reach=std::max(Reach,std::hypot(B.HipY-B.Foot[j].Y,B.HipZ-B.Foot[j].Z-10.));
                if(B.Hold!=Hold){++Changes;Hold=B.Hold;}
                Last=B;
            }
        };
        Climb();assert(!P.On() && H.Rider==0. && P.Kit.Worn()==Kit);
        assert(!P.ComeAboard(C,-52.,-305.,15.) && !P.ComeAboard(C,-52.,-195.,-51.));
        assert(P.ComeAboard(C,-56.,-199.,14.) && P.Up && P.OpenWater);
        for(int I=0;I<Rate*2;++I)P.Tick(C,Waves,T,D,1.,1.,false);
        assert(P.Tread==0. && H.Throttle==0. && H.Rider==0.);
        Climb();assert(P.State==E::Deck && H.Rider==1. && P.Kit.Worn()==Kit);
        std::printf("%dHz kit %d: crossings %d eye %.2f cm/s span %.2f, floating %.2f, deep %.2f\n",Rate,int(Kit),Changes,Speed,Reach,FChannel::Seat(0.).EyeZ,P.PortDepth(C));
        assert(Changes==4 && Speed<238. && Reach<83.04 && FChannel::Seat(0.).EyeZ>9. && FChannel::Seat(0.).EyeZ<22.);
        assert(H.Distance==0. && H.Revs==0. && T<14.);
    }
#endif
}
