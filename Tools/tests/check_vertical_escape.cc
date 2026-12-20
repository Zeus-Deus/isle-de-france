// Enter at the port ladder and swim sideways over an active inspection.
// A second dive cuts through the departing pair, sometimes mid-withdrawal.
#include "Visitors.h"
#include "Garden.h"
#include "Swimmer.h"
#include "Tow.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace Lemuria;
using P=FVisitors::FPoint;
using Phase=decltype(FVisitors::Station.Phase);
static P Axis(double Angle) { return {std::cos(Angle),std::sin(Angle),0.}; }
static P Right(P A) { return {-A.Y,A.X,0.}; }
static double Dist(P A,P B) { return std::sqrt((A-B).Sq()); }
static std::vector<unsigned char> Load(const char* File)
{
    std::ifstream F(std::string("Content/Field/")+File,std::ios::binary);
    assert(F);
    return {(std::istreambuf_iterator<char>(F)),{}};
}
int main()
{
    const auto Bed=Load("Slip.hgt"),Stock=Load("Swim.reef"),Stone=Load("Rocks.hgt"),Water=Load("Cap.hgt");
    FPilotChart C; FGarden Garden; FFetch Sea;
    assert(C.Bind(Bed.data(),Bed.size()) && C.BindRocks(Stone.data(),Stone.size()));
    assert(Garden.Load(Stock.data(),Stock.size(),C) && Sea.Bind(Water.data(),Water.size()));
    constexpr P Boat{-414.,-568.,0.};
    FLaunchHull Hull; Hull.X=Boat.X; Hull.Y=Boat.Y; Hull.Yaw=-2.2;
    const auto Column=[&](double X,double Y,double)
    {
        const auto Local=FTow::Local(Hull,X,Y);
        return FTow::Free(Local.X,Local.Y) ? std::min(C.RadiusDepth(X,Y),Garden.Depth(C,X,Y)) : -1.;
    };
    const P Bow=Axis(Hull.Yaw),Start=Boat+Bow*FTow::Port.X+Right(Bow)*FTow::Port.Y;
    constexpr double Dt=1.f/60.f,Rad=.017453292519943295;
    constexpr int Lead=210*60;
    const double Level=Sea(Start.X,Start.Y,Lead*Dt);
    FVisitors Before;
    for (int I=0;I<Lead;++I) Before.Tick(C,Dt,{},Boat,false);
    struct Pass { int Turn,Hold,Resume; };
    int Failures=0;
    for (Pass K : {Pass{0,116,382},Pass{3,116,384},Pass{0,118,389},Pass{6,119,389}})
    {
        FSwimmer Diver;
        assert(Diver.Enter(Start.X,Start.Y,Level+.162,Column(Start.X,Start.Y,0.),true,Level) && !Diver.Wet);
        Diver.Time=1.;
        double Yaw=Hull.Yaw+90.*Rad,Trim=Yaw;
        FVisitors V=Before;
        const auto& A=V.Station;
        const auto Points=[&]()
        {
            const auto At=[](const FVisitors::FSighting& S){return P{S.X,S.Y,S.Z};};
            return std::array<P,3>{At(A.Cleaner),At(V.Swarm[36]),At(V.Swarm[37])};
        };
        double Peak[3]={},Nearest[3]={10.,10.,10.};
        bool Inspect=false,Withdrew=false;
        for (int I=0;I<540;++I)
        {
            if (I>=180 && I<180+K.Turn) Yaw+=88.*Rad*Dt;
            const P Walk=Right(Axis(Yaw))*(-1.);
            const bool Down=(I>=180 && I<180+K.Hold) || I>=K.Resume;
            Diver.Move(Column,Sea,(Lead+I)*Dt,Dt,Walk.X,Walk.Y,Down,0.,true);
            assert(Diver.Active && Diver.Clear>.31 && !Diver.Recover);
            const double Limit=Rad*(85.-60.*FSwimmer::Ease(.24,1.21,std::hypot(Diver.U,Diver.V)));
            Trim+=std::clamp(4.8*(Yaw-Trim),-Limit,Limit)*Dt;
            const P Eye=P{Diver.X,Diver.Y,Diver.Z}+Axis(Trim)*.17+
                Right(Axis(Trim))*((.29+.71*Diver.Effort)*.0125*std::sin(Diver.Stroke));
            const auto Old=Points();
            V.Tick(C,Dt,Eye,Boat,Diver.Wet);
            const auto Q=Points();
            Inspect|=A.Phase==Phase::Inspect && Diver.Wet && I<K.Resume;
            if (A.Phase==Phase::Part && A.Age>=.30 && A.Age<.35 && Inspect)
                Withdrew|=Dist(Q[0],Q[A.Client-35])>.17;
            assert(Dist(Q[1],Q[2])>.24);
            for (int J=0;J<3;++J)
            {
                const P X=Q[J];
                assert(X.X>=-421.9 && X.X<=-418.45 && X.Y>=-575.1 && X.Y<=-571.65 && X.Z>=-4.03 && X.Z<=-3.45);
                Peak[J]=std::max(Peak[J],Dist(X,Old[J])/Dt);
                Nearest[J]=std::min(Nearest[J],Dist(X,Eye));
                assert(Nearest[J]>=(J ? .81 : .74)-1.e-9);
                const bool Contact=A.Client==35+J && (A.Phase==Phase::Inspect || (A.Phase==Phase::Part && A.Age<.54));
                if (J && Dist(X,Q[0])<=(Contact ? .035 : .17)) ++Failures;
            }
        }
        assert(Inspect && Withdrew && A.Client==-1);
        std::printf("turn %d hold %d resume %d: peak m/s %.6f %.6f %.6f, eye m %.6f %.6f %.6f\n",
                    K.Turn,K.Hold,K.Resume,Peak[0],Peak[1],Peak[2],Nearest[0],Nearest[1],Nearest[2]);
        if (Peak[0]>=2.65 || Peak[1]>=3.1 || Peak[2]>=3.1) ++Failures;
    }
    return Failures!=0;
}
