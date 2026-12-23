// Kept waiting, Tavi looks at the person in the way, through his own neck and eyes.
// usage: check_porter_gaze BIND     (61 rows of parent-local pivots, metres)
#include "PorterTask.h"
#include "Glance.h"
#include <cassert>
#include <cstdio>
#include <fstream>
using namespace Lemuria;
using S=FWorkSight;using V=S::V;using Task=FPorterTask;

static double Miss(const FWorkerPose& P,const V (&Bind)[FWorkerPose::Count],int Eye,V Point)
{
    V Ray=S::Relative(P,Bind,Point);
    Ray=S::Minus(S::Inverse(P.Turn[13],Ray),Bind[18]);
    Ray=S::Minus(S::Inverse(P.Turn[18],Ray),Bind[59+Eye]);
    Ray=S::Inverse(P.Turn[59+Eye],Ray);
    return 57.29577951308232*std::atan2(std::hypot(Ray.Y,Ray.Z),Ray.X);
}

int main(int argc,char** argv)
{
    assert(argc==2);
    V Bind[FWorkerPose::Count];std::ifstream File(argv[1]);
    for(auto& B:Bind)File>>B.X>>B.Y>>B.Z;
    assert(File);
    for(double Aside:{-.45,-.2,0.,.2,.45})
    {
        FPorterRun Run;FGlance Look(true);const double H=1./60.;
        double Clock=0.,Held=0.,On=0.,Worst=0.;
        for(int I=0;I<60*60;++I)
        {
            const V Guest{48.,FPorterRun::Lane+Aside,1.91};
            Run.Tick(H,Task::InWay(Run,Guest.X,Guest.Y));Clock+=H;
            FWorkerPose P;Task::Sample(Run,Clock,P);
            FGlance::FCues C;C.Near=std::hypot(Guest.X-P.Root.X,Guest.Y-P.Root.Y)<3.6;
            S::Guest(C,P,Bind,Guest);C.Occupied=Run.Work()!=FPorterRun::EWork::Rest && !Run.Waiting();
            V Mark;
            if(Task::Focus(Run,P,Mark)){C.Job=S::Relative(P,Bind,Mark);C.Track=true;}
            else if(Task::Asking(Run,Clock) && C.Guest.X>.12){C.Job=C.Guest;C.Track=true;}
            else C.Job={1.6,.05*std::sin(.83*Clock),-.24};
            Look.Tick(H,C);Look.Pose(P);
            if(!Run.Waiting()){continue;}
            Held+=H;
            const double M=.5*(Miss(P,Bind,0,Guest)+Miss(P,Bind,1,Guest));
            On+=M<3.?H:0.;Worst=std::max(Worst,M);
        }
        std::printf("aside %+.2f m: kept waiting %.1f s, looking at the visitor %.0f%%, worst %.0f deg\n",Aside,Held,100.*On/Held,Worst);
        assert(Held>20.);assert(On/Held>.65 && "he looks past whoever is in the way");assert(On/Held<.97 && "he stares");
    }
}
