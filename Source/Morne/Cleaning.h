#pragma once

namespace Lemuria
{
// The mooring is up-current of the cleaning station; never put the launch
// directly over the swimming circuit or use the vessel origin as a target.
struct FCleaning
{
    static constexpr double MoorX=-414.,MoorY=-568.;
    static constexpr double ReefX=-422.,ReefY=-580.;
};
}
