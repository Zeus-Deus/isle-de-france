#pragma once
#include "Boarding.h"
#include "Sluice.h"
#include "GardenPlan.h"
#include "GlassRow.h"
#include "RunSight.h"
#include "WardDesk.h"

namespace Lemuria
{
// One spot. The broad setting is for inspection; at arm's length the
// glazed returns would otherwise receive the full street-search intensity.
struct FWorkLight
{
    double Lumens=2140.,Outer=6.,Rake=0.;
    static FWorkLight Meter(bool Under,double X,double Y,double Z)
    {
        if(!Under || X<=-3.)return {};
        using B=FBoarding;
        // On the far side of the race these chainages belong to people
        // at work, not the water below. Broaden the spot over the peel.
        if(FGlassRow::Beside(X,Y))
        {
            const double Board=1.-B::Ease(1.25,3.54,std::hypot(X-98.76,Y+14.15,Z-1.31));
            return {B::Mix(168.,41.,Board),14.5+6.6*Board,2.3+2.6*Board};
        }
        const double Cover=B::Ease(-3.,7.6,X);
        const double Along=FSluice::Stop(X<15.?0:1)-1.32-X;
        const double Range=std::sqrt(Along*Along+(Y+2.)*(Y+2.)+(Z+1.54)*(Z+1.54));
        // The pale face on the far bars is back in air. Turn the core
        // below it and let the soft edge, not the hotspot, light the scale.
        const double Dial=1.-B::Ease(1.65,5.25,std::hypot(101.237-X,6.279-Y));
        // The dry branch has the same pale ceramic at standing height.
        // Restore the search cone across the open street between the two.
        const double DX=X-FGardenPlan::GripX,DZ=Z-FGardenPlan::GripZ;
        const double DY=std::min(std::abs(Y-FGardenPlan::GripY(0)),std::abs(Y-FGardenPlan::GripY(1)));
        const double Bar=1.-B::Ease(.86,2.64,std::sqrt(DX*DX+DY*DY+DZ*DZ));
        const double Close=std::max(1.-B::Ease(.86,2.95,Range),std::max(Dial,Bar));
        const double Race=B::Ease(20.,27.,X)*(1.-B::Ease(67.,74.,X));
        // A wide, soft inspection cone over the carbon. Keep the centre
        // below the measurer's eyes when reading the near desk.
        const double Sheet=std::min(std::abs(Y-FRunSight::Y(0)),std::abs(Y-FRunSight::Y(1)));
        const auto Stitch=FWardDesk::Knot(1.);
        const double Upper=1.-B::Ease(1.09,2.77,std::hypot(X-FRunSight::X,Sheet,Z-FRunSight::Z));
        const double Below=std::min(std::hypot(X-FWardDesk::X,Y-FWardDesk::Y,Z-FWardDesk::Z),
                                    std::hypot(X-Stitch.X,Y-Stitch.Y,Z-Stitch.Z));
        // The narrow stair runs behind the cheek. Spread the lower wash
        // gradually on approach, but not through the stone into the flight.
        const double Laundry=(1.-B::Ease(1.02,3.14,Below))*(1.-B::Ease(-1.83,-1.25,Z));
        const double Paper=std::max(Upper,Laundry);
        const double Lm=B::Mix(B::Mix(168.+130.*Race,65.,Close),32.,Paper);
        // Lower the wrist to rake the cable race at swimming depth.
        // Free look, the lens and the emitter keep their existing axes.
        return {B::Mix(2140.,Lm,Cover),6.+Cover*(8.5+3.1*Close+std::max(6.5*Upper,5.1*Laundry)),Cover*(2.3+9.3*Race+6.6*Dial+3.4*Paper)};
    }
};
}
