#include <cassert>
#include <cstdio>
#include <cmath>
#include <fstream>
#include <vector>
#if __has_include("Refuge.h")
#include "Refuge.h"
#endif

// No independent camera track or setting the next transform. Start at the
// stopped skiff with an ordinary scuba load and travel in both directions.
int main(int argc,char** argv)
{
#if !__has_include("Refuge.h")
    (void)argc;(void)argv;std::fputs("no dive through the scar\n",stderr);return 1;
#else
    using namespace Lemuria;assert(argc==5);
    using FData=std::vector<unsigned char>;
    auto File=[](const char* Path){std::ifstream F(Path,std::ios::binary);return FData(std::istreambuf_iterator<char>(F),{});};
    const auto Wall=File(argv[1]),Bed=File(argv[2]),Cap=File(argv[3]),Rock=File(argv[4]);
    FPilotChart C;FFetch Waves;FOverhang Map;
    assert(C.Bind(Bed.data(),Bed.size()) && C.BindRocks(Rock.data(),Rock.size()));
    assert(Waves.Bind(Cap.data(),Cap.size()) && Map.Bind(Wall.data(),Wall.size()));
    const auto B=FWeir::Berth();
    for(int Rate:{15,24,28,40,60,90})for(double Yaw:{-2.71,-1.87,.34})
    {
        double T=0.,H=1./Rate,Fast=0.,High=0.,Low=30.;
        FLaunchHull Hull;Hull.Yaw=Yaw;Hull.X=B.X-.83;Hull.Y=B.Y+.49;
        FRefuge Trip;FSwimmer S;const double A=std::cos(Yaw),D=std::sin(Yaw);
        assert(S.Enter(Hull.X-.52*A+2.01*D,Hull.Y-.52*D-2.01*A,.134,C.Depth(Hull.X,Hull.Y),true));
        S.Time=7.;S.Surface=0.;S.Trim=1.;S.Reserve=.86;
        const auto Step=[&](bool Own=true,double East=0.,double North=0.,bool Down=false,bool Up=false)
        {
            auto Old=S;auto Last=Trip;
            const auto Heading=Trip.Step(S,Map,C,Waves,Hull,T,H,East,North,Down,Up,Own);T+=H;
            assert(std::isfinite(Heading.Yaw+Heading.Pitch));
            if(!Own)assert(Old.X==S.X && Old.Y==S.Y && Old.Z==S.Z && Old.Reserve==S.Reserve && Last.Gate.Head==Trip.Gate.Head);
            const auto V=FWeir::Local(S.X,S.Y);const double Z=S.Z-FWeir::Level;
            assert(S.Equipped && S.Active && S.Reserve>0. && S.Reserve<=.86001 && S.Z> -21.2);
            const double Speed=std::hypot(S.X-Old.X,S.Y-Old.Y,S.Z-Old.Z)*Rate;
            Fast=std::max(Fast,Speed);High=std::max(High,V.X);Low=std::min(Low,Z);
            if(!Map.Free(V.X,V.Y,Z,Trip.Inside,Trip.Gate) || Speed>1.92)
            {
                std::printf("invalid %.3f %.3f %.3f t%.3f %.4f\n",V.X,V.Y,Z,T,Speed);assert(false);
            }
            if(Trip.Inside && V.X>=8. && V.X<72.)assert(S.Wet && S.Clear>.66 && !Trip.Standing());
            if(V.X>87.)assert(!S.Wet && Trip.Standing() && Trip.Inside);
            assert(Trip.Gate.Raise[0]*Trip.Gate.Raise[1]==0.);
            return Heading;
        };
        auto Reach=[&](double X,double Y,double Z,bool Back=false)
        {
            assert(Trip.Guide(S,Back));int Steps=0;double Aim=0.,Pitch=0.;
            while(Trip.Following() && Steps<155*Rate)
            {
                auto V=Step();Aim=V.Yaw;Pitch=V.Pitch;++Steps;
                if(Steps==2*Rate){for(int I=0;I<Rate*2;++I)Step(false);}
            }
            const auto Here=FWeir::Local(S.X,S.Y);
            std::printf("%d %.1f (%.2f %.2f %.2f) aim %.1f %.1f pos %d gas %.3f at %.3f\n",Rate,Yaw,Here.X,Here.Y,S.Z-FWeir::Level,Aim,Pitch,Trip.Target,S.Reserve,T);
            assert(Steps<155*Rate && !Trip.Following());
            assert(std::hypot(X-Here.X,Y-Here.Y)<.35 && std::abs(S.Z-FWeir::Level-Z)<.27);
            return std::pair<double,double>(Aim,Pitch);
        };
        auto Lost=S;Lost.Equipped=false;assert(!Trip.Guide(Lost,false));
        Reach(-16.5,.1,-1.89);assert(S.Wet && !Trip.Inside);
        auto Grip=Reach(9.12,-1.65,-1.45);assert(Trip.Inside && !Trip.Gate.Through(0));
        assert(!Trip.Use(S,Grip.first+149.,Grip.second));assert(Trip.Use(S,Grip.first,Grip.second));
        assert(!Trip.Use(S,Grip.first,Grip.second));for(int I=0;I<Rate;++I)Step(false);
        auto Second=Reach(19.12,-1.65,-1.45);assert(Trip.Gate.Through(0));
        assert(Trip.Use(S,Second.first,Second.second));
        Reach(35.,.8,-1.45);assert(Trip.Gate.Through(1));
        if(Yaw>0.)
        {
            assert(Trip.Guide(S,false));for(int I=0;I<1.6*Rate;++I)Step();
            Step(true,-.45,.63);assert(!Trip.Following());
        }
        Reach(76.,-2.1,.154);assert(!S.Wet && Trip.Inside && !Trip.Standing());
        const double Gas=S.Reserve;
        for(int I=0;I<Rate*11;++I)Step();
        assert(std::abs(Gas-S.Reserve)<1.e-6);
        Reach(87.9,-2.1,1.94);assert(Trip.Standing());
        Reach(99.95,5.6,1.94);assert(High>99.5 && !Trip.Guide(S,false));
        assert(Trip.Guide(S,true));int Steps=0;while(Trip.Following() && Steps<159*Rate){Step();++Steps;}
        const auto End=FWeir::Local(S.X,S.Y);
        std::printf("Back %.2f %.2f %.2f inside %d leg %d gates %.2f %.2f peak %.2f min %.2f reserve %.2f\n",End.X,End.Y,S.Z,int(Trip.Inside),Trip.Target,Trip.Gate.Raise[0],Trip.Gate.Raise[1],Fast,Low,S.Reserve);
        assert(Trip.Home && End.X< -14. && !Trip.Inside && !Trip.Standing() && Steps<159*Rate);
        assert(S.Reserve>.38 && Fast<1.92 && !Trip.Gate.Through(0) && !Trip.Gate.Through(1));
    }
    std::puts("18 independent full exchanges, six rates, three hull headings. Native light, contacts and camera not covered here.");
#endif
}
