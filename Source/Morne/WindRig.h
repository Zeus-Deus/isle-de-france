#pragma once
#include "RindAir.h"
#define LEMURIA_LIVE_GANTRY 1
#define LEMURIA_EAST_DRAUGHT 1

namespace Lemuria
{
// Forward pickup, not a cable through the hood. A pair of guides nests
// as the drawer rises. Each guide retains the same length and wall section.
struct FWindRig
{
    struct V {double X,Y,Z;};
    static constexpr int Count=6;
    static constexpr double Beam=2.92,Radius=.036,Sleeve=.306,Spread=.217;
    V Tray,Head,Hub,Sail;
    double Roll,Turn,Intake,Tell;
    static constexpr double Travel=.052;
    static constexpr V Pivot{83.175,FWindShift::Lane,2.795};
    double Tube(int I) const
    {
        return Beam-Sleeve+(Tray.Z-.033-(Beam-Sleeve))*I/(Count-1);
    }
    static constexpr double Size(int I)
    {
        double Ratio=1.;
        for(int J=0;J<I;++J)Ratio*=.82;
        return Ratio;
    }
    static FWindRig Pose(const FRindAir& Air)
    {
        using W=FWindShift;
        const auto D=Air.Basket.Pose();
        const double X=D.X+.255;
        // The last length of track raises a sliding register. A patched
        // strip of the ward's linen blows out only while that register is
        // open. Follow the actual travel and drying, not a local timer.
        const double U=std::clamp(1.-(W::East-D.X)/.62,0.,1.);
        const double Open=U*U*(3.-2.*U);
        const double Pulse=Air.Basket.Dose();
        const double Twitch=Open>0.?Open*(.47+.107*std::sin(12.8*Pulse)+.054*std::sin(23.1*Pulse)):0.;
        return {{D.X,W::Lane,D.Z},{X,W::Lane,Beam},{X,W::Lane,3.+Radius},
                {74.985-W::Setback,-14.01,2.214},(D.X-W::Home)/Radius,Air.Wheel(),Open,Twitch};
    }
};
}
