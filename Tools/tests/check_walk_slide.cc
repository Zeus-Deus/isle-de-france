// Wading into the moored launch at a slant slides along her. Only a push
// nearly straight at the planking may hold somebody there.
// usage: check_walk_slide SLIP CAP ROCKS
#include "PilotChart.h"
#include "Sidle.h"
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
    const auto Bed=Read(argv[1]),Rock=Read(argv[3]);
    FPilotChart C;
    const bool A=C.Bind(Bed.data(),Bed.size()),R=C.BindRocks(Rock.data(),Rock.size());
    assert(A && R);
    const FLaunchHull H;
    const auto Room=[&](double X,double Y){const auto P=FTow::Local(H,X,Y);return FTow::Beside(P.X,P.Y);};
    // Gone after three seconds of a steady push, and the longest single step.
    const auto Push=[&](double X,double Y,double Yaw,bool Axes)
    {
        const double SX=X,SY=Y,U=.92*std::cos(Yaw)/60.,V=.92*std::sin(Yaw)/60.;
        const auto Free=[&](double a,double b)
        {
            const double D=C.Depth(X+a,Y+b);
            return Room(X+a,Y+b) && D<1.38 && std::abs(D-C.Depth(X,Y))<.24;
        };
        for(int I=0;I<180;++I)
        {
            double a=U,b=V;bool Ok=Free(a,b);
            if(!Ok && Axes){b=0.;Ok=Free(a,b);if(!Ok){a=0.;b=V;Ok=Free(a,b);}}
            else if(!Ok)Ok=FSidle::Find(a,b,Free) && Free(a,b);
            if(!Ok)continue;
            assert(std::hypot(a,b)<=.92/60.+1.e-9 && "thrown off the hull");
            X+=a;Y+=b;assert(Room(X,Y) && "into the hull");
        }
        return std::hypot(X-SX,Y-SY);
    };
    // Where a player was held beside the ladder for half a minute.
    int Was=0,Held=0;
    for(int D=-180;D<=-90;D+=5)
    {
        Was+=Push(41.73,-10.66,D*M_PI/180.,true)<.25;
        const double Gone=Push(41.73,-10.66,D*M_PI/180.,false);Held+=Gone<.25;
        std::printf("%d:%.2f ",D,Gone);
    }
    std::printf("\nbeside the ladder: %d of 19 headings held, %d by the map's axes\n",Held,Was);
    int Starts=0,Before=0,Stuck=0;
    for(double X=-4.;X<5.5;X+=.3)for(double Y=-2.4;Y<2.4;Y+=.3)for(int D=0;D<360;D+=15)
    {
        const double Cy=std::cos(H.Yaw),Sy=std::sin(H.Yaw),PX=H.X+X*Cy-Y*Sy,PY=H.Y+X*Sy+Y*Cy;
        if(!FTow::Beside(X,Y) || C.Depth(PX,PY)>1.3 || C.Depth(PX,PY)<.1)continue;
        ++Starts;Before+=Push(PX,PY,D*M_PI/180.,true)<.25;Stuck+=Push(PX,PY,D*M_PI/180.,false)<.25;
    }
    std::printf("around her: %d pushes, %d held, %d by the map's axes\n",Starts,Stuck,Before);
    assert(Was>=8 && "the old fault is not reproduced");
    assert(Held<=4 && Starts>900 && Stuck<.06*Starts && Stuck<Before);
}
