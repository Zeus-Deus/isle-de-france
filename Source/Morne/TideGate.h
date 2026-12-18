#pragma once
#include <cmath>
#include <algorithm>

namespace Lemuria
{
    // Two wave sets interfere over the entrance. The shoulder rig is watching
    // a real clearing on the surface, not a timer started by taking the lens.
    inline double Opening(double SeaTime)
    {
        const double Phase=SeaTime*.461+.46*std::sin(.137*SeaTime+.9);
        const double X=std::clamp((std::sin(Phase)-.224)*1.58,0.,1.);
        return X*X*(3.-2.*X);
    }
}
