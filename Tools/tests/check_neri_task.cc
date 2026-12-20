// Compile with the same headers as the renderer. Optional argument: pose trace path.
#include "WorkRig.h"
#include "FilterRun.h"
#include <cassert>
#include <cstdio>
#include <cmath>
#if __has_include("NeriTask.h")
#include "NeriTask.h"
#else
// Preserve the original walking-only control for the missing performance.
namespace Lemuria {
struct FNeriTask { static void Sample(const FFilterRun& R,double,FWorkerPose& P){P.Walk(R.Step());} };
}
#endif

using namespace Lemuria;
using Job=FFilterRun::EWork;
using V=FWorkerPose::V;
static double dist(V a,V b){return std::hypot(a.X-b.X,a.Y-b.Y,a.Z-b.Z);}
static void record(std::FILE* file,int count,double time,const FFilterRun& r,const FWorkerPose& p)
{
    auto vec=[file](V a){std::fprintf(file," %.11g %.11g %.11g",a.X,a.Y,a.Z);};
    std::fprintf(file,"%d %.8f %d %.9f %.10f %d %d %d %d %.10f",count,time,int(r.Work()),
        r.Age(),r.Progress(),r.Stock(),r.Manifest(),r.Load(),r.Step().Planted,p.Yaw);
    vec(p.Root);
    for(auto a:p.Turn)vec(a);
    for(auto a:p.Prop){std::fprintf(file," %d",int(a.Show));vec(a.At);vec(a.Turn);}
    std::fputc('\n',file);
}
static void route(int count,EDryGardenState garden,std::FILE* file)
{
    FFilterRun r;
    assert(r.Ledger.Meter.Restore(count==2?7:11));
    int seen=0;
    FWorkerPose prev{};
    bool first=true;
    for(int tick=0;tick<=80*120;++tick)
    {
        double time=tick/120.;
        auto s=r.Step();auto job=r.Work();
        FWorkerPose p{},base{};base.Walk(s);FNeriTask::Sample(r,time,p);
        assert(dist(p.Root,base.Root)==0 && p.Yaw==base.Yaw);
        for(int i:{0,1,5,6,7,8,11,12,13,16,17,18,53,54,55,56,57,58,59,60})
            assert(dist(p.Turn[i],base.Turn[i])==0);
        for(int i=0;i<61;++i){
            assert(std::isfinite(dist(p.Turn[i],{})));
            if(!first)assert(dist(p.Turn[i],prev.Turn[i])<12.);
        }
        seen|=1<<int(job);
        bool freight=job>=Job::Bind && job<=Job::Unload;
        assert(p.Prop[0].Show==freight && "missing sling for reserved or loaded work");
        assert(p.Prop[1].Show==freight && p.Prop[2].Show==(freight && count==2));
        if(freight){
            assert(r.Manifest()==count && (job==Job::Bind?r.Stock()>=count:r.Load()==count));
            if(job!=Job::Carry)assert(s.Planted==3);
            if(job==Job::Carry)assert(p.Prop[0].At.Z>1.36);
            for(int i=0;i<=count;++i){
                const auto& a=p.Prop[i];
                if(prev.Prop[i].Show)assert(dist(a.At,prev.Prop[i].At)<.021);
                assert(dist(a.Turn,p.Prop[0].Turn)==0.);
                if(i>0)assert(std::abs(dist(a.At,p.Prop[0].At)-(.022+.046*(i-1)))<1.e-7);
            }
        }
        assert(r.Made()==r.Sent()+r.Stock()+r.Load());
        if(file && (tick%12==0 || job==Job::Lift || job==Job::Bind || job==Job::Unload ||
            ((job==Job::Carry || job==Job::Return) && tick%3==0)))record(file,count,time,r,p);
        if(seen==127 && r.Present()){
            assert(r.Sent()==unsigned(count));
            std::printf("%d delivered / garden %d / home %.5f\n",count,int(garden),time);return;
        }
        first=false;prev=p;r.Tick(1./120.,garden,true);
    }
    assert(false && "no return");
}
int main(int argc,char** argv)
{
    std::FILE* file=argc>1?std::fopen(argv[1],"w"):nullptr;
    assert(argc<=1 || file);
    for(int count:{1,2}){
        route(count,count==1?EDryGardenState::Drained:EDryGardenState::Salted,file);
        route(count,EDryGardenState::Closed,nullptr);
    }
    if(file)assert(std::fclose(file)==0);
}
