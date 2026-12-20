#pragma once
#include <algorithm>
#include <cmath>
#define LEMURIA_FREIGHT_STAIR 1

namespace Lemuria
{
// In survey metres. At the east wall a dry stair passes below the head of
// the upstream cistern. The slab carries the intake above the lower walk.
struct FFreightStair
{
    static constexpr double Axis=109.29,Top=9.02,Toe=-2.22,Walk=105.06;
    static constexpr double Lip=7.65,Going=.36,Rise=.16,Upper=.32,Height=1.62;
    static constexpr double SouthEnd=-9.93,NorthEnd=10.23;
    static constexpr int Count=24;
    static constexpr double Last=Lip-(Count-1)*Going,Lower=Upper-Count*Rise;
    static constexpr bool Flight(double X){return X>108.45;}
    static constexpr bool Below(double X,double Z){return X>103. && !Flight(X) && Z<-.85;}
    static constexpr bool Separated(double X){return X>102.22;}
    static double Floor(double X,double Y,double Eye)
    {
        if(!Flight(X))return Below(X,Eye)?Lower:Upper;
        return Upper-Rise*std::clamp(std::floor((Lip-Y)/Going)+1.,0.,double(Count));
    }
    static double WalkEye(double X,double Y,double Eye)
    {
        if(!Flight(X))return Height+Floor(X,Y,Eye);
        return Height+Upper-Rise*std::clamp((Lip-Y)/Going+.5,0.,double(Count));
    }
    static bool Free(double X,double Y,double Z)
    {
        if(X<103.58 || X>109.72 || Y<SouthEnd || Y>NorthEnd)return false;
        // Keep the eye on its side of the slab. The flight is behind a
        // continuous cheek, joined only in the two flat turning bays.
        if(std::abs(Z-WalkEye(X,Y,Z))>.24)return false;
        if(X>=108.86)return Y>=-2.95 && Y<=9.79;
        // The turning bay includes the width of the stone cheek itself.
        if(Z<-.85)return (X<=105.58 || (Y>=-2.72 && Y<=-1.72));
        return X>=107.50 && Y>=8.43 && Y<=9.61;
    }
};
}
