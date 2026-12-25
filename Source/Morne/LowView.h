#pragma once

namespace Lemuria
{
/** Water bends what lies below the picture up into it. While a swimmer's eyes
 *  are over the surface, a strip below the picture is drawn too and cut off. */
struct FLowView
{
    /** Extra reach below the middle of the view, as a share of half its height. */
    static constexpr double Most=.6;
    double Share=0.;
    bool Wanted=false;

    /** Above is how far the eyes are over the water, in metres. */
    void Watch(bool Swimming,double Above)
    {
        // Waves lap at the eyes. Do not come and go with each of them.
        if(!Swimming || Above<-.10)Wanted=false;
        else if(Above>.02)Wanted=true;
    }
    void Step(double Dt)
    {
        const double By=Dt>0.?Dt/.35:0.;
        Share=Wanted?(Share+By<1.?Share+By:1.):(Share-By>0.?Share-By:0.);
    }
    double Reach() const {return Most*Share*Share*(3.-2.*Share);}
};
}
