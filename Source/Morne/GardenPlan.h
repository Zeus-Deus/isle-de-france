#pragma once

namespace Lemuria
{
// In the local survey frame, NOT world metres. The three aisles share
// the existing .32 m paving datum and stay beneath the original vault.
struct FGardenPlan
{
    bool Available=false,LowWater=false;
    static constexpr double Axis=98.25,DoorY=5.60,Upper=1.20,Lower=-4.85;
    static constexpr double DryCross=-6.32,WetCross=-2.,Gallery=101.41;
    static constexpr double GripX=97.70,GripZ=1.54;
    static constexpr double GripY(int Id){return (Id?Lower:Upper)+.23;}
    static constexpr bool Beyond(double X,double Y){return X>97.5 && Y<=4.58;}
    bool Contains(double X,double Y) const
    {
        if(!Available)return false;
        // Clear of the arch cheeks, the open crops, both moving valves
        // and the weighted toe of the shutter. A dry way always exists.
        if(X>=97.78 && X<=98.78 && Y>=2.28 && Y<=4.58)return true;
        if(X>=98.10 && X<=99.22 && Y>=-6.78 && Y<=2.62)return true;
        if(X>=98.10 && X<=101.82 && Y>=-6.78 && Y<=-5.86)return true;
        if(X>=101.00 && X<=101.82 && Y>=-6.78 && Y<=-1.54)return true;
        return LowWater && X>=98.10 && X<=101.82 && Y>=-2.46 && Y<=-1.54;
    }
};
}
