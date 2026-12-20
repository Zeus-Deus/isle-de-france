#pragma once
#include "BrakeRun.h"
#include "WorkRig.h"
#define LEMURIA_LIVE_TRANSFER 1

namespace Lemuria
{
// Only the sling changes hands. At the top its origin, half turn and both
// seating faces are exactly those of the last frame of the carrier's pose.
struct FBrakeRig
{
    using V=FWorkerPose::V;
    static constexpr double Axle=2.50,Radius=.32,Knot=.069,RopeX=105.959;
    static constexpr double Mid=(FBrakeRun::BedY+FBrakeRun::RingsY)*.5;
    V Tray,Rings,Finger,Hatch,Ceramic[3];
    bool Show[3]={};
    double Left=0.,Right=0.,Turn=0.,Shoe=0.;

    // The carrier lets go before a new sling comes out of the near hood.
    // Keep using her three actual pieces, never an overlapping second set.
    bool Take(FWorkerPose& Carrier) const
    {
        if(!Show[0])return false;
        for(int I=0;I<3;++I)Carrier.Prop[I]={Ceramic[I],{0.,0.,180.},Show[I]};
        return true;
    }

    static FBrakeRig Pose(const FBrakeRun& Run)
    {
        FBrakeRig R;
        R.Tray={Run.BedX,Run.BedY,Run.Deck()};
        R.Rings={Run.BedX,Run.RingsY,Run.Counter()};
        R.Left=Axle-R.Tray.Z-Knot;R.Right=Axle-R.Rings.Z-Knot;
        R.Turn=(Run.Head-R.Tray.Z)/Radius;
        R.Shoe=.036*Run.Shoe();
        const double X=Run.BedX+Run.Chute*Run.Transfer();
        R.Finger={X,Run.BedY,Run.Foot};
        R.Hatch={106.722,Run.BedY,Run.Foot+.205*Run.Vent()};
        for(int I=0;I<3;++I)
        {
            R.Ceramic[I]={X,Run.BedY,R.Tray.Z+(I?.022+.046*(I-1):0.)};
            R.Show[I]=Run.Cargo()>0 && I<=Run.Cargo();
        }
        return R;
    }
};
}
