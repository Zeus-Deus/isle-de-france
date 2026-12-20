#pragma once
#include "SandRunner.h"

namespace Lemuria
{
struct FSandWatch
{
    // Local veto only. The caller still owns the lens, world trace and exposure.
    static bool Clear(FSandRunner::FPoint Eye,FSandRunner::FPoint Anchor)
    {
        using Crab=FSandRunner;
        const double X=Anchor.X-Crab::HomeX,Y=Anchor.Y-Crab::HomeY;
        const double Dx=Eye.X-Anchor.X,Dy=Eye.Y-Anchor.Y,Dz=Eye.Z-Anchor.Z;
        const double Flat=Dx*Dx+Dy*Dy;
        // Don't expose the dark back of the chamber even along its axis.
        // Admit only rising rays steeper than any triangle in SandFooting.
        if(!(X>.035 && X<1.42 && Y>-.48 && Y<.22 && Eye.Z>.60 && Eye.Z<2.45 &&
             Dz>0. && Dz*Dz>.19*.19*Flat && Flat+Dz*Dz<3.2*3.2)) return false;
        const double Gap=Anchor.Z-Crab::Height(Anchor.X,Anchor.Y);
        if(!(Gap>.015 && Gap<.032)) return false;

        // Unrotated SM_SandRefuge, mm from home. At least half a millimetre
        // around whole triangles: fork, tracks, banks, back and torn curl.
        // Preserve the hollow under the lip rather than culling on Covered().
        struct FBand { int X0,Y0,Z0,X1,Y1,Z1; };
        static constexpr FBand Bark[]={
            {  63, 124, 12,269,183,29}, {177, -40, -4,413, 39,11},
            {-139,  65, -7,180,127,21}, {-144,-119,-21,181, 72,17},
            {-144,-105,-12,-68,104,83},
            // Body of the arch, then the projecting tips beyond x=115.
            { -36,-108,  6,115,-86,49}, { -89,-93,10,116,-55,75},
            { -78, -62, 48,106,-26,87}, { -81,-32,62,115,  4,90},
            { -84,  -2, 65,114, 33,92}, { -82, 28,62,117, 62,95},
            { -79,  58, 29,114, 95,85}, { -86, 89,12, 92,109,57},
            {  94,-104,  3,132,-89,39}, {  95,-83,35,118,-72,67},
            { 113, -74, 59,139,-64,64}, { 100, -8,67,122,  4,86},
            { 103,  -4, 67,138, 19,87}, { 101, 14,67,136, 34,83},
            { 102,  29, 67,138, 48,85}, { 106, 44,64,142, 64,85},
            {  96,  60, 58,146, 75,77}, {  92, 73,55,150, 90,73}
        };
        const double Z=Anchor.Z-Crab::Height(Crab::HomeX,Crab::HomeY);
        for(const auto& B:Bark)
        {
            double Near=0.,Far=1.;
            const auto Clip=[&](double P,double D,int Low,int High)
            {
                if(D==0.) return P>=Low && P<=High;
                const double U=(Low-P)/D,V=(High-P)/D;
                Near=std::max(Near,std::min(U,V));
                Far=std::min(Far,std::max(U,V));
                return Near<=Far;
            };
            if(Clip(1000.*Z,1000.*Dz,B.Z0,B.Z1) && Clip(1000.*X,1000.*Dx,B.X0,B.X1) &&
               Clip(1000.*Y,1000.*Dy,B.Y0,B.Y1)) return false;
        }
        return true;
    }

    void Reset() { *this=FSandWatch{}; }
    bool Ready() const { return Still>=.55; }
    bool Sifted() const { return Memory>0.; }

    // Sample once after the animal ticks, including on loss of visibility.
    void Tick(double Dt,const FSandRunner& A,double Range,double Dot,double Speed,bool Visible)
    {
        if(!(Visible && Dt>0. && Dt<=.1 && Range>=.48 && Range<=2.65 &&
             Dot>=.965 && Dot<=1. && Speed>=0. && Speed<=.16 &&
             Dt==A.TickDt && A.Age==A.TickEndAge &&
             A.Age>0. && std::isfinite(A.Age) && A.Alert>=0. && A.Alert<=1. &&
             A.Rake>=0. && A.Rake<=1. && A.Grip>=0. && A.Grip<=1. &&
             A.Anchor.X>A.HomeX+.035 && std::abs(A.Anchor.X-A.X)<.006 &&
             std::abs(A.Anchor.Y-A.Y)<.006 && std::abs(A.Anchor.Z-A.Z-.022)<.007))
        {
            Reset();return;
        }
        // Require adjacent draws, not distinct poses. Both ends of the
        // solver interval must match, even when it contains no step.
        if(Last>0.)
        {
            if(A.TickSerial!=LastTick+1 || A.TickStartAge!=Last)
            {
                Reset();return;
            }
            Still+=Dt;
        }
        LastTick=A.TickSerial;Last=A.Age;
        Memory=std::max(0.,Memory-Dt);
        if(A.Age==A.TickStartAge) return; // Time in view, but no new claw motion.

        // Minor claw: dig open, close on sand, rise closed, then reach the
        // mouth (the shader's inward stroke is Grip * (1 - Rake)).
        if(A.Alert>0. || A.Age-Start>.48) Phase=EStroke::Waiting;
        if(A.Alert>0.) return;
        if(Phase==EStroke::Waiting)
        {
            if(Still>=.25 && A.Rake>=.88 && A.Grip<.15)
            {
                Phase=EStroke::Dig;Start=A.Age;
            }
        }
        else if(Phase==EStroke::Dig)
        {
            if(A.Rake<.80) Phase=EStroke::Waiting;
            else if(A.Grip>=.85) Phase=EStroke::Closed;
        }
        else if(A.Grip<.85) Phase=EStroke::Waiting;
        else if(A.Rake==0.)
        {
            if(Phase==EStroke::Lift && Ready() && A.Grip==1. && A.Age-Start>.24) Memory=2.;
            Phase=EStroke::Waiting;
        }
        else if(A.Rake<.8 && A.Rake>.08 && A.Grip==1.) Phase=EStroke::Lift;
    }

private:
    enum class EStroke { Waiting,Dig,Closed,Lift };
    EStroke Phase=EStroke::Waiting;
    std::uint64_t LastTick=0;
    double Still=0.,Memory=0.,Last=0.,Start=0.;
};
}
