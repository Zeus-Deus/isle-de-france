// Trace both dressed workers against actual bind pivots (metres). Feed this
// to check_sightline.py, which independently projects both cornea axes.
#include "Glance.h"
#include "NeriTask.h"
#include "SennTask.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#if __has_include("WorkSight.h")
#include "WorkSight.h"
#endif
using namespace Lemuria;
using V=FWorkerPose::V;
using Job=FFilterRun::EWork;

static void Three(V A){std::printf(" %.10g %.10g %.10g",A.X,A.Y,A.Z);}
int main(int argc,char** argv)
{
    assert(argc==2);
    for(int id:{0,1})
    {
        std::ifstream f(std::string(argv[1])+(id?"/SK_Neri.bin":"/SK_Senn.bin"),std::ios::binary);
        char magic[4];int head[3]={};f.read(magic,4);f.read(reinterpret_cast<char*>(head),12);
        assert(f && !std::memcmp(magic,"WRK1",4) && head[2]==61);
        V offsets[61],points[61];
        for(int i=0;i<61;++i)
        {
            char label[32];int parent;float xyz[3];
            f.read(label,32);f.read(reinterpret_cast<char*>(&parent),4);f.read(reinterpret_cast<char*>(xyz),12);
            assert(f && parent==FWorkerPose::Parent[i] && !std::strcmp(label,FWorkerPose::Bone[i]));
            points[i]={xyz[0],xyz[1],xyz[2]};V d=parent<0?V{}:points[parent];
            offsets[i]={points[i].X-d.X,points[i].Y-d.Y,points[i].Z-d.Z};
        }
        assert(offsets[59].Y>0 && offsets[60].Y<0);
        for(int hz:{15,30,60,165})for(int count:{1,2})
        {
            FFilterRun run;FGlance look(id!=0);assert(run.Ledger.Meter.Restore(count==1?11:7));
            for(int n=0;n<=(id?72:24)*hz;++n)
            {
                FWorkerPose pose{};const double t=double(n)/hz;
                if(id)FNeriTask::Sample(run,run.Clock(),pose);else FSennTask::Sample(run.Ledger.Meter,run.Clock(),pose);
                auto c=id?FGlance::Carrier(run):FGlance::Measure(run.Ledger);
                const V guest=id?V{105.,-1.49,1.94}:V{105.,-4.01,1.94};
                c.Near=t>=1. && t<5.;c.Tap=n==hz*3;
#if __has_include("WorkSight.h")
                FWorkSight::Fit(c,run,pose,offsets,id!=0,guest);
#else
                c.Guest={1.7,id?-1.63:-.78,id?-.07:.08};
#endif
                const FWorkerPose hands=pose;
                look.Tick(1./hz,c);look.Pose(pose);
                for(int i=0;i<53;++i)if(i!=13 && i!=18)assert(std::memcmp(&hands.Turn[i],&pose.Turn[i],sizeof(V))==0);
                if(c.Occupied)assert(!look.Attending());
                if(t<6. || (!id && t<12.) || (id && t>=35. && t<59.))
                {
                    std::printf("%d %d %d %.10g %d %.10g %.10g %d %d %.10g",id,hz,count,t,int(run.Work()),run.Age(),run.Progress(),int(look.Attending()),int(c.Occupied),pose.Yaw);
                    Three(pose.Root);Three(guest);
                    for(int i:{1,2,3,4,13,18,53,54,59,60})Three(pose.Turn[i]);
                    for(auto prop:pose.Prop){std::printf(" %d",int(prop.Show));Three(prop.At);Three(prop.Turn);}
                    std::puts("");
                }
                run.Tick(1./hz,EDryGardenState::Closed,true);
            }
        }
    }
}
