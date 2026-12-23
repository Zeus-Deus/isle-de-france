#pragma once
#include "Portage.h"
#define LEMURIA_LOAD_RIG 1

namespace Lemuria
{
// In survey metres. The visitor can turn to look back, but the bowl stays
// upright between the two shoulders. The hand is mirrored at the wrist.
struct FLoadRig
{
    using P=FPortage;
    using V=P::FPoint;
    struct FFrame
    {
        V At;double Yaw;
        V Apply(V Point) const
        {
            const double R=Yaw*.017453292519943295,C=std::cos(R),S=std::sin(R);
            return {At.X+C*Point.X-S*Point.Y,At.Y+S*Point.X+C*Point.Y,At.Z+Point.Z};
        }
    };
    static constexpr V Axis{106.023,-8.19,-2.445};
    static constexpr V Wrist(double Side,P::FGrip Grip)
    {
        return {-.070412496364,Side*(.224+Grip.Outside*.001),.100940486711};
    }
    static P::FPose Sample(double Clock){return P::Sample(Clock);}
    // Sight through the carried load, in tray-local metres. Bound the
    // turned parts from sling.py by their outside radii. For a leaning
    // post, measure from its moving centre over the clipped height span.
    static bool Sight(V Eye,V Target)
    {
        if(!std::isfinite(Eye.X+Eye.Y+Eye.Z+Target.X+Target.Y+Target.Z))return false;
        const V D{Target.X-Eye.X,Target.Y-Eye.Y,Target.Z-Eye.Z};
        const auto Clip=[](double A,double B,double Low,double High,double& First,double& Last)
        {
            if(B==0.)return A>=Low && A<=High;
            const double T=(Low-A)/B,U=(High-A)/B;
            First=std::max(First,std::min(T,U));Last=std::min(Last,std::max(T,U));
            return First<=Last;
        };
        const auto Crosses=[&](double Low,double High,double Radius,double Y,double Lean)
        {
            double First=0.,Last=1.;
            if(!Clip(Eye.Z,D.Z,Low,High,First,Last))return false;
            const double A=Eye.X-Lean*(Eye.Z-.094),B=Eye.Y-Y;
            const double X=D.X-Lean*D.Z,Length2=X*X+D.Y*D.Y;
            const double T=Length2>0.?std::clamp(-(A*X+B*D.Y)/Length2,First,Last):First;
            return std::hypot(A+T*X,B+T*D.Y)<=Radius;
        };
        if(Crosses(0.,.0341,.1211,0.,0.) || Crosses(.022,.0681,.1091,0.,0.))return false;
        for(double Side:{-1.,1.})
        {
            // Bridge with cord and studs. Clip the two bottom bevels as
            // well: |x|-z <= 27.5 - 8 + 7*sqrt(2) mm on the rounding.
            constexpr double Corner=.0346+.032;
            double First=0.,Last=1.;
            if(Clip(Eye.Z,D.Z,.0009,.032,First,Last) && Clip(Eye.X,D.X,-.0346,.0346,First,Last) &&
               Clip(Side*Eye.Y,Side*D.Y,.1029,.2071,First,Last) &&
               Clip(Eye.X-Eye.Z,D.X-D.Z,-Corner,.0295,First,Last) &&
               Clip(Eye.X+Eye.Z,D.X+D.Z,-.0295,Corner,First,Last))return false;
            // 14 degree waxed post and cap (24 mm divided by cos 14).
            if(Crosses(.011,.146,.0248,.186*Side,.249328003))return false;
        }
        return true;
    }
    static bool Reachable(V Body,double Yaw,bool Below)
    {
        if(!P::At({Body.X,Body.Y,Body.Z,Yaw,1.,true,true,true,true},Below))return false;
        const FFrame Chest{Body,Yaw},Rack{Below?P::Hearth:P::Shelf,0.};
        // Both the open finger approach and the loaded stop must fit.
        for(double Side:{-1.,1.})
        {
            const auto Shoulder=Chest.Apply({.029,.1967*Side,-.23});
            // A shoulder can reach across the breastbone even when that
            // leaves no room for the wrist to turn round the near post.
            const auto Outside=FFrame{{},Yaw}.Apply({0.,Side,0.});
            for(double D:{84.,0.})
            {
                const auto Target=Rack.Apply(Wrist(Side,{0,D}));
                if((Target.X-Body.X)*Outside.X+(Target.Y-Body.Y)*Outside.Y<.08)return false;
                const double Reach=std::hypot(Target.X-Shoulder.X,Target.Y-Shoulder.Y,Target.Z-Shoulder.Z);
                if(!(Reach>.30 && Reach<.598))return false;
            }
        }
        return true;
    }
    static FFrame Place(V Body,double Yaw,const P::FPose& Pose,bool Below,double Effort,double Step)
    {
        const auto Seat=Below?P::Hearth:P::Shelf;
        // First lift vertically, then draw back. Stay high over the slides
        // until clear of the end grain; let the weight settle in the aisle.
        const auto Room=[&](V Site){return std::hypot(Body.X-Site.X,Body.Y-Site.Y,Body.Z-Site.Z-.6);};
        double Away=std::clamp((std::min(Room(P::Shelf),Room(P::Hearth))-.65)/.36,0.,1.);
        Away=Away*Away*(3.-2.*Away);
        const double Walk=std::clamp(Effort,0.,1.)*Away;
        const double Swing=std::sin(Step),Lift=std::sin(2.*Step-.52);
        const FFrame Shoulders{Body,Yaw};
        const auto Held=Shoulders.Apply({.405-.009*Walk*Lift,.009*Walk*Swing,-.46-.129*Away+.008*Walk*Lift});
        const double T=Pose.Travel;
        const double Z=Seat.Z+.14*Pose.Lift;
        return {{Seat.X+(Held.X-Seat.X)*T,Seat.Y+(Held.Y-Seat.Y)*T,Z+(Held.Z-Z)*T},
                (Yaw+.97*Walk*Swing)*T};
    }
};
}
