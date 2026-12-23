// Standalone. Emit poses without a renderer or gaze controller.
#include "WorkRig.h"
#include <cassert>
#include <cstdio>
#include <vector>
#if __has_include("IriTask.h")
#include "IriTask.h"
using namespace Lemuria;
using Job=FIriTask;
using V=FWorkerPose::V;
static std::vector<double> Sample(double Phase,double Clock)
{
    FWorkerPose P;
    P.Prop[1].Show=true;
    P.Turn[1]={90.,0.,0.};
    Job::Sample(Phase,Clock,P);
    assert(P.Prop[0].Show && !P.Prop[1].Show && !P.Prop[2].Show);
    std::vector<double> Data;
    auto Put=[&](V A){Data.push_back(A.X);Data.push_back(A.Y);Data.push_back(A.Z);};
    Put(P.Root);Data.push_back(P.Yaw);Put(P.Prop[0].At);Put(P.Prop[0].Turn);
    for(int I=0;I<P.Count;++I)
    {
        const V T=P.Turn[I];
        if(I==13 || I==18 || I>=53)assert(T.X==0. && T.Y==0. && T.Z==0.);
        Put(T);
    }
    for(double X:Data)assert(std::isfinite(X));
    return Data;
}
int main()
{
    assert(Job::Duration>=7. && Job::Duration<=10.);
    assert(!Job::Occupied(0.) && Job::Occupied(.5) && !Job::Occupied(1.));
    for(double C:{0.,1.4,177.})
    {
        const auto Start=Sample(0.,C);
        assert(Start==Sample(1.,C) && Start==Sample(-1.,C) && Start==Sample(2.,C));
        assert(Start[4]==98.76 && Start[6]==1.26 && Start[7]==0. && Start[8]==0. && Start[9]==0.);
        assert(Sample(.5,C)[6]>1.39);
    }
    assert(Sample(0.,0.)!=Sample(0.,1.));
    constexpr int N=360;
    for(int I=0;I<=N;++I)
    {
        const double Phase=I/double(N);
        std::printf("%.17g %d",Phase,int(Job::Occupied(Phase)));
        for(double X:Sample(Phase,Phase*Job::Duration))std::printf(" %.17g",X);
        std::puts("");
    }
}
#else
int main(){assert(false && "missing Iri hand-weighing action");}
#endif
