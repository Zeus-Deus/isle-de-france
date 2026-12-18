#pragma once
#include <algorithm>

namespace Lemuria
{
// Reach in the toggle frame. Along the palm normal, each contact skin is
// clear for its whole interval in mm. Both itineraries share the endpoints.
struct FPullHand
{
    static constexpr double Arrive=.18,Beat=.07,Lock=Arrive+3.*Beat;
    // One whole maximum player tick on either side of the loaded motion.
    static constexpr double Wind=Lock+.07,Unlock=.89,Free=Unlock+3.*Beat,End=Free+.19;
    int Skin;
    double Mm;
    static FPullHand Pose(double Age)
    {
        if(Age<Arrive || Age>=Free)return {0,15.};
        if(Age>=Lock && Age<=Unlock)return {4,0.};
        const double U=std::clamp((Age<Lock?Age-Arrive:Free-Age)/Beat,0.,3.);
        const int J=std::min(2,int(U));
        const double D[]={15.,12.,6.,0.},Slope[]={0.,-4.,-6.,0.};
        const double F=U-J;
        return {J+1,D[J]+(D[J+1]-D[J])*F*F*(3.-2.*F)+F*(1.-F)*((1.-F)*Slope[J]-F*Slope[J+1])};
    }
};
}
