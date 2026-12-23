#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#define LEMURIA_RETURN_HEAT 1

namespace Lemuria
{
// One draught, two separate air paths. The ward dries a sheet on each
// return. A pair brings a clean second screen for the peel rack. Otherwise
// the household shares the fourth turn, unless its own inlet has been fitted.
class FReturnHeat
{
public:
    static constexpr double Lag=1.16,Full=5.4;
    enum class EDraw : std::uint8_t { Cold, Ward, Pair, Rota, Bypass };
    EDraw Draw() const {return Feed;}
    std::uint64_t Turns() const {return Loads;}
    std::uint64_t Bonus() const {return Seconds;}
    double Age() const {return Time;}
    double Dried() const {return Useful;}
    double Speed() const {return Rate;}
    double Wheel() const {return Phase;}
    double Slide() const
    {
        // The rail eases out when the wash is spent. The sheet travels
        // with the horse, including the long pause for the hands at the end.
        if(!Loads)return 0.;
        return Ease((Time-18.)/2.5)*(1.-Ease((Time-31.)/2.5));
    }
    void Receive(int Discs)
    {
        if(Discs!=1 && Discs!=2)return;
        ++Loads;Seconds+=Discs-1;Time=0.;Pair=Discs==2;
        Feed=Opening();
    }
    void Fit()
    {
        OwnScreen=true;
        if(Feed!=EDraw::Cold)Feed=Opening();
    }
    template<class Duct> void Tick(double Dt,Duct& Outlet)
    {
        if(!std::isfinite(Dt) || !(Dt>0.) || !Loads)return;
        // Split at the end of the warm period even when a whole absence
        // arrives in a single update. Coast to rest without a phase jump.
        constexpr double Cut=26.;
        const double Hot=std::clamp(Cut-Time,0.,Dt);
        const auto Run=[&](double Span,double Target)
        {
            Outlet.Blow(Span,Rate,Target);
            Spin(Span,Target);
        };
        if(Hot>0.)Run(Hot,Feed==EDraw::Ward?.72:Full);
        if(Dt>Hot)Run(Dt-Hot,0.);
        Time+=Dt;
        if(Time>=Cut)Feed=EDraw::Cold;
    }
private:
    static double Ease(double X){X=std::clamp(X,0.,1.);return X*X*(3.-2.*X);}
    EDraw Opening() const
    {
        if(OwnScreen)return EDraw::Bypass;
        if(Pair)return EDraw::Pair;
        return Loads%4?EDraw::Ward:EDraw::Rota;
    }
    void Spin(double Dt,double Target)
    {
        // Exact first-order response and its integral. The heat budget
        // accrues with the air that actually passed, not the commanded rate.
        const double Gain=-std::expm1(-Dt/Lag);
        const double Arc=std::max(0.,Target*Dt+(Rate-Target)*Lag*Gain);
        Rate+=(Target-Rate)*Gain;
        Phase=std::fmod(Phase+Arc,6.283185307179586);
        if(Target>0.)Useful+=Arc/Full;
    }
    EDraw Feed=EDraw::Cold;
    std::uint64_t Loads=0,Seconds=0;
    double Time=0.,Useful=0.,Rate=0.,Phase=0.;
    bool Pair=false,OwnScreen=false;
};
}
