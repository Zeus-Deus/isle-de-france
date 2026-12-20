#pragma once
#include <cmath>

namespace Lemuria
{
// Centred perspective projection in camera space. The engine supplies the
// two projection scales after resolving the lens and player aspect policy.
struct FSightFrame
{
    double HorizontalScale,VerticalScale,NearClip;

    bool Contains(double Forward,double Right,double Up) const
    {
        return std::isfinite(Forward) && std::isfinite(Right) && std::isfinite(Up) &&
               std::isfinite(HorizontalScale) && HorizontalScale>0. &&
               std::isfinite(VerticalScale) && VerticalScale>0. &&
               std::isfinite(NearClip) && NearClip>0. && Forward>=NearClip &&
               std::abs(Right)*HorizontalScale<=Forward && std::abs(Up)*VerticalScale<=Forward;
    }
};
}
