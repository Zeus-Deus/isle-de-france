#pragma once
#include "FreightStair.h"
#define LEMURIA_GLASS_ROW 1

namespace Lemuria
{
// The only entrance from the washhouse is UNDER the closed south bay.
// West of the climb the street runs alongside the intake race. A low X
// there doesn't mean the traveller has stepped back into the water.
struct FGlassRow
{
    using F=FFreightStair;
    static constexpr double Door=104.70,East=105.58,Turn=109.69,West=108.82;
    static constexpr double Out=-12.60,Divider=-13.36,In=-14.15,Junction=101.16,Street=-11.85;
    static constexpr double Kitchen=97.74,DryWest=77.09,DryEast=81.92,MarketWest=28.18,MarketEast=56.;
    static constexpr double Fold=79.48,Scale=34.63,Type=46.19;
    static constexpr double Lower=F::Lower,Half=Lower+9*F::Rise,Top=F::Upper;
    static constexpr bool Beside(double X,double Y){return X<=102.22 && X>22. && Y< -9.;}
    static constexpr bool Beyond(double X,double Y){return Beside(X,Y) || (Y< -11. && X>102.22);}
    static constexpr bool Porch(double X,double Y,double Eye)
    {
        return Y<F::SouthEnd && X>103. && Eye<-.85;
    }
    static constexpr bool Here(double X,double Y,double Eye){return Beyond(X,Y) || Porch(X,Y,Eye);}
    static constexpr bool First(double Y){return Y>Divider;}
    // At a nose stand on the new tread. Snap only the round-off in a
    // world-to-local round trip; the eye, unlike the sole, never ratchets.
    static double Level(double X,double Y,bool Smooth)
    {
        if(X<103.15)return Top;
        const bool Eastbound=First(Y);
        const double Step=(Eastbound?X-East:West-X)/F::Going;
        const double Courses=Smooth?Step+.5:std::floor(Step+1.e-10)+1.;
        return (Eastbound?Lower:Half)+F::Rise*std::clamp(Courses,0.,Eastbound?9.:15.);
    }
    static double EyeAt(double X,double Y){return F::Height+Level(X,Y,true);}
    // Convex body-centre strips. Shared borders are wide enough to round a
    // corner without shortening the path through a counter or a stair cheek.
    struct FStrip
    {
        double Left,Right,Low,High;
        constexpr bool Has(double X,double Y) const {return X>=Left && X<=Right && Y>=Low && Y<=High;}
    };
    // The staff lane stops either side of the fruit counter: there are 70 cm
    // behind the person working there. Go round by the two crossings.
    static constexpr FStrip Strips[]={
        {104.48,104.92,Out,-9.55}, {104.48,109.88,Out-.14,Out+.14},
        {109.50,109.88,In-.14,Out+.14}, {100.88,109.88,In-.14,In+.14},
        {100.88,101.36,In,Street}, {55.16,101.46,-12.47,-11.28},
        {96.80,98.06,-14.98,Street}, {96.80,98.06,-15.68,-13.62},
        {DryEast-.25,DryEast+.25,-14.71,Street}, {DryWest-.27,DryWest+.27,-14.71,Street},
        {75.76,83.04,-15.56,-13.62}, {27.38,56.92,-14.04,-11.70},
        {27.38,40.70,-10.23,-9.98}, {42.40,56.92,-10.23,-9.98}, {27.38,29.04,-14.04,-9.98},
        {55.16,56.92,-14.04,-9.98}, {23.43,29.04,-12.47,-11.28},
        {Scale-.38,Scale+.38,-14.04,-9.98}, {Type-.38,Type+.38,-14.04,-9.98},
        {78.55,80.39,-14.71,Street}
    };
    static_assert(sizeof(Strips)/sizeof(Strips[0])<=8*sizeof(unsigned));
    static constexpr unsigned Areas(double X,double Y)
    {
        unsigned Mask=0,Bit=1;
        for(const auto& Part:Strips){if(Part.Has(X,Y))Mask|=Bit;Bit<<=1;}
        return Mask;
    }
    static bool Free(double X,double Y,double Eye)
    {
        if(!std::isfinite(X+Y+Eye) || !Areas(X,Y))return false;
        return std::abs(Eye-EyeAt(X,Y))<=(X<=102.22 || Y>Out+.14?.102:.178);
    }
};
}
