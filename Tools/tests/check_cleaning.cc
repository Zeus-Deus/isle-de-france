#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
#include "Crew.h"
#include "Tow.h"
#include "Swimmer.h"
#include "Garden.h"

// A real launch, stop, reversible ladder, shelf swim and reciprocal leg.
// A route ending within sight of a coral head is not necessarily boardable.
using namespace Lemuria;
#if __has_include("Cleaning.h")
#include "Cleaning.h"
#endif
int main(int argc,char** argv)
{
#if !__has_include("Cleaning.h")
    (void)argc;(void)argv;std::fputs("no shelf pause on the physical chart\n",stderr);return 1;
#else
    assert(argc==5);using E=FCrew::EState;
    auto File=[](const char* Path){std::ifstream F(Path,std::ios::binary);assert(F);return std::vector<unsigned char>((std::istreambuf_iterator<char>(F)),{});};
    auto Bed=File(argv[1]),Water=File(argv[2]),Stone=File(argv[3]),Rows=File(argv[4]);
    FPilotChart C;FFetch Waves;FGarden G;
    assert(C.Bind(Bed.data(),Bed.size()) && C.BindRocks(Stone.data(),Stone.size()) && Waves.Bind(Water.data(),Water.size()) && G.Load(Rows.data(),Rows.size(),C));
    for(int Rate:{15,20,24,28,40,60})for(int Which:{0,1,2})
    {
        double T=Which*13.97,D=1./Rate;FCrew P;auto& H=P.Hull;
        P.State=E::Deck;P.X=-8.5;P.Y=29.2;P.Z=16.5;H.Rider=1.;
        double Minimum=99.,Longest=0.,Closest=0.;
        auto Tick=[&](double Gas=0.,double Helm=0.)
        {
            P.Tick(C,Waves,T,D,Gas,Helm,true);T+=D;
            const double Gap=P.Pass.Clearance(H,C);Minimum=std::min(Minimum,Gap);
            assert(std::isfinite(H.X+H.Y+H.Z) && std::abs(H.Roll)<.39 && !P.Pass.Struck && Gap>0.);
        };
        auto Start=[&](){assert(P.Start());for(int I=0;I<Rate*6 && !P.Running();++I)Tick();assert(P.Running());};
        auto Run=[&](bool Out)
        {
            double Begin=T;
            for(int I=0;I<Rate*242 && P.Pass.Guided;++I)
            {
                Tick();
                if(Out && Which && I==Rate*37)
                {
                    P.Cancel();assert(!P.Pass.Guided);
                    for(int J=0;J<Rate*2;++J)Tick(.32,Which==1?.36:-.36);
                    P.Pass.Station(H);
                }
            }
            std::printf("%dHz %d %d %.2fs %.2f %.2f min %.3f guided %d\n",Rate,Which,int(Out),T-Begin,H.X,H.Y,Minimum,int(P.Pass.Guided));
            assert(!P.Pass.Guided && T-Begin<242. && std::abs(H.Surge)<.45 && P.Stop());
            for(int I=0;I<Rate*14 && P.State!=E::Deck;++I)Tick();
            assert(P.State==E::Deck && std::hypot(H.Surge,H.Sway)<.086 && H.Revs==0. && P.Fold==0.);
        };
        Start();P.Pass.Station(H);assert(P.Pass.Guided && P.Pass.Cleaning);Run(true);
        const double X=H.X,Y=H.Y;
        assert(std::hypot(X+414.,Y+568.)<4.2 && P.ClearRail(C));
        P.X=-52.;P.Y=-30.;P.Kit.Time=P.Kit.Aim=FOutfit::Length;assert(P.Leave(C));
        while(P.On())Tick();
        const double A=std::cos(H.Yaw),B=std::sin(H.Yaw);FSwimmer S;
        const double SX=X-.52*A+2.01*B,SY=Y-.52*B-2.01*A;
        assert(S.Enter(SX,SY,Waves(SX,SY,T)+.162,G.Depth(C,SX,SY),true));
        auto Column=[&](double East,double North,double){const auto Q=FTow::Local(H,East,North);return FTow::Free(Q.X,Q.Y)?std::min(G.Depth(C,East,North),C.RadiusDepth(East,North)):-1.;};
        for(bool Back:{false,true})
        {
            const double Entry=T;bool Arrived=false;
            for(int I=0;I<Rate*42;++I)
            {
                const auto Want=FTow::Line(H,S.X,S.Y,Back,-422.,-580.);
                S.Move(Column,Waves,T,D,Want.X,Want.Y,!Back && I>Rate && I<Rate*3,Back,true);Tick();
                if(Want.Arrived && (!Back || !S.Wet)){Arrived=true;break;}
            }
            std::printf(" swim back=%d %.2fs at %.3f %.3f wet=%d\n",int(Back),T-Entry,S.X,S.Y,int(S.Wet));
            if(!Back){Closest=std::hypot(S.X+422.,S.Y+580.);assert(S.Wet && Closest<.36);}
            Longest=std::max(Longest,T-Entry);assert(Arrived && Longest<38. && H.X==X && H.Y==Y && S.Reserve>.74);
        }
        const auto Point=FTow::Local(H,S.X,S.Y);
        assert(P.ComeAboard(C,100.*Point.X,100.*Point.Y,100.*(S.Z-S.Surface)));
        while(P.State!=E::Deck)Tick();
        P.X=-8.5;P.Y=29.2;P.Kit.Time=P.Kit.Aim=0.;Start();
        if(Which==1)
        {
            assert(P.Guide(true) && !P.Pass.Cleaning);
            while(P.Pass.Guided && T<350.)Tick();
            assert(std::hypot(H.X+445.,H.Y+761.)<4.);
        }
        assert(P.Guide(false) && !P.Pass.Cleaning);Run(false);
        assert(std::hypot(H.X-H.MoorX,H.Y-H.MoorY)<2. && P.PortDepth(C)>.48 && P.PortDepth(C)<.91);
    }
#endif
}
