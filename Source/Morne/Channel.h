#pragma once
#include "Boarding.h"

namespace Lemuria
{
// Off soundings the only support before the first tread is the water.
// Blend into the same ladder solution once the trailing knee is clear.
struct FChannel
{
    static constexpr double Pickup=-201.;
    static constexpr double Eye=16.2;
    static double Flotation(double T,double Level)
    {
        // The lowest rung gives way to the moving surface. At the end
        // the eye and both unloaded feet share the swimmer's freeboard.
        return 100.*Level*(1.-FBoarding::Ease(0.,1.52,T));
    }
    static FBoarding::FSeat Seat(double T)
    {
        using B=FBoarding;
        auto P=B::At(T,-84.);
        if(T>=2.)return P;
        const double Rise=B::Ease(.02,1.53,T);
        const double Approach=B::Ease(0.,1.61,T);
        P.EyeY=B::Mix(Pickup+17.,P.EyeY,Approach);
        P.Y=B::Mix(Pickup,P.Y,Approach);
        P.HipY=B::Mix(Pickup-9.,P.HipY,Approach);
        P.HipZ=B::Mix(Eye-65.,P.HipZ,Rise);
        P.EyeZ=B::Mix(Eye,P.EyeZ,Rise);
        P.Z=B::Mix(Eye-146.,P.Z,Rise);
        P.Load=B::Ease(.84,1.93,T);
        for(int I=0;I<2;++I)
        {
            auto& Foot=P.Foot[I];
            // First take a rung with the ball of the foot. The other heel
            // sweeps back below the body and never bears on the open sea.
            if(T>=.92+I)continue;
            if(!I)
            {
                // One clean sweep rather than a cross-fade into the moving
                // shore shoe; two successive eases fold the knee too far.
                Foot.Y=B::Mix(Pickup-32.,-134.8,B::Ease(0.,.916,T));
                Foot.Z=B::Mix(Eye-147.,-32.9,B::Ease(.11,.78,T))-8.*B::Ease(.793,.916,T);
                Foot.Moving=true;continue;
            }
            const double Draw=B::Ease(.63,1.89,T);
            // Until the ball comes over the tread the unloaded foot is
            // carried by the rising pelvis. It cannot stay at its exit height.
            Foot.Y=B::Mix(P.HipY-23.,Foot.Y,Draw);
            Foot.Z=B::Mix(P.HipZ-82.,Foot.Z,Draw);
            const double Gap=Foot.Y-P.HipY;
            Foot.Z=std::max(Foot.Z,P.HipZ-10.-std::sqrt(std::max(0.,82.63*82.63-Gap*Gap)));

            Foot.Moving=true;
        }
        return P;
    }
};
}
