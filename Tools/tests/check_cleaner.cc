// Run from the project root. Optional argument: emit resolved paired poses
// for check_cleaner_assets.py; no renderer, engine or special clock required.
#include "Visitors.h"
#include "Garden.h"
#include "Swimmer.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <iomanip>
#include <vector>
using namespace Lemuria;
using P=FVisitors::FPoint;
using S=FVisitors::FSighting;
using Phase=decltype(FVisitors::Station.Phase);
static constexpr P Launch{-414.,-568.,0.},Berth{-419.57,-572.56,-3.68};
static P Centre(const S& A) { return {A.X,A.Y,A.Z}; }
static double Dist(P A,P B) { return std::sqrt((A-B).Sq()); }
static void Match(const FVisitors& A,const FVisitors& B)
{
    const auto Same=[](const S& L,const S& R)
    {
        assert(Dist(Centre(L),Centre(R))==0. && L.Yaw==R.Yaw && L.Pitch==R.Pitch &&
               L.Roll==R.Roll && L.Scale==R.Scale && L.Stroke==R.Stroke && L.Kind==R.Kind);
    };
    for (int I=0;I<=A.Turtle;++I) Same(A.Swarm[I],B.Swarm[I]);
    Same(A.Station.Cleaner,B.Station.Cleaner);
    assert(A.Station.Client==B.Station.Client && A.Station.Phase==B.Station.Phase &&
           A.Station.Age==B.Station.Age && A.Station.Effort==B.Station.Effort);
}
static std::vector<unsigned char> Load(const char* File)
{
    std::ifstream F(std::string("Content/Field/")+File,std::ios::binary);
    assert(F);
    return {(std::istreambuf_iterator<char>(F)),{}};
}
int main(int argc,char** argv)
{
    std::ofstream Trace;
    if (argc==2) { Trace.open(argv[1]); assert(Trace); Trace<<std::setprecision(15); }
    const auto Bed=Load("Slip.hgt"),Stock=Load("Swim.reef"),Stone=Load("Rocks.hgt"),Water=Load("Cap.hgt");
    FPilotChart C; FGarden Garden; FFetch Sea;
    assert(C.Bind(Bed.data(),Bed.size()) && C.BindRocks(Stone.data(),Stone.size()));
    assert(Garden.Load(Stock.data(),Stock.size(),C) && Sea.Bind(Water.data(),Water.size()));
    assert(Garden.Depth(C,Berth.X,Berth.Y)+Berth.Z>.45);
    static_assert(FVisitors::School==30 && FVisitors::Grazers==8 && FVisitors::Turtle==38);
    for (int Rate : {15,24,30,60,120})
    {
        const double Dt=1./Rate;
        FVisitors V,Remote;
        const auto& A=V.Station;
        const auto& F=A.Cleaner;
        V.Tick(C,0.,Berth,Launch,false);
        assert(F.Kind==3 && F.Scale==1. && V.Swarm.size()==39 && Dist(Centre(F),Berth)<.5);
        Remote=V;
        V.Tick(C,-1.,{},Launch,true); V.Tick(C,0.,{},Launch,false); Match(V,Remote);
        V.Tick(C,8.,{},Launch,false); Remote.Tick(C,.25,Berth,Launch,false); Match(V,Remote);
        V=Remote=FVisitors{};
        double Crest=0.,Service=0.;
        int Trips=0; double Idle=0.,Fast=0.,MinFloor=20.,Display=0.,First=0.;
        std::array<P,2> Previous{};
        auto Check=[&](P Last,P Eye,bool Wet,P Boat,int Step,int Case)
        {
            P Q=Centre(F);
            assert(std::isfinite(F.X+F.Y+F.Z+F.Yaw+F.Pitch+F.Roll+F.Stroke+A.Effort));
            assert(F.Scale==1. && F.Stroke>=0. && F.Stroke<1. && A.Effort>=0. && A.Effort<=1.);
            assert(!Wet || Dist(Q,Eye)>.73);
            assert(std::hypot(Q.X-Boat.X,Q.Y-Boat.Y)>3.94 || Q.Z<Boat.Z-1.27);
            MinFloor=std::min(MinFloor,C.RadiusDepth(Q.X,Q.Y)+Q.Z-.05);
            assert(MinFloor>.08 && Q.Z<-1.5);
            for (int I=0;I<Garden.Count();++I)
            {
                const auto& G=Garden[I];
                constexpr double Radius[]={.493,.388,.611,.414,.407,.264};
                assert(Dist(Q,{G.X,G.Y,G.Z})>.05+Radius[G.Kind]*G.Scale);
            }
            for (int I=0;I<=V.Turtle;++I)
            {
                const S& B=V.Swarm[I];
                assert(B.Kind==(I==V.Turtle ? 2 : I<V.School ? 0 : 1));
                if (I==36 || I==37)
                {
                    P& Prior=Previous[I-36];
                    if (Step>1) assert(Dist(Prior,Centre(B))*Rate<3.1);
                    Prior=Centre(B);
                    assert(!Wet || Dist(Prior,Eye)>.80);
                    assert(C.RadiusDepth(B.X,B.Y)+B.Z>.12);
                }
                const bool Coupled=I==A.Client && (A.Phase==Phase::Inspect || A.Phase==Phase::Part);
                const double Gap=Dist(Q,Centre(B));
                if (!Coupled) assert(Gap>.05+(I<V.School ? .17 : I==V.Turtle ? .93 : .12));
                if (Coupled) assert(Gap>.035);
                if (argc==2 && I==A.Client)
                {
                    Trace<<Rate<<' '<<Case<<' '<<Step<<' '<<I<<' '<<int(A.Phase)<<' '<<A.Age<<' '<<A.Effort;
                    for (const S* T : {&F,&B}) Trace<<' '<<T->X<<' '<<T->Y<<' '<<T->Z<<' '<<T->Yaw<<' '<<T->Pitch<<' '<<T->Roll<<' '<<T->Scale<<' '<<T->Stroke;
                    Trace<<'\n';
                }
            }
            const double Speed=Dist(Last,Q)*Rate;
            if (Speed>2.65) std::fprintf(stderr,"jump: %d Hz case %d step %d speed %.3f phase %d age %.3f\n",Rate,Case,Step,Speed,int(A.Phase),A.Age);
            Fast=std::max(Fast,Speed); assert(Speed<2.65);
        };
        V.Tick(C,0.,{},Launch,false);
        Remote.Tick(C,0.,Berth,Launch,false);
        for (int I=1;I<=Rate*150;++I)
        {
            const P Last=Centre(F);
            const Phase Before=A.Phase;
            const double Age=A.Age;
            V.Tick(C,Dt,Berth,Launch,false);
            Remote.Tick(C,Dt,{},Launch,false); Match(V,Remote);
            Check(Last,{},false,Launch,I,0);
            if (A.Phase==Phase::Open) { Idle+=Dt; assert(A.Client==-1); }
            else assert(A.Client==36 || A.Client==37);
            if (A.Phase==Phase::Invite) Display=std::max(Display,std::abs(F.Pitch));
            if (A.Phase==Phase::Inspect)
            {
                if (First==0.) First=I*Dt;
                assert(A.Age<4.9 && V.Swarm[A.Client].Pitch>12.);
                assert(Dist(Centre(V.Swarm[A.Client]),Berth)<.02);
                if (A.Age>1.14)
                {
                    // In a level broadside view let the tail break the
                    // client's outline, not read as another pectoral fin.
                    const double Tail=F.Z+.041*std::sin(-F.Pitch*.017453292519943295);
                    if (Tail>V.Swarm[A.Client].Z+.055) Crest+=Dt;
                    Service+=Dt;
                }
            }
            if (Before==Phase::Inspect && A.Phase==Phase::Part && Age>3.7) ++Trips;
        }
        assert(Trips>=3 && Trips<=12 && First<25. && Idle>45. && Display>22. && Fast<.85);
        assert(Service>10. && Crest>.4*Service);
        const double Quiet=Fast;
        for (int Case : {1,2,3,4})
        {
            // Fixed onlooker, then a kick through the pair or a crossing hull.
            V=FVisitors{};
            P Eye=Berth+P{0.,-1.67,.11},Boat=Launch;
            if (Case==3) Boat=Berth+P{-7.,0.,3.68};
            FSwimmer Diver;
            const auto Column=[&](double X,double Y,double){return std::min(C.RadiusDepth(X,Y),Garden.Depth(C,X,Y));};
            assert(Diver.Enter(Eye.X,Eye.Y,Eye.Z,Column(Eye.X,Eye.Y,0.),true));
            assert(Diver.Clear>.45 && Diver.Wet);
            V.Tick(C,0.,Eye,Boat,true);
            int Trigger=0,Stop=0,Again=0;
            for (int I=1;I<=Rate*95;++I)
            {
                P Last=Centre(F);
                if (!Trigger && A.Phase==Phase::Inspect && A.Age>1.55) Trigger=I;
                if (Trigger)
                {
                    double Elapsed=(I-Trigger)*Dt;
                    if (Case==1 || Case==2)
                    {
                        Diver.Move(Column,Sea,I*Dt,Dt,Case==2 ? .21 : 0.,Elapsed<3.6 ? 1. : 0.,0.,0.,true);
                        Eye={Diver.X,Diver.Y,Diver.Z};
                    }
                    if (Case==3) Boat=Berth+P{-7.+4.*Elapsed,0.,3.68+.1*std::sin(Elapsed)};
                    if (Case==4) Eye.Z=Berth.Z+.11+std::min(2.6,Elapsed);
                }
                V.Tick(C,Dt,Eye,Boat,true); Check(Last,Eye,true,Boat,I,Case);
                if (Trigger && !Stop && A.Phase==Phase::Part) Stop=I;
                if (Stop && A.Phase==Phase::Inspect && A.Age>1.6) { Again=I; break; }
            }
            assert(Trigger && Stop && Again && Again-Stop>Rate*5);
            if (Case!=4) assert(Stop-Trigger<Rate*2);
            else assert(Stop-Trigger>Rate*2);
        }
        // The reef tow ends near (-422,-580). Reach a watchable distance
        // under the same depth and eye-height constraints, then hold off.
        const auto WaterColumn=[&](double X,double Y,double){return std::min(C.RadiusDepth(X,Y),Garden.Depth(C,X,Y));};
        FSwimmer Observer;
        assert(Observer.Enter(-422.,-580.,-2.55,WaterColumn(-422.,-580.,0.),true));
        const P Look=Berth+P{-.99,-1.38,.19};
        V=FVisitors{};
        bool Watched=false;
        for (int I=1;I<Rate*65;++I)
        {
            Observer.Move(WaterColumn,Sea,I*Dt,Dt,1.35*(Look.X-Observer.X),1.35*(Look.Y-Observer.Y),
                          Observer.Z>Look.Z+.13 ? 1. : 0.,0.,true);
            P Eye{Observer.X,Observer.Y,Observer.Z};
            V.Tick(C,Dt,Eye,Launch,Observer.Wet);
            assert(Observer.Wet && Observer.Clear>.31);
            if (I>Rate*9)
            {
                assert(Dist(Eye,Look)<.23);
                if (A.Phase==Phase::Inspect && A.Age>2.6 && Dist(Eye,Centre(F))<1.95) Watched=true;
            }
        }
        assert(Watched);
        V=FVisitors{};
        for (int I=0;I<Rate*25;++I)
        {
            V.Tick(C,Dt,Berth,Launch,true);
            assert(A.Phase==Phase::Open && Dist(Berth,Centre(F))>.73);
        }
        std::printf("%d Hz: %d full visits, first %.2fs; idle %.2fs; peak quiet/perturbed %.3f/%.3f m/s; bottom slack %.3fm\n",
                    Rate,Trips,First,Idle,Quiet,Fast,MinFloor);
    }
}
