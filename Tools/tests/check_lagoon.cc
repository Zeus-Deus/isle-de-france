// Run from the project root. No Unreal dependencies or substitute depth map.
#include "PilotChart.h"
#include "Fetch.h"
#include "LaunchHull.h"
#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
#include <chrono>
#include <cstdlib>
#undef assert
#define assert(c) do { if(!(c)) {std::fprintf(stderr,"%d: %s\n",__LINE__,#c);std::exit(1);} } while(0)
#if __has_include("LagoonLife.h")
#include "LagoonLife.h"
#endif
using namespace Lemuria;
static std::vector<unsigned char> Load(const char* File)
{
    std::ifstream F(std::string("Content/Field/")+File,std::ios::binary);
    assert(F);
    return {(std::istreambuf_iterator<char>(F)),{}};
}
int main()
{
    const auto Bed=Load("Slip.hgt"),Stone=Load("Rocks.hgt"),Sea=Load("Cap.hgt");
    FPilotChart C; FFetch Wave;
    assert(C.Bind(Bed.data(),Bed.size()) && C.BindRocks(Stone.data(),Stone.size()));
    assert(Wave.Bind(Sea.data(),Sea.size()));
    assert(C.Depth(41.,-8.)>.6 && C.Depth(-14.,-10.)>.75);
#if __has_include("LagoonLife.h")
    using Life=FLagoonLife;
    FLaunchHull H;
    Life A;
    A.Tick(C,Wave,H,{},0.,0.);
    assert(A.Ready && A.Time==0. && Life::Sites>=6 && Life::School>=12);
    auto Initial=A;
    int NearStart=0,NearBoat=0,Coastal=0;
    for(int K=0;K<Life::Sites;++K)
    {
        const auto& B=A.Banks[K];
        const auto P=B.Home;
        NearStart+=std::hypot(P.X+14.,P.Y+9.)<4.;
        NearBoat+=std::hypot(P.X-H.X,P.Y-H.Y)<6.;
        Coastal+=std::abs(P.X)>55.;
        for(int I=0;I<=Life::School;++I)
        {
            auto F=A.Pose(K,I);
            assert(F.Length()>.095 && (I==Life::School ? F.Length()>.42 : F.Length()<.15));
            assert(F.Z+C.Depth(F.P.X,F.P.Y)>.1 && Wave(F.P.X,F.P.Y,0.)-F.Z>.12);
            for(int J=0;J<I;++J)assert((F.P-B.Fish[J].P).Size()>.12);
        }
    }
    assert(NearStart && NearBoat && Coastal>=2);
    for(int I=0;I<550;++I)A.Tick(C,Wave,H,{{-14.,-9.},{0.,-2.},true},I*.05,0.);
    assert(A.Time==0.);
    for(int K=0;K<Life::Sites;++K)for(int I=0;I<=Life::School;++I)
    {
        auto F=A.Pose(K,I),G=Initial.Pose(K,I);
        assert((F.P-G.P).Size()==0. && F.Z==G.Z && F.Stroke==G.Stroke && F.Alarm==0.);
    }
    // Approaching across the first camera's school vs same dry feet.
    // Change the real hull, not the eye, for the third run. The bank at
    // the opposite headland is a negative control for all three.
    Life Wet=Initial,Dry=Initial,Boat=Initial;
    auto P=Initial.Banks[1].Home;
    double Foot=50.,Keel=50.,Escaped=0.;
    int Fright=0,Wake=0,Settled=0;
    for(int I=1;I<=480;++I)
    {
        double T=I/60.;
        Life::FBather W{P+Life::FPoint{0.,2.8-1.6*T},{0.,-1.6},true};
        auto Drive=H;Drive.X=P.X-6.+T*2.;Drive.Y=P.Y;Drive.Yaw=0.;Drive.Surge=2.;
        Wet.Tick(C,Wave,H,W,T,1./60.);
        W.Wet=false;
        Dry.Tick(C,Wave,H,W,T,1./60.);
        Boat.Tick(C,Wave,Drive,W,T,1./60.);
        int Startled=0,Flush=0;
        for(int J=0;J<Life::School;++J)
        {
            auto F=Wet.Pose(1,J),G=Dry.Pose(1,J),B=Boat.Pose(1,J);
            auto L=B.P-Life::FPoint{Drive.X,Drive.Y};
            Foot=std::min(Foot,(F.P-W.P).Size());
            if(L.X>-1.9 && L.X<2.)Keel=std::min(Keel,std::abs(L.Y));
            if(T<2.8)
            {
                Startled+=F.Alarm>.4;Flush+=B.Alarm>.4;
                Escaped=std::max(Escaped,(F.P-G.P).Size());
                assert(G.Alarm==0.);
            }
            assert((Wet.Pose(6,J).P-Dry.Pose(6,J).P).Sq()==0.);
            assert((Boat.Pose(6,J).P-Dry.Pose(6,J).P).Sq()==0.);
            if(T>5. && F.Alarm<.12 && F.Sip>0.)++Settled;
        }
        Fright=std::max(Fright,Startled);Wake=std::max(Wake,Flush);
    }
    std::printf("Wade %d, hull %d alarmed; max displacement %.2f m; closest foot %.2f m, keel axis %.2f m; resumed rises %d\n",
        Fright,Wake,Escaped,Foot,Keel,Settled);
    assert(Fright>10 && Wake>10 && Escaped>.7 && Settled>0);
    assert(Foot>.25 && Keel>1.);
    // A real charge and its consequences. No scheduled alarm: begin
    // with an unthreatened school; read back the actual pursuit and turn.
    std::array<int,Life::Sites> Charges{},Recover{},Cover{},Rested{};
    int Paired=0,Grazes=0,Overlaps=0,Stuck=0;
    double Miss=100.,Close=100.;
    A=Initial;
    for(int Frame=1;Frame<=5400;++Frame)
    {
        A.Tick(C,Wave,H,{},Frame/30.,1./30.);
        for(int K=0;K<Life::Sites;++K)
        {
            auto& B=A.Banks[K];
            auto& J=B.Fish[Life::School];
            if(B.Hunt==Life::EHunt::Strike && B.Age==0.)
            {
                ++Charges[K];assert(B.Target>=0 && B.Target<Life::School);
                assert((B.Fish[B.Target].P-J.P).Size()<1.95);
            }
            if(Charges[K] && B.Hunt==Life::EHunt::Recover)++Recover[K];
            int AtRest=0;
            for(int I=0;I<Life::School;++I)
            {
                const auto& F=B.Fish[I];
                if(F.Alarm>.25 && (F.P-B.Shelf).Size()<(B.Home-B.Shelf).Size())++Cover[K];
                AtRest+=F.Alarm<.05;
                const auto Gap=F.P-J.P;
                const double Z=std::abs(F.Z-J.Z);
                if(B.Hunt==Life::EHunt::Strike && I==B.Target && Gap.Size()<1. && F.Alarm>.5)++Paired;
                const auto Nose=Life::FPoint{std::cos(J.Yaw),std::sin(J.Yaw)};
                const auto Side=Gap-Nose*std::clamp(Nose.Dot(Gap),-.17,.17);
                const double Pass=std::hypot(Side.Size(),Z);
                Miss=std::min(Miss,Pass);
                Grazes+=Pass<.09;
                for(int N=0;N<I;++N)
                {
                    const auto& G=B.Fish[N];
                    const double D=std::hypot((G.P-F.P).Size(),G.Z-F.Z);
                    Close=std::min(Close,D);Overlaps+=D<.04;
                }
                Stuck+=F.V.Size()<.001;
            }
            if(AtRest==Life::School && Recover[K])++Rested[K];
        }
    }
    std::printf("closest jack %.3f, school %.3f m; grazes %d, overlaps %d, halted %d; fleeing target %d ticks\n",
        Miss,Close,Grazes,Overlaps,Stuck,Paired);
    for(int K=0;K<Life::Sites;++K)std::printf(" %d: strikes %d, peel %d, cover %d, quiet %d\n",K,Charges[K],Recover[K],Cover[K],Rested[K]);
    assert(Paired>15 && Miss>.09 && Close>.04 && Stuck<1000);
    for(int K=0;K<Life::Sites;++K)assert(Charges[K]>=2 && Recover[K]>60 && Cover[K]>40 && Rested[K]>90);
    Life Reference;
    for(int Rate:{24,60,120})
    {
        A=Initial;
        double ClosestBed=100.,ClosestSea=100.,PeakMove=0.,Farthest=0.;
        int Samples=0;
        std::array<int,Life::Sites> Schools{},Jacks{},Sweeps{};
        double Cpu=0.;
        for(int Frame=1;Frame<=Rate*90;++Frame)
        {
            const double T=double(Frame)/Rate;
            const auto Begin=std::chrono::steady_clock::now();
            A.Tick(C,Wave,H,{},T,1./Rate);
            Cpu+=std::chrono::duration<double>(std::chrono::steady_clock::now()-Begin).count();
            assert(std::abs(A.Time-T)<.034);
            if(Frame%(Rate/6))continue;
            for(int K=0;K<Life::Sites;++K)
            {
                int Alarm=0;
                for(int I=0;I<=Life::School;++I)
                {
                    const auto F=A.Pose(K,I);
                    const auto D=Life::FPoint{std::cos(F.Yaw),std::sin(F.Yaw)}*(F.Length()*.5);
                    assert(std::isfinite(F.Z+F.P.X+F.P.Y+F.Yaw+F.Pitch+F.Roll+F.Effort+F.Stroke));
                    const double Radius=F.Length()*(F.Jack?.218:.161);
                    for(int End=-1;End<=1;++End)
                    {
                        const auto EndPoint=F.P+D*End;
                        const double Z=F.Z+D.Size()*std::sin(F.Pitch)*End;
                        ClosestBed=std::min(ClosestBed,Z+C.Depth(EndPoint.X,EndPoint.Y)-Radius);
                        ClosestSea=std::min(ClosestSea,Wave(EndPoint.X,EndPoint.Y,T)-Z-Radius);
                        ++Samples;
                    }
                    Farthest=std::max(Farthest,(F.P-A.Banks[K].Home).Size());
                    if(F.Jack)Jacks[K]+=F.V.Size()>1.5;
                    else
                    {
                        Schools[K]+=F.Pitch>.11 && F.Alarm<.1;
                        Alarm+=F.Alarm>.42;
                        PeakMove=std::max(PeakMove,F.V.Size());
                    }
                }
                Sweeps[K]+=Alarm>=Life::School/2;
            }
        }
        std::printf("%d Hz: %.1f us/tick, %d clearance probes, min bottom %.4f, surface %.4f m, peak %.2f m/s; range %.2f m\n",
            Rate,Cpu*1.e6/(Rate*90),Samples,ClosestBed,ClosestSea,PeakMove,Farthest);
        for(int K=0;K<Life::Sites;++K)std::printf(" %d: rises %d pursuits %d group alarms %d\n",K,Schools[K],Jacks[K],Sweeps[K]);
        if(Rate==24)Reference=A;
        else for(int K=0;K<Life::Sites;++K)for(int I=0;I<=Life::School;++I)
            assert((A.Pose(K,I).P-Reference.Pose(K,I).P).Size()<.0001);
        assert(ClosestBed>.006 && ClosestSea>.009 && PeakMove>.83 && Farthest<9.);
        for(int K=0;K<Life::Sites;++K)assert(Schools[K]>10 && Jacks[K]>3 && Sweeps[K]>3);
    }
#else
    assert(false && "no independent coastal schools outside the cleaning reef");
#endif
}
