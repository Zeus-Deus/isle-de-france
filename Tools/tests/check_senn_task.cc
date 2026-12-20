// Print the actual survey poses for independent skin and packet checks.
#include "WorkRig.h"
#include "Shares.h"
#include <cassert>
#include <cstdio>
#if __has_include("SennTask.h")
#include "SennTask.h"
#endif
using namespace Lemuria;
using Vec = FWorkerPose::V;
static FWorkerPose Pose(const FShares& M, double T)
{
    FWorkerPose P{};
#if __has_include("SennTask.h")
    FSennTask::Sample(M,T,P);
#else
    (void)M; (void)T;
#endif
    assert(P.Prop[0].Show && "No measure retained by Senn");
    assert(!P.Prop[1].Show && !P.Prop[2].Show);
    assert(P.Root.X>106.41 && P.Root.Y<-4.37 && P.Root.Z==.32 && P.Yaw==180.);
    for(int I=0;I<P.Count;++I)
    {
        const Vec V=P.Turn[I];
        assert(std::isfinite(V.X+V.Y+V.Z));
        if(I<2 || (I>=5 && I<=8) || (I>=11 && I<=13) || (I>=16 && I<=18) || I>=53)
            assert(V.X==0 && V.Y==0 && V.Z==0);
    }
    return P;
}
static void Print(Vec V){std::printf(" %.12g %.12g %.12g",V.X,V.Y,V.Z);}
static double Dist(Vec A,Vec B){return std::hypot(A.X-B.X,A.Y-B.Y,A.Z-B.Z);}
// With an extra argument emit the recovery envelope for every possible
// interrupt beat, including the last one before the charge lands.
int main(int Argc,char**)
{
    if(Argc==2)
    {
        for(int Stop=FShares::Hz;Stop<FShares::Drop;++Stop)
        {
            FShares Miss;
            Miss.Tick(Stop/double(Miss.Hz),true);
            for(int Step=0;Step<=108;++Step)
            {
                const auto P=Pose(Miss,Miss.Elapsed());
                std::printf("%d %d %.12g",Stop,Step,Miss.Bowl());
                Print(P.Prop[0].At);Print(P.Prop[0].Turn);std::puts("");
                Miss.Tick(1./Miss.Hz,false);
            }
            assert(Miss.Abandoned()==1 || Miss.Elapsed()<9.);
            assert(!Miss.Landed() && Miss.Bowl()==0.);
        }
        return 0;
    }
    FShares M;
    for(int I=0;I<=M.Period;++I)
    {
        const double T=I/double(M.Hz);
        const auto P=Pose(M,T);
        const auto Q=Pose(M,T+211.3);
        assert(Dist(P.Prop[0].At,Q.Prop[0].At)<1.e-8 && Dist(P.Prop[0].Turn,Q.Prop[0].Turn)<1.e-8);
        std::printf("%.12g %.12g",T,M.Bowl());Print(P.Root);Print(P.Prop[0].At);Print(P.Prop[0].Turn);
        for(Vec V:P.Turn) Print(V);
        std::puts("");
        M.Tick(1./M.Hz,true);
    }
    // A withdrawn supply must not trigger the inspection lift after recovery.
    for(int Stop:{120,790,953,1047,1065,1079})
    {
        FShares Dry,Miss;
        Dry.Tick(10.55,false);
        Miss.Tick(Stop/120.,true); Miss.Tick(10.55-Stop/120.,false);
        const auto A=Pose(Dry,10.55), B=Pose(Miss,10.55);
        assert(!Dry.Landed() && !Miss.Landed() && Miss.Bowl()==0.);
        assert(Dist(A.Prop[0].At,B.Prop[0].At)<1.e-8);
        FShares Full; Full.Tick(10.55,true);
        assert(Dist(A.Prop[0].At,Pose(Full,10.55).Prop[0].At)>.035);
    }
    for(int Rate:{24,30,60,90,144})
    {
        FShares A;
        for(int I=0;I<=Rate*48;++I)
        {
            const double T=I/double(Rate);
            FShares B; B.Tick(T,true);
            const auto P=Pose(A,T),Q=Pose(B,T);
            assert(Dist(P.Prop[0].At,Q.Prop[0].At)<1.e-9 && Dist(P.Prop[0].Turn,Q.Prop[0].Turn)<1.e-8);
            for(int J=0;J<P.Count;++J) assert(Dist(P.Turn[J],Q.Turn[J])<1.e-8);
            A.Tick(1./Rate,true);
        }
    }
}