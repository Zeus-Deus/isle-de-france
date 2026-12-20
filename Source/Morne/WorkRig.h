#pragma once
#include "CarrierStep.h"
#define LEMURIA_WORK_RIG 1

namespace Lemuria
{
// Turns are parent-local rotation vectors, in degrees. Origins and loose
// tools use survey metres. Only the renderer applies the court frame.
struct FWorkerPose
{
    using V=FCarrierStep::FAngle;
    struct FRigid {V At,Turn;bool Show=false;};
    static constexpr int Count=61;
    inline static constexpr const char* Bone[Count]={
        "Root","pelvis","spine_01","spine_02","spine_03","thigh_l",
        "thigh_r","calf_l","calf_r","clavicle_l","clavicle_r","foot_l",
        "foot_r","neck_01","upperarm_l","upperarm_r","ball_l","ball_r",
        "head","lowerarm_l","lowerarm_r","hand_l","hand_r","index_01_l",
        "index_01_r","index_02_l","index_02_r","index_03_l","index_03_r","middle_01_l",
        "middle_01_r","middle_02_l","middle_02_r","middle_03_l","middle_03_r","pinky_01_l",
        "pinky_01_r","pinky_02_l","pinky_02_r","pinky_03_l","pinky_03_r","ring_01_l",
        "ring_01_r","ring_02_l","ring_02_r","ring_03_l","ring_03_r","thumb_01_l",
        "thumb_01_r","thumb_02_l","thumb_02_r","thumb_03_l","thumb_03_r","lid_upper_r",
        "lid_lower_r","brow_r","lid_upper_l","lid_lower_l","brow_l","eye_r",
        "eye_l"
    };
    inline static constexpr int Parent[Count]={
        -1,0,1,2,3,1,1,5,6,4,4,7,8,4,9,10,11,12,13,14,15,19,20,
        21,22,23,24,25,26,21,22,29,30,31,32,21,22,35,36,37,38,
        21,22,41,42,43,44,21,22,47,48,49,50,18,18,18,18,18,18,18,18
    };
    V Turn[Count]={};
    V Root;
    double Yaw=180.;
    FRigid Prop[3]={};

    void Walk(const FCarrierStep& S)
    {
        Root={S.X,S.Y,S.Z};Yaw=S.Yaw;Turn[1]=S.Pelvis;
        for(int I=0;I<2;++I)
        {
            Turn[5+I]=S.Thigh[I];Turn[7+I]=S.Calf[I];
            Turn[11+I]=S.Foot[I];Turn[16+I]=S.Ball[I];
        }
    }
};
}
