#pragma once
#include "FreightStair.h"
#define LEMURIA_LADEN_FLOOR 1

namespace Lemuria
{
// Inset the ordinary walk for two elbows and a wide clay sling. The two
// straight reaches at the benches let the visitor get square to the slides.
// This only removes room: the actual rock, risers and gate still own passage.
struct FHandRoad
{
    static bool Free(double X,double Y,double Eye)
    {
        using F=FFreightStair;
        if(!std::isfinite(X+Y+Eye) || std::abs(Eye-F::WalkEye(X,Y,Eye))>.24)return false;
        if(X>=109.11 && X<=109.47 && Y>=-2.40 && Y<=9.20)return true;
        if(X<104.07 || X>109.47)return false;
        if(Eye<-.85)
        {
            if(std::abs(Y-F::Toe)<=.19)return true;
            if(Y< -9.60 || Y>9.67)return false;
            return X<=105.19 || (X<=105.51 && std::abs(Y+8.86)<=.22);
        }
        if(std::abs(Y-F::Top)<=.23)return true;
        return Y>=-9.85 && Y<=9.94 && (X<=104.84 || (X<=105.19 && std::abs(Y-.12)<=.25));
    }
};
}
