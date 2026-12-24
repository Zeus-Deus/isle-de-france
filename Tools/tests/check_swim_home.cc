// Afloat off the beach with the launch at her mooring, J leads back to her
// ladder: around the coral, on to the sand and up to the rungs.
// usage: check_swim_home SLIP CAP ROCKS
#include "Homing.h"
#include "Swimmer.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace Lemuria;
static std::vector<unsigned char> Read(const char* P)
{
    std::ifstream F(P,std::ios::binary);return {std::istreambuf_iterator<char>(F),{}};
}

int main(int argc,char** argv)
{
    assert(argc==4);std::setbuf(stdout,nullptr);
    const auto Bed=Read(argv[1]),Cap=Read(argv[2]),Rock=Read(argv[3]);
    FPilotChart C;FFetch W;
    const bool Sand=C.Bind(Bed.data(),Bed.size()),Sea=W.Bind(Cap.data(),Cap.size());
    const bool Stone=C.BindRocks(Rock.data(),Rock.size());assert(Sand && Sea && Stone);
    const FLaunchHull H;FHoming Way;assert(!Way.Ready(H));Way.Plan(C,H);assert(Way.Ready(H));
    int Starts=0,Held=0;double Longest=0.;
    const auto Home=[&](double X,double Y)
    {
        // Some drift in over sand too high to have floated off from.
        FSwimmer S;const double Deep=C.Depth(X,Y);
        if(Deep<.56 || !S.Enter(X,Y,.18,std::max(.97,Deep),false))return;
        S.Ground=-Deep;
        ++Starts;double T=0.;
        for(;T<240. && S.Active;T+=1./30.)
        {
            const auto Stroke=Way.Toward(S.X,S.Y);
            S.ShoreFooting=Way.Near(S.X,S.Y) && C.Sand(S.X,S.Y)<.92;
            S.Move([&](double A,double B,double){return FTow::Open(H,S.X,S.Y,A,B)?C.SwimDepth(S.X,S.Y,A,B,S.Wet):-1.;},
                   W,T,1./30.,Stroke.X,Stroke.Y,0.,1.,true);
        }
        if(S.Active){if(Held++<8)std::printf("held from %.2f %.2f at %.2f %.2f, %.1f m left\n",X,Y,S.X,S.Y,Way.Left(S.X,S.Y));return;}
        Longest=std::max(Longest,T);
        // From there it is a short wade with nothing in the way.
        const double D=std::hypot(Way.FootX-S.X,Way.FootY-S.Y);
        assert(D<4.6 && "put down out of reach");
        for(double Q=0.;Q<D;Q+=.1)
        {
            const double Z=C.Depth(S.X+(Way.FootX-S.X)*Q/D,S.Y+(Way.FootY-S.Y)*Q/D);
            assert(Z>.55 && Z<1.26 && "no footing on the last steps");
        }
    };
    Home(35.9719,-8.6587); // where a player was left without an answer (Dec 24)
    assert(Starts==1 && !Held);
    for(double Y=-3.7;Y>-88.;Y-=1.9)for(double X=-54.;X<100.;X+=2.3)
    {
        const auto P=FTow::Local(H,X,Y);
        if(C.Depth(X,Y)>.7 && FTow::Free(P.X,P.Y))Home(X,Y);
    }
    std::printf("%d places afloat, %d held, longest way back %.0f s\n",Starts,Held,Longest);
    assert(Starts>1500 && !Held && Longest<180.);
}
