// One jar, two rests, and somebody standing in the way. `trace` prints poses.
#include "PorterTask.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <limits>
using namespace Lemuria;
using Run=FPorterRun;
using Task=FPorterTask;
using Job=Run::EWork;

static double Dist(FWorkerPose::V A,FWorkerPose::V B){return std::hypot(A.X-B.X,A.Y-B.Y,A.Z-B.Z);}

struct FWatch
{
    FWorkerPose Old;bool First=true;double Load=0.,Joint=0.,Body=0.;
    void See(const Run& R,double Clock,double H)
    {
        FWorkerPose P;Task::Sample(R,Clock,P);
        assert(P.Prop[0].Show && P.Prop[1].Show && !P.Prop[2].Show && "the jar left the world");
        assert(std::abs(Dist(P.Prop[0].At,P.Prop[1].At)-.022)<1.e-9);
        for(const auto& A:P.Turn)assert(std::isfinite(A.X+A.Y+A.Z));
        assert(P.Root.X>Run::West-.25 && P.Root.X<Run::East+.25 && std::abs(P.Root.Y-Run::Lane)<.30);
        const bool Held=R.Work()==Job::Lift || R.Work()==Job::Carry;
        if(R.Work()==Job::Rest || R.Work()==Job::Take)
        {
            const double X=R.Westbound()?Run::East:Run::West;
            assert(Dist(P.Prop[0].At,{X,Run::Lane+.405,1.326})<1.e-6 && "not on its rest");
        }
        if(!First)
        {
            Load=std::max(Load,Dist(P.Prop[1].At,Old.Prop[1].At)/H);
            Body=std::max(Body,Dist(P.Root,Old.Root)/H);
            assert((Held || R.Work()==Job::Set || Dist(P.Prop[0].At,Old.Prop[0].At)<1.e-6) && "it moved without hands");
            for(int I=0;I<FWorkerPose::Count;++I)Joint=std::max(Joint,Dist(P.Turn[I],Old.Turn[I])/H);
        }
        Old=P;First=false;
    }
};

int main(int argc,char** argv)
{
    const bool Trace=argc>1 && !std::strcmp(argv[1],"trace");
    const double H=1./60.;
    Run R;FWatch W;int Trips=0;bool Side=R.Westbound();double Clock=0.;
    for(int I=0;I<60*120;++I,Clock+=H)
    {
        W.See(R,Clock,H);
        if(R.Westbound()!=Side){Side=R.Westbound();++Trips;}
        if(Trace && I%4==0 && Trips<2)
        {
            const auto& P=W.Old;
            std::printf("%.6f %d %d %d %.9f %.9f %.9f %.9f",Clock,int(R.Work()),int(R.Westbound()),R.Step().Planted,P.Yaw,P.Root.X,P.Root.Y,P.Root.Z);
            for(const auto& A:P.Turn)std::printf(" %.8f %.8f %.8f",A.X,A.Y,A.Z);
            for(int K=0;K<2;++K)std::printf(" %.9f %.9f %.9f %.9f %.9f %.9f",P.Prop[K].At.X,P.Prop[K].At.Y,P.Prop[K].At.Z,P.Prop[K].Turn.X,P.Prop[K].Turn.Y,P.Prop[K].Turn.Z);
            std::printf("\n");
        }
        R.Tick(H,false);
    }
    if(Trace)return 0;
    std::printf("%d trips; load %.2f m/s, body %.2f m/s, joint %.0f deg/s\n",Trips,W.Load,W.Body,W.Joint);
    assert(Trips==4 && W.Load<2.2 && W.Body<1.6 && W.Joint<560.);

    // Step out in front at every moment of the walk. The porter must stop on
    // two soles, stay there exactly, and get to the far rest once it is clear.
    int Stops=0;double Longest=0.;
    for(double At=.1;At<FCarrierStep::Journey;At+=.21)
    {
        Run Q;while(Q.Work()!=Job::Carry)Q.Tick(H,false);
        while(Q.Work()==Job::Carry && Q.Age()<At)Q.Tick(H,false);
        if(Q.Work()!=Job::Carry)break;
        FWatch E;double T=0.;const double Began=Q.Age();
        while(Q.Work()==Job::Carry && !Q.Waiting() && T<4.){E.See(Q,T,H);Q.Tick(H,true);T+=H;}
        if(Q.Waiting())
        {
            ++Stops;Longest=std::max(Longest,Q.Age()-Began);
            assert(Q.Step().Planted==3 && "stopped on one leg");
            const double Held=Q.Age();Q.Tick(300.,true);assert(Q.Age()==Held && "walked through a visitor");
        }
        else assert(At>11. && "never gave way");
        for(int I=0;I<60*20 && Q.Work()==Job::Carry;++I){E.See(Q,T,H);Q.Tick(H,false);T+=H;}
        assert(Q.Work()==Job::Set && "never delivered");
        assert(E.Load<2.2 && E.Joint<560.);
    }
    std::printf("%d stops, longest %.2f s of walk\n",Stops,Longest);
    assert(Stops>=50 && Longest<1.0);

    // An hour away is an hour's work, whatever the step.
    Run A,B;A.Tick(3600.,false);for(int I=0;I<36000;++I)B.Tick(.1,false);
    assert(A.Work()==B.Work() && A.Westbound()==B.Westbound() && std::abs(A.Age()-B.Age())<1.e-5);
    A.Tick(std::numeric_limits<double>::quiet_NaN(),false);A.Tick(-1.,true);
    assert(std::abs(A.Age()-B.Age())<1.e-5);
}
