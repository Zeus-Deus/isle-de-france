#pragma once
#include <algorithm>

namespace Lemuria
{
// Getting up off the sand after a swim. The eyes start low over the water, so
// the body has to start there too: bent as far as a crouch would need for that
// height, then straightening under the head. Heights in centimetres.
struct FRising
{
    static constexpr double Tall=159.,Drop=51.,Span=.72,Loose=.46;
    double Bend=0.,Left=0.;

    bool Busy() const {return Left>0.;}
    void Start(double EyeOverSand)
    {
        Bend=std::clamp((Tall-EyeOverSand)/Drop,0.,1.4);Left=Bend>0.?Span:0.;
    }
    void Stop(){Bend=Left=0.;}
    void Tick(double Dt){Left=std::max(0.,Left-Dt);if(Left==0.)Bend=0.;}
    // One at the start, nothing once upright.
    double Share() const {const double Q=std::clamp(Left/Span,0.,1.);return Q*Q*(3.-2.*Q);}
    double Crouch() const {return Bend*Share();}
    // How much of the last stroke is still in the arms and legs. They are
    // down before the back is straight.
    double Limbs() const
    {
        const double Q=std::clamp((Left-(Span-Loose))/Loose,0.,1.);return Q*Q*(3.-2.*Q);
    }
    double Eye() const {return Tall-Drop*Crouch();}
};
}
