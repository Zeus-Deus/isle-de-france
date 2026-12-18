#pragma once
#include <algorithm>

namespace Lemuria
{
// Intersect the actual bent leg with the moving surface (metres). Near
// shore the shaped toe still parts the water. As depth increases the
// forcing follows the shin, then the thigh, not a shoe on the seabed.
struct FWader
{
    double X,Y,Z;
    static FWader Contact(double X,double Y,double Z,double Ax,double Ay,double Az,
                          double Kx,double Ky,double Kz,double Hx,double Hy,double Hz,double Water)
    {
        const double Depth=Water-Z;
        if(Depth<=.11)return {X,Y,Z};
        const auto Part=[&](double A,double B)
        {
            return std::clamp((Water-A)/std::max(.02,B-A),0.,1.);
        };
        const double Lower=Part(Az,Kz),Upper=Part(Kz,Hz);
        const double Blend=Part(Z+.11,Z+.21);
        const auto Hit=[&](double Down,double Ankle,double Knee,double Hip)
        {
            const double P=Ankle+(Knee-Ankle)*Lower+(Hip-Knee)*Upper;
            return Down+(P-Down)*Blend*Blend*(3.-2.*Blend);
        };
        // Effective wetted length: the ankle pressure model only spans
        // the upper half metre. Do not feed it the whole water column.
        return {Hit(X,Ax,Kx,Hx),Hit(Y,Ay,Ky,Hy),std::max(Z,Water-.46)};
    }
};
}
