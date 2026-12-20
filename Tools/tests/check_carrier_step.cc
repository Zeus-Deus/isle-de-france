// Standalone C++17 regression. The missing-header control must fail on behavior.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <limits>

#ifdef NDEBUG
#error Build this check with assertions enabled
#endif

#if __has_include("CarrierStep.h")
#include "CarrierStep.h"
using Step = Lemuria::FCarrierStep;
#else
struct Step
{
    struct FAngle { double X=0., Y=0., Z=0.; };
    double X=106.92, Y=-3.12, Z=.32, Yaw=180.;
    FAngle Pelvis, Thigh[2], Calf[2], Foot[2], Ball[2];
    double Swing=0.;
    int Planted=3;
    static constexpr double Journey=13.;
    static Step Sample(double, bool Returning)
    {
        Step Pose;
        if (Returning) Pose.Y=5.98;
        return Pose;
    }
};
#endif

static void CheckCrossing(bool Back)
{
    const Step A=Step::Sample(0., Back);
    const Step B=Step::Sample(Step::Journey, Back);
    assert(A.X==106.92 && A.Y==(Back ? 5.98 : -3.12));
    assert(B.Y==(Back ? -3.12 : 5.98) && "must reach the opposite handoff");
    assert(B.X==A.X && A.Yaw==180. && B.Yaw==180. && B.Z==A.Z);
    assert(A.Planted==3 && B.Planted==3 && A.Swing==0. && B.Swing==0.);
    const Step Mid=Step::Sample(Step::Journey*.5, Back);
    assert(std::abs(Mid.Yaw-(Back ? 270. : 90.))<6. && std::abs(Mid.Y-1.43)<.6);
}

// Optional raw rows for the offline FK check. All columns are doubles:
// Hz, direction, time, root xyz, yaw, swing, support mask, nine rotation vectors.
using Row=std::array<double,36>;
static Row Frame(int Hz, bool Back, double Time)
{
    const Step S=Step::Sample(Time,Back);
    Row A={double(Hz),double(Back),Time,S.X,S.Y,S.Z,S.Yaw,S.Swing,double(S.Planted)};
    int I=9;
    for (auto R : {S.Pelvis,S.Thigh[0],S.Thigh[1],S.Calf[0],S.Calf[1],
                   S.Foot[0],S.Foot[1],S.Ball[0],S.Ball[1]})
    {
        A[I++]=R.X;
        A[I++]=R.Y;
        A[I++]=R.Z;
    }
    return A;
}

static bool Same(const Row& A, const Row& B)
{
    return std::equal(A.begin()+3,A.end(),B.begin()+3);
}

static void Check(int Hz, bool Back, std::FILE* File)
{
    constexpr double End=Step::Journey;
    Row Old=Frame(Hz,Back,0.);
    const Row Stop=Frame(Hz,Back,End);
    assert(Same(Old,Frame(Hz,Back,-1.)) && Same(Old,Frame(Hz,Back,std::nan(""))));
    assert(Same(Old,Frame(Hz,Back,-std::numeric_limits<double>::infinity())));
    assert(Same(Stop,Frame(Hz,Back,std::numeric_limits<double>::infinity())));
    const Row Launch=Frame(Hz,Back,.00001), Settle=Frame(Hz,Back,End-.00001);
    for (int I=3; I<36; ++I)
    {
        assert(std::abs(Launch[I]-Old[I])<1.e-6);
        assert(std::abs(Settle[I]-Stop[I])<1.e-6);
    }
    assert(Same(Stop,Frame(Hz,!Back,0.)));
    int Steps=0, Last=0;
    double Speed=0., Rate=0., Joint=0., LastChange=0., Low=0., High=0.;
    for (int I=0; I<=int(std::ceil(Hz*End)); ++I)
    {
        const double T=std::min(double(I)/Hz,End);
        const Row A=Frame(Hz,Back,T);
        if (File)
        {
            const auto Written=std::fwrite(A.data(),sizeof(double),A.size(),File);
            assert(Written==A.size());
        }
        for (double D : A) assert(std::isfinite(D));
        assert(A[3]>106.70 && A[3]<107.20 && A[4]>-3.31 && A[4]<6.17);
        assert(A[5]>.23 && A[5]<.33 && std::abs(A[7])<=1.);
        assert(A[8]>=1. && A[8]<=3.);
        for (int K : {20,23,26,29}) assert(std::abs(A[K])<18.); // knee and ankle twist
        if (I%7==0)
        {
            // Paused simulation, then an unrelated seek, then resume.
            assert(Frame(Hz,Back,T)==A);
            assert(Frame(Hz,!Back,End-T)[8]!=0.);
            assert(Frame(Hz,Back,T)==A);
        }
        if (A[8]!=Old[8])
        {
            assert(T-LastChange>.06 && (A[8]==3. || Old[8]==3.));
            LastChange=T;
            if (A[8]!=3.)
            {
                assert(A[8]!=Last);
                Last=int(A[8]);
                ++Steps;
            }
        }
        Low=std::min(Low,A[7]);
        High=std::max(High,A[7]);
        if (T>Old[2])
        {
            auto D=[&](int K) { return (A[K]-Old[K])/(T-Old[2]); };
            Speed=std::max(Speed,std::hypot(D(3),D(4),D(5)));
            Rate=std::max(Rate,std::abs(D(6)));
            for (int J=9; J<36; J+=3)
                Joint=std::max(Joint,std::hypot(D(J),D(J+1),D(J+2)));
            assert(std::abs(D(7))<8.);
        }
        Old=A;
    }
    assert(Same(Old,Stop));
    for (int I=1; I<=5*Hz; ++I) assert(Same(Stop,Frame(Hz,Back,End+double(I)/Hz)));
    std::printf("%3d Hz back=%d steps=%d peak m/s=%.4f yaw=%.2f joint=%.2f deg/s\n",
                Hz,int(Back),Steps,Speed,Rate,Joint);
    assert(Steps>=18 && Steps<=28 && "must alternate planted shoes through the traversal");
    assert(Low<-.75 && High>.75 && Speed<1.38 && Rate<150. && Joint<520.);
}

int main(int Argc, char** Argv)
{
    static_assert(Step::Journey>=10. && Step::Journey<=16.);
    CheckCrossing(false);
    CheckCrossing(true);
    // A little more deliberation on the return turn, not mirrored timing.
    const Step Out=Step::Sample(1.45,false), In=Step::Sample(1.45,true);
    assert(std::abs(Out.Yaw+In.Yaw-360.)>2.);
    std::FILE* File=Argc==2 ? std::fopen(Argv[1],"wb") : nullptr;
    assert(Argc==1 || File);
    for (int Hz : {15,24,30,40,60,90,120,165})
    {
        Check(Hz,false,File);
        Check(Hz,true,File);
    }
    if (File && std::fclose(File)!=0) return 1;
}