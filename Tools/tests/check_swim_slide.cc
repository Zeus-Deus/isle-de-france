// Pushing on against the moored launch slides along her. Only a stroke
// straight at the planking may hold a swimmer there.
// usage: check_swim_slide SLIP CAP ROCKS
#include "PilotChart.h"
#include "Swimmer.h"
#include "Tow.h"
#include <cassert>
#include <cmath>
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
    const bool A=C.Bind(Bed.data(),Bed.size()),B=W.Bind(Cap.data(),Cap.size()),R=C.BindRocks(Rock.data(),Rock.size());
    assert(A && B && R);
    const FLaunchHull H;
    // Moved after four seconds of a steady push from X,Y; negative if it cut in.
    const auto Push=[&](double X,double Y,double Yaw)
    {
        FSwimmer S;const bool In=S.Enter(X,Y,.18,std::max(.97,C.Depth(X,Y)),false);assert(In);
        S.Ground=-C.Depth(X,Y);S.ShoreFooting=false;
        const bool Outside=FTow::Free(FTow::Local(H,X,Y).X,FTow::Local(H,X,Y).Y);
        double Fast=0.;
        for(double T=0.;T<4.;T+=1./60.)
        {
            const double PX=S.X,PY=S.Y;
            S.Move([&](double a,double b,double){return FTow::Open(H,S.X,S.Y,a,b)?C.SwimDepth(S.X,S.Y,a,b,S.Wet):-1.;},
                   W,T,1./60.,std::cos(Yaw),std::sin(Yaw),0.,0.,true);
            const auto P=FTow::Local(H,S.X,S.Y);
            if(Outside && !FTow::Free(P.X,P.Y))return -1.;
            Fast=std::max(Fast,60.*std::hypot(S.X-PX,S.Y-PY));
        }
        assert(Fast<1.3 && "thrown off the hull");
        return std::hypot(S.X-X,S.Y-Y);
    };
    // Where a player was held at the bow, pushing on for sixteen seconds.
    int Held=0;
    for(int D=-90;D<=0;D+=5)
    {
        const double Gone=Push(37.57,-9.28,D*M_PI/180.);assert(Gone>=0. && "into the hull");
        Held+=Gone<.25;std::printf("%d:%.2f ",D,Gone);
    }
    std::printf("at the bow: %d of 19 headings held\n",Held);assert(Held<=3);
    int Starts=0,Stuck=0;
    for(double X=-4.6;X<6.;X+=.35)for(double Y=-3.2;Y<3.2;Y+=.35)for(int D=0;D<360;D+=30)
    {
        const double Cy=std::cos(H.Yaw),Sy=std::sin(H.Yaw);
        const double PX=H.X+X*Cy-Y*Sy,PY=H.Y+X*Sy+Y*Cy;
        if(!FTow::Free(X,Y) || C.Depth(PX,PY)<.75)continue;
        const double Gone=Push(PX,PY,D*M_PI/180.);assert(Gone>=0. && "into the hull");
        ++Starts;Stuck+=Gone<.25;
    }
    std::printf("around her: %d pushes, %d held\n",Starts,Stuck);
    assert(Starts>900 && Stuck<.08*Starts);
}
