// Two trips, one piece of fruit. Print sampled poses for the skin check.
#include "SuriTask.h"
#include <cassert>
#include <cstdio>
#include <cstring>
using namespace Lemuria;

int main(int argc,char** argv)
{
    const bool Trace=argc>1 && !std::strcmp(argv[1],"trace");
    using T=FSuriTask;
    FWorkerPose P,Old;
    const double H=1./60.;
    double Fast=0.,Bone=0.;
    int Held=0;
    for(int I=0;I<=int(2*T::Period/H);++I)
    {
        const double Clock=I*H;
        T::Sample(Clock,P);
        const auto& B=P.Prop[0];
        assert(B.Show && std::isfinite(B.At.X+B.At.Y+B.At.Z+B.Turn.X+B.Turn.Y+B.Turn.Z));
        for(const auto& A:P.Turn)assert(std::isfinite(A.X+A.Y+A.Z) && std::hypot(A.X,A.Y,A.Z)<150.);
        if(I)
        {
            // No teleport at a grasp, a release or the end of the round.
            const auto& O=Old.Prop[0];
            const double V=std::hypot(B.At.X-O.At.X,B.At.Y-O.At.Y,B.At.Z-O.At.Z)/H;
            Fast=std::max(Fast,V);assert(V<1.25 && "the fruit jumped");
            if(!T::Holding(Clock) && !T::Holding(Clock-H))assert(V==0. && "it moved without a hand");
            for(int J=0;J<FWorkerPose::Count;++J)
            {
                const auto& A=P.Turn[J];const auto& C=Old.Turn[J];
                const double R=std::hypot(A.X-C.X,A.Y-C.Y,A.Z-C.Z)/H;
                Bone=std::max(Bone,R);assert(R<430. && "a joint snapped");
            }
        }
        Held+=T::Holding(Clock);Old=P;
        if(Trace && I%6==0 && Clock<=T::Period)
        {
            std::printf("%.6f %d %.9f %.9f %.9f %.9f",Clock,int(T::Holding(Clock)),P.Root.X,P.Root.Y,P.Root.Z,P.Yaw);
            std::printf(" %.9f %.9f %.9f %.9f %.9f %.9f",B.At.X,B.At.Y,B.At.Z,B.Turn.X,B.Turn.Y,B.Turn.Z);
            for(const auto& A:P.Turn)std::printf(" %.8f %.8f %.8f",A.X,A.Y,A.Z);
            std::printf("\n");
        }
    }
    assert(Held>1200);
    T::Sample(NAN,P);assert(std::isfinite(P.Root.X));
    if(!Trace)std::printf("fruit %.2f m/s, joint %.0f deg/s, %d held frames over two rounds\n",Fast,Bone,Held);
}
