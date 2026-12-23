#pragma once
#include "ReturnHeat.h"
#include "WindShift.h"
#define LEMURIA_RIND_AIR 1

namespace Lemuria
{
// Return air runs up a lined flue to the fruit drawers. Carry changes of
// flow, not frames: a late screen cannot warm the whole previous load.
class FRindAir
{
public:
    static constexpr double Transit=1.94;
    FWindShift Basket;
    double Speed() const {return Rate;}
    double Wheel() const {return Phase;}
    double Useful() const {return Dose;}
    bool Warm() const {return Drive>0.;}
    void Blow(double Dt,double AtMouth,double Target)
    {
        if(!(Dt>0.) || !std::isfinite(Dt+AtMouth+Target))return;
        if(Target!=Last)
        {
            // The 26 s draw and the cold return each outlast the flight.
            // One extra change can overtake neither: the single fitting.
            auto& Next=Front.Left>0.?Behind:Front;
            Next={Transit,AtMouth,Target};Last=Target;
        }
        while(Front.Left>0. && Dt>0.)
        {
            const double T=std::min(Dt,Front.Left);
            Spin(T);Dt-=T;Front.Left-=T;
            if(Behind.Left>0.)Behind.Left-=T;
            if(Front.Left<=0.)
            {
                const bool Before=Warm();
                Wind=Front.Wind;Drive=Front.Drive;
                if(Before!=Warm())Basket.Air(Warm());
                Front=Behind;Behind={};
            }
        }
        if(Dt>0.)Spin(Dt);
    }
private:
    struct FChange {double Left=0.,Wind=0.,Drive=0.;};
    FChange Front,Behind;
    double Last=0.,Wind=0.,Drive=0.,Rate=0.,Phase=0.,Dose=0.;
    void Spin(double T)
    {
        // The small sail follows the delivered air with its own inertia.
        // Integrate both first-order responses exactly, including the coast
        // after the shutters shut. Only warm air counts towards a dry curl.
        constexpr double Inlet=FReturnHeat::Lag,Sail=.61,Ratio=.86;
        const double A=-std::expm1(-T/Inlet),B=-std::expm1(-T/Sail);
        const double Residual=Wind-Drive;
        const double Air=std::max(0.,Drive*T+Residual*Inlet*A);
        const double Change=(Ratio*Drive-Rate)*B+Ratio*Residual*Inlet/(Inlet-Sail)*(B-A);
        Wind-=Residual*A;
        Rate=std::max(0.,Rate+Change);
        Phase=std::fmod(Phase+std::max(0.,Ratio*Air-Sail*Change),6.283185307179586);
        const double Work=Warm()?.78*Air/FReturnHeat::Full:0.;
        Dose+=Work;
        Basket.Advance(T,Work);
    }
};
}
