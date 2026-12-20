#include "CarrierStep.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#if __has_include("WorkRig.h")
#include "WorkRig.h"
#endif

// The figure and its carried parts must use the same local axes and origin.
int main()
{
#ifndef LEMURIA_WORK_RIG
    assert(false && "the walk has no binding to the loaded skeleton");
#else
    using namespace Lemuria;
    assert(FWorkerPose::Count==61);
    for(int I=0;I<FWorkerPose::Count;++I)
    {
        const char* Key=FWorkerPose::Bone[I];assert(Key && Key[0]);
        for(int J=0;J<I;++J)assert(std::strcmp(Key,FWorkerPose::Bone[J]));
    }
    for(int J=0;J<2;++J)for(int I=0;I<=715;++I)
    {
        auto A=FCarrierStep::Sample(I*.02,J!=0);
        FWorkerPose P;P.Walk(A);
        assert(P.Root.X==A.X && P.Root.Y==A.Y && P.Root.Z==A.Z && P.Yaw==A.Yaw);
        auto Same=[&](int Id,const char* Name,FCarrierStep::FAngle Angle){
            assert(!std::strcmp(FWorkerPose::Bone[Id],Name));
            assert(P.Turn[Id].X==Angle.X && P.Turn[Id].Y==Angle.Y && P.Turn[Id].Z==Angle.Z);
        };
        Same(1,"pelvis",A.Pelvis);Same(5,"thigh_l",A.Thigh[0]);Same(6,"thigh_r",A.Thigh[1]);
        Same(7,"calf_l",A.Calf[0]);Same(8,"calf_r",A.Calf[1]);
        Same(11,"foot_l",A.Foot[0]);Same(12,"foot_r",A.Foot[1]);
        Same(16,"ball_l",A.Ball[0]);Same(17,"ball_r",A.Ball[1]);
        Same(18,"head",{});Same(60,"eye_l",{});
        for(auto& Attachment:P.Prop)assert(!Attachment.Show);
    }
    std::puts("Both legs, neutral gaze, loose props and a single root identity.");
#endif
}
