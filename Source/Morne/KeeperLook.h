#pragma once
#include "Glance.h"
#include "OrenTask.h"
#define LEMURIA_KEEPER_LOOK 1

namespace Lemuria
{
// Only interrupt the pose where the task leaves him free. He keeps the
// blink that lets him feel the stop, and neither hand leaves the line.
class FKeeperLook
{
public:
    bool Attending() const {return Look.Attending();}
    void Tick(const FBrakeRun& Run,double Dt,FWorkSight::FCues C,FWorkerPose& P)
    {
        if(!std::isfinite(Dt) || !(Dt>0.))return;
        C.Occupied=FOrenTask::Occupied(Run);
        C.Job={1.,.11,-.56};C.Track=false;
        Look.Tick(Dt,C);
        // A single angular budget on the resulting pose. Crossfading two
        // independently turning heads doubles the speed when he looks away.
        FWorkerPose Cue=P;
        if(Attending())Look.Pose(Cue);
        constexpr int Joints[]={13,18,55,58,59,60};
        for(int I=0;I<6;++I)
        {
            const int Id=Joints[I];
            if(!Started)Pose[I]=P.Turn[Id];
            const auto Shift=FWorkSight::Minus(Cue.Turn[Id],Pose[I]);
            const double Arc=std::hypot(Shift.X,Shift.Y,Shift.Z);
            const double Limit=Dt*(I<2?83.:I<4?35.:238.);
            Pose[I]=Arc>Limit?FWorkSight::Add(Pose[I],FWorkSight::Scale(Shift,Limit/Arc)):Cue.Turn[Id];
            P.Turn[Id]=Pose[I];
        }
        Started=true;
    }
private:
    FGlance Look;
    FWorkerPose::V Pose[6]={};
    bool Started=false;
};
}
