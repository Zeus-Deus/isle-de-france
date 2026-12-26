#pragma once
#include "Windward.h"
#include <array>
#include <cstdint>

namespace Lemuria
{
// Metres, seconds, radians. This clock belongs to the coast. No camera,
// visitor position, navigation target or rendering resource in the solver.
struct FTropicFlight
{
    static constexpr int Count=16;
    enum class EGround { Shoal, Offing, Face };
    struct FBird
    {
        double X=0,Y=0,Z=0,Yaw=0,Roll=0,Speed=11,Vz=0;
        double Phase=0,Drive=0,Scan=0,Size=1,Flutter=0,Display=0;
        struct FFold {double Arm,Wrist,Twist,Bob;};
        FFold Pose() const
        {
            // High, open recovery at the shoulder; the hand trails then
            // overtakes. Wrist bends and sheds incidence on the way up.
            const double a=6.283185307179586*Phase;
            const double rise=std::cos(a),height=std::sin(a);
            return {.105+.647*height*Drive+.026*std::sin(Flutter),
                    -.115-Drive*(.41*rise+.125*rise*rise)+.07*std::abs(Roll),
                    -.225*Drive*rise-.035,-.010*Drive*height};
        }
        bool Paired=false;
        EGround Ground=EGround::Shoal;
        double FocusX=0,FocusY=0,Level=0,Radius=0,Hand=1,Stay=0,Reach=0;
        double Cruise=0,Beat=0,Power=0,Trim=0,Climb=0,Bank=0,Look=0;
        double Rhythm=0,Temper=0,Along=0,Across=0;
        std::uint32_t Seed=1;
        double Draw()
        {
            Seed^=Seed<<13;Seed^=Seed>>17;Seed^=Seed<<5;
            return Seed*(1./4294967296.);
        }
    };
    std::array<FBird,Count> Birds;
    FTropicFlight()
    {
        // Sample an already occupied coast, not a launch formation.
        for(int i=0;i<Count;++i)
        {
            auto& b=Birds[i];b.Seed=0x5ca1f96bu*(i+3u);
            b.Temper=b.Draw();b.Size=.97+.06*b.Draw();
            b.Cruise=10.1+2.35*b.Draw();b.Beat=3.45+.89*b.Draw();
            b.Phase=b.Draw();b.Rhythm=b.Draw()*2.2;b.Power=b.Drive=i%2;
            Patch(b,i<6?EGround::Shoal:i<12?EGround::Face:EGround::Offing);
            const double a=i*2.4;
            b.X=b.FocusX+b.Radius*std::cos(a);b.Y=b.FocusY+b.Radius*std::sin(a);
            b.Yaw=a+b.Hand*1.57;b.Z=b.Level;
        }
    }

    void Tick(double dt)
    {
        if(!(dt>0.) || !std::isfinite(dt))return;
        Pending+=std::min(dt,.1);
        while(Pending>=Step-1.e-10)
        {
            if(Steps%12==0)for(int i=0;i<Count;++i)Sense(i);
            for(auto& b:Birds)Move(b,Step);
            ++Steps;Pending-=Step;
        }
    }
    // Spend fractional frame time on the visible pose only, never on a
    // second simulation. This also keeps >120 Hz turns from stair-stepping.
    FBird Sample(int i) const
    {
        FBird copy=Birds[i];
        if(Pending>0.)Move(copy,Pending);
        return copy;
    }
private:
    static constexpr double Step=1./120.;
    std::uint64_t Steps=0;
    double Pending=0;

    static void Patch(FBird& b,EGround g)
    {
        // An attraction basin, not a waypoint to hit. Quitting the lift,
        // reversing the wheel, or following a slick can all break a pair.
        b.Ground=g;b.Hand=b.Draw()<.5?-1.:1.;
        b.Stay=11.+b.Draw()*22.;b.Reach=0;
        if(g==EGround::Face)
        {
            b.FocusX=-215.+115.*b.Draw();b.FocusY=700.+54.*b.Draw();
            b.Radius=24.+23.*b.Draw();b.Level=243.+23.*b.Draw();
        }
        else if(g==EGround::Shoal)
        {
            b.FocusX=-72.+138.*b.Draw();b.Radius=23.+35.*b.Draw();
            b.FocusY=-12.-b.Radius-48.*b.Draw();b.Level=5.+11.*b.Draw();
        }
        else
        {
            b.FocusX=-585.+695.*b.Draw();b.FocusY=-385.-585.*b.Draw();
            b.Radius=48.+74.*b.Draw();b.Level=12.+29.*b.Draw();
        }
    }

    void Sense(int i)
    {
        FBird& b=Birds[i];
        const double t=Steps*Step;
        FGlide air;air.X=b.X;air.Y=b.Y;air.Z=b.Z;air.Time=t;
        const auto wind=FPass::Wind(air);
        b.Along=wind.X;b.Across=wind.Y;
        const double c=std::cos(b.Yaw),s=std::sin(b.Yaw);
        const double dx=b.FocusX-b.X,dy=b.FocusY-b.Y,d=std::hypot(dx,dy);
        const bool face=b.Ground==EGround::Face;
        const bool local=d<b.Radius+33.;
        if(local)b.Reach+=.1;
        if(b.Reach>b.Stay)
        {
            const double pick=b.Draw();
            // Some are habitual cliff birds, others range more widely.
            if(face)Patch(b,pick<.85+.11*b.Temper?EGround::Face:EGround::Offing);
            else if(b.Ground==EGround::Offing)Patch(b,pick<.41?EGround::Face:EGround::Shoal);
            else Patch(b,pick<.81+.12*b.Temper?EGround::Shoal:EGround::Offing);
            return;
        }
        const double ripple=std::sin(.58*t+b.Temper*17.)+.44*std::sin(1.37*t-.009*b.X);
        const double r=b.Radius*(1.+.14*ripple);
        // Vector field: intercept tangentially, narrow the search above a patch.
        double heading=std::atan2(dy,dx)-b.Hand*std::atan2(.88*r,std::clamp(d-r,-r,8.*r));
        heading+=.087*ripple;
        b.Trim=b.Cruise+(local?-1.35:1.55)+.51*ripple;
        double level=b.Level+2.1*ripple;
        if(face && !local)
        {
            // Build height over open water. Cross the trees only with
            // enough energy to clear the shoulder all the way to the lip.
            level=264.;b.Trim=b.Cruise-.9;
            if(b.Z<47. && b.Y> -80.)heading=std::atan2(-112.-b.Y,dx);
        }
        if(!face && b.Y> -35.)level=std::max(level,34.+.29*b.Y);
        // Brief, shallow checks over water. Stare down before folding in.
        const double search=local && !face?std::max(0.,-ripple):0.;
        level=std::max(3.55,level-search*5.2);
        b.Look=.11+search*.41+.064*ripple;
        b.Paired=false;
        double evade=0,nearest=10.;
        for(int j=0;j<Count;++j)if(i!=j)
        {
            const auto& q=Birds[j];
            double x=q.X-b.X,y=q.Y-b.Y,z=q.Z-b.Z;
            if(std::abs(x)>42. || std::abs(y)>42. || std::abs(z)>16.)continue;
            const double u=q.Speed*std::cos(q.Yaw)-b.Speed*c,v=q.Speed*std::sin(q.Yaw)-b.Speed*s;
            const double lead=std::clamp(-(x*u+y*v)/(.01+u*u+v*v),0.,1.4);
            const double pass=std::hypot(x+u*lead,y+v*lead,z+(q.Vz-b.Vz)*lead);
            if(pass<nearest)
            {
                nearest=pass;
                evade=(z>0. || (z==0. && j<i)?-1.:1.)*std::max(0.,1.-pass/8.);
            }
            // One-way attraction avoids mutual steering feedback. A following
            // bird tries to echelon above its neighbour, not occupy its point.
            if(face && local && j==i-1 && i%2 && q.Ground==b.Ground &&
               x*x+y*y<36.*36. && std::cos(q.Yaw-b.Yaw)>.36)
            {
                b.Paired=true;
                heading=q.Yaw+std::clamp((c*y-s*x)*.046,-.66,.66);
                level=q.Z+3.1;b.Trim=q.Speed+std::clamp((c*x+s*y-4.)*.23,-1.7,1.7);
            }
        }
        // Turn seaward in advance of the tree line / cliff. Budget the
        // current turning circle plus roll-in; no clip or position repair.
        const double limit=b.Z<32.?-6.:std::min(786.,(b.Z-32.)/.285);
        const double run=b.Speed*b.Speed/11.+.84*b.Speed;
        if(b.Y+run*(.18+std::max(0.,s))>limit)
        {
            heading=c<0.?-2.37:-.77;
            if(face)level=std::max(level,258.);
        }
        const double err=std::remainder(heading-b.Yaw,6.283185307179586);
        const double track=local && !b.Paired?b.Hand*std::atan(b.Speed*b.Speed/(9.81*r)):0.;
        b.Bank=std::clamp(1.55*err+.82*track,-.94,.94);
        b.Trim=std::clamp(b.Trim,8.7,15.);
        b.Climb=std::clamp(.65*(level-b.Z)+5.7*evade+wind.Z,-6.5,4.75);
        b.Climb=std::max(b.Climb,.9*(3.-b.Z));
        // Load, climb and airspeed determine effort; no global flap clock.
        b.Rhythm-=.1;
        if(b.Rhythm<=0. || (b.Climb>1.8 && b.Power<.5))
        {
            const double load=std::abs(b.Roll)+.32*(b.Trim-b.Speed)+.42*b.Climb;
            b.Power=(load>1. || (load>-.9 && b.Draw()<.40+.25*load))?1.:0.;
            b.Rhythm=(b.Power>.5?.54:1.12)+b.Draw()*1.9;
        }
    }
    static void Move(FBird& b,double dt)
    {
        b.Roll+=dt*std::clamp(4.4*(b.Bank-b.Roll),-2.3,2.3);
        b.Yaw+=dt*9.81*std::tan(b.Roll)/b.Speed;
        b.Speed+=dt*std::clamp(.72*(b.Trim-b.Speed)+.44*b.Drive-.23,-2.,2.);
        b.Vz+=dt*std::clamp(2.2*(b.Climb-b.Vz),-6.,7.);
        b.Drive+=dt*10.*(b.Power-b.Drive);
        b.Scan+=dt*4.*(b.Look-b.Scan);
        b.Display+=dt*2.*((b.Paired?1.:0.)-b.Display);
        b.Flutter+=dt*(6.3+.32*b.Speed+.86*b.Temper);
        if(b.Flutter>=6.283185307179586)b.Flutter-=6.283185307179586;
        b.Phase+=dt*b.Beat*(.9+.13*b.Drive+.07*std::abs(b.Roll));
        if(b.Phase>=1.)b.Phase-=1.;
        b.X+=dt*(std::cos(b.Yaw)*b.Speed+b.Along);
        b.Y+=dt*(std::sin(b.Yaw)*b.Speed+b.Across);
        b.Z+=dt*b.Vz;
    }
};
}
