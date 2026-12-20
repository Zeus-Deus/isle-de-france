// Repeated passes at the northern crown can close the water between an
// animal and two edges of its territory. Track all three animals together.
#include "Visitors.h"
#include "Garden.h"
#include "Swimmer.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
using namespace Lemuria;
using P=FVisitors::FPoint;
using S=FVisitors::FSighting;
using Phase=decltype(FVisitors::Station.Phase);
static P Centre(const S& A) { return {A.X,A.Y,A.Z}; }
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
    const auto Column=[&](double X,double Y,double){return std::min(C.RadiusDepth(X,Y),Garden.Depth(C,X,Y));};
    constexpr P Berth{-419.57,-572.56,-3.68},Boat{-414.,-568.,0.};
    constexpr int North=FVisitors::School+6;
    double Peak[3]={},Nearest[3]={10.,10.,10.},Clearance=10.,Between=10.;
    for (int Hz : {30,60,120}) for (bool Staffed : {true,false})
    {
        const double Dt=double(1.f/Hz);
        FVisitors Before;
        if (!Staffed) Before.WithoutCleaner();
        if (Hz==60) for (int I=0;I<210*Hz;++I) Before.Tick(C,Dt,{},Boat,false);
        for (unsigned Seed : {5u,16u,21u,25u,26u,34u,46u})
        {
            FVisitors V=Before;
            const P Start=Berth+P{-.99,-1.38,.19};
            FSwimmer Diver;
            assert(Diver.Enter(Start.X,Start.Y,Start.Z,Column(Start.X,Start.Y,0.),true));
            Diver.Time=12.;
            const P Gaze=Hz==60 ? P{0.,1.,0.} : P{.6,.8,0.};
            const P Side{-Gaze.Y,Gaze.X,0.};
            unsigned State=Seed;
            const auto Sample=[&](){State=1664525u*State+1013904223u;return (State>>8)*(1./16777216.);};
            double Next=5.5;
            P Kick{};
            const auto& A=V.Station;
            const S* Animal[]={&A.Cleaner,&V.Swarm[North],&V.Swarm[North+1]};
            for (int I=0;I<60*Hz;++I)
            {
                if (I*Dt>=Next)
                {
                    Next+=Hz==60 ? int(24+90*Sample())/60. : .35+1.85*Sample();
                    const double Angle=6.28318530718*Sample();
                    const P Aim=Berth+P{std::cos(Angle),std::sin(Angle),0.}*(.4+Sample());
                    const P D=Aim-P{Diver.X,Diver.Y,Diver.Z};
                    const auto Axis=[](double X,double Y){return std::abs(X)<.4142*std::abs(Y) ? 0. : X>0. ? 1. : -1.;};
                    Kick=Hz==60 ? P{Axis(D.X,D.Y),Axis(D.Y,D.X),0.} : D*(1./std::max(.01,std::hypot(D.X,D.Y)));
                }
                const P Old[]={Centre(*Animal[0]),Centre(*Animal[1]),Centre(*Animal[2])};
                Diver.Move(Column,Sea,210.+I*Dt,Dt,Kick.X,Kick.Y,0.,0.,true);
                assert(Diver.Active && Diver.Wet && Diver.Clear>.31);
                const P Eye=P{Diver.X,Diver.Y,Diver.Z}+Gaze*.17+Side*((.29+.71*Diver.Effort)*.0125*std::sin(Diver.Stroke));
                V.Tick(C,Dt,Eye,Boat,true);
                assert(Staffed ? A.Cleaner.Kind==3 : A.Cleaner.Kind==0 && A.Client==-1);
                for (int J=Staffed ? 0 : 1;J<3;++J)
                {
                    const P Q=Centre(*Animal[J]);
                    assert(Q.X>=-421.9 && Q.X<=-418.45 && Q.Y>=-575.1 && Q.Y<=-571.65 && Q.Z>=-4.03 && Q.Z<=-3.45);
                    if (I) Peak[J]=std::max(Peak[J],Dist(Q,Old[J])/Dt);
                    Nearest[J]=std::min(Nearest[J],Dist(Q,Eye));
                    assert(Nearest[J]>(J ? .80 : .73));
                    if (!J) continue;
                    if (Staffed)
                    {
                        const double Gap=Dist(Q,Centre(A.Cleaner));
                        if (A.Client==North+J-1 && (A.Phase==Phase::Inspect || A.Phase==Phase::Part)) assert(Gap>.035);
                        else Clearance=std::min(Clearance,Gap);
                    }
                }
                Between=std::min(Between,Dist(Centre(*Animal[1]),Centre(*Animal[2])));
            }
        }
    }
    std::printf("Resident and grazers: peaks %.6f %.6f %.6f m/s; eye %.6f %.6f %.6f m; unpaired %.6f m; grazers %.6f m\n",
                Peak[0],Peak[1],Peak[2],Nearest[0],Nearest[1],Nearest[2],Clearance,Between);
    return Peak[0]>=2.65 || Peak[1]>=3.1 || Peak[2]>=3.1 || Clearance<=.17 || Between<=.24;
}
