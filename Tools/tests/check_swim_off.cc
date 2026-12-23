// Wherever a wader is lifted off the sand, the swimmer can get away again.
// The wader is tested against the rock itself, the swimmer against a wider
// turning envelope: over rubble one could begin where the other had no move.
// usage: check_swim_off SLIP CAP ROCKS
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
    assert(argc==4);
    const auto Bed=Read(argv[1]),Cap=Read(argv[2]),Rock=Read(argv[3]);
    FPilotChart C;FFetch W;
    const bool Sand=C.Bind(Bed.data(),Bed.size()),Sea=W.Bind(Cap.data(),Cap.size());
    const bool Stone=C.BindRocks(Rock.data(),Rock.size());assert(Sand && Sea && Stone);
    const auto Leave=[&](double X,double Y)
    {
        double Best=0.;
        for(int K=0;K<16 && Best<1.;++K)
        {
            FSwimmer S;const double A=K*.39269908169872414;
            if(!S.Enter(X,Y,.18,C.Depth(X,Y),false))return -1.;
            for(int I=0;I<60*4 && S.Active;++I)
            {
                const double OX=S.X,OY=S.Y;const bool Was=S.Wet && C.RadiusDepth(OX,OY)>.55;
                S.Step(C,W,I/60.,1./60.,std::cos(A),std::sin(A),0.,0.,true);
                assert(C.Depth(S.X,S.Y)>.55 && S.Z+C.Depth(S.X,S.Y)>.308 && "through a rock");
                // Under water the turning room still holds for anybody who has it.
                assert((!Was || C.RadiusDepth(S.X,S.Y)>.55) && "back into the rubble");
            }
            Best=std::max(Best,std::hypot(S.X-X,S.Y-Y));
            if(!S.Active)Best=std::max(Best,1.);
        }
        return Best;
    };
    // The two places a player was actually held (Dec 22).
    for(auto P:{std::pair<double,double>{35.6521,-9.5586},{34.4875,-11.5396}})
        std::printf("from %.2f %.2f: %.2f m away\n",P.first,P.second,Leave(P.first,P.second));
    int Starts=0,Tight=0,Held=0;double X0=0.,Y0=0.;
    for(double Y=-3.4;Y>-26.9;Y-=.4)for(double X=-54.6;X<54.7;X+=.4)
    {
        const double D=C.Depth(X,Y);
        if(D<1.071 || D>=1.26)continue;
        ++Starts;Tight+=C.RadiusDepth(X,Y)<=.55;
        if(Leave(X,Y)<1.){++Held;X0=X;Y0=Y;}
    }
    std::printf("%d places a wader floats off, %d without turning room, %d with no way out (last %.1f %.1f)\n",Starts,Tight,Held,X0,Y0);
    assert(Starts>1000 && Tight>20);
    assert(Leave(35.6521,-9.5586)>=1. && Leave(34.4875,-11.5396)>=1.);
    assert(!Held && "held in the water");
}
