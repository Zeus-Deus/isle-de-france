// Wade up to any part of the launch, float off, and swim away again.
// The wading limit follows the tapered hull; the swimming limit is a box
// around it. Whoever starts to swim between the two must never be held.
// usage: check_tow_escape BED CAP
#include "Swimmer.h"
#include "Tow.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace Lemuria;

// FSkiff::Allows, in metres in the launch frame.
static bool Wade(FTow::FPoint P)
{
    const double X=P.X*100.,Y=P.Y*100.;
    if(X< -273. || X>405. || std::abs(Y)>155.)return true;
    if(X< -199.)return std::abs(Y)>52.;
    const double U=std::clamp((X-116.)/287.,0.,1.),Width=121.-U*U*94.;
    return std::abs(Y)>Width && !(Y<0. && std::abs(X+52.)<58. && Y> -150.);
}

int main(int argc,char** argv)
{
    assert(argc==3);
    std::ifstream A(argv[1],std::ios::binary),B(argv[2],std::ios::binary);
    std::vector<unsigned char> Bed((std::istreambuf_iterator<char>(A)),{}),Cap((std::istreambuf_iterator<char>(B)),{});
    FFetch Waves;assert(Waves.Bind(Cap.data(),Cap.size()));
    FLaunchHull H;H.X=30.;H.Y=-12.;H.Yaw=2.4;
    const double C=std::cos(H.Yaw),N=std::sin(H.Yaw);
    int Held=0,Starts=0,Free=0;double Slowest=0.;
    for(double PX=-2.9;PX<4.3;PX+=.1)for(double PY=-1.75;PY<1.75;PY+=.1)
    {
        if(!Wade({PX,PY}))continue;
        ++Starts;Held+=!FTow::Free(PX,PY);
        // Swim straight out from the keel line, the way anyone backs off.
        const double Side=PY<0.?-1.:1.;
        double Ahead=PX>3.2?.8:PX< -2.2?-.8:0.,Across=Side;
        const double East=C*Ahead-N*Across,North=N*Ahead+C*Across;
        FSwimmer S;assert(S.Enter(H.X+C*PX-N*PY,H.Y+N*PX+C*PY,.2,1.8,false));
        double Gone=-1.,Worst=FTow::Inside(PX,PY);
        for(int I=0;I<60*6;++I)
        {
            const auto Column=[&](double X,double Y,double)
            {
                const auto P=FTow::Local(H,X,Y);
                return FTow::Open(H,S.X,S.Y,X,Y) && Wade(P)?1.8:-1.;
            };
            S.Move(Column,Waves,I/60.,1./60.,East,North,0.,0.,true);
            const auto P=FTow::Local(H,S.X,S.Y);
            const double Deep=FTow::Inside(P.X,P.Y);
            assert(Deep<=Worst+1.e-7 && "swam into the launch");Worst=Deep;
            assert(Wade(P) && "through the hull");
            if(Gone<0. && FTow::Free(P.X,P.Y))Gone=I/60.;
        }
        assert(Gone>=0. && "held against the launch");
        Slowest=std::max(Slowest,Gone);++Free;
    }
    // From open water the box is as closed as it ever was.
    for(double Y=-1.4;Y<1.4;Y+=.2)
    {
        const double FX=H.X+C*4.3-N*Y,FY=H.Y+N*4.3+C*Y,TX=H.X+C*4.05-N*Y,TY=H.Y+N*4.05+C*Y;
        assert(!FTow::Open(H,FX,FY,TX,TY) && FTow::Open(H,TX,TY,FX,FY));
    }
    std::printf("%d places to float off, %d of them inside the swimming limit; all %d swam clear, slowest %.1f s\n",Starts,Held,Free,Slowest);
    assert(Held>40 && Free==Starts && Slowest<4.);
}
