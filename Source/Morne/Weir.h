#pragma once
#include <cmath>

namespace Lemuria
{
// In metres, on the western return of the fictional sounding. Positive
// X enters the gallery. The pool is separate from the open ocean above.
struct FWeir
{
    static constexpr double East=-544.,North=-785.,Level=-12.50,Heading=-158.;
    static constexpr double Cos=-.9271838545667873,Sin=-.37460659341591224;
    struct FPoint { double X,Y; };
    static constexpr FPoint World(double X,double Y)
    {
        return {East+X*Cos-Y*Sin,North+X*Sin+Y*Cos};
    }
    static constexpr FPoint Local(double X,double Y)
    {
        return {(X-East)*Cos+(Y-North)*Sin,(Y-North)*Cos-(X-East)*Sin};
    }
    static constexpr FPoint Berth(){return World(-28.,0.);}
    static constexpr FPoint Marker(){return World(-7.,-1.6);}
};
}
