#pragma once
#include <algorithm>
#include <cmath>

namespace Shore
{
    // Degrees, not distances. The clavicles turn over the supporting shoe;
    // neither the camera nor the planted feet inherit this idle motion.
    struct FCarryPose
    {
        double Roll;
        double Twist;
        double Load;
        double Still;
        double Wrist;

        double Pitch(double Side) const
        {
            return Still * (Side*(5.2 + 2.6*Load) + .82*Wrist);
        }
        double Outside(double Side) const
        {
            // Damp the shoulder transfer. The sleeves fall towards gravity,
            // not in lockstep with the leaning head above the shoulders.
            // The unloaded hand eases out a little as weight goes onto
            // the other leg. Don't make the two cuffs move as a rigid bar.
            const double Release = .67*Load + .27*Wrist;
            return 3.8 + Still * (1.20 + Release + Side*(-.86*Load + .19*Wrist));
        }
    };

    inline FCarryPose RestPose(double Time, double Pace, double Crouch)
    {
        const double Rest = std::clamp(1.0-Pace, 0.0, 1.0);
        const double Still = Rest*Rest*(3.0-2.0*Rest)*(1.0-.65*Crouch);
        const double Shift = .78*std::sin(.696*Time+.11) + .22*std::sin(.387*Time-1.36);
        const double Balance = std::tanh(1.47*Shift);
        const double Wrist = std::sin(.952*Time-.44) + .22*std::sin(1.41*Time-.9);
        const double Roll = Still * (.46 + 3.28*Balance);
        const double Twist = Still * (4.4 + 3.8*Balance + .8*Wrist);
        return { Roll, Twist, Balance, Still, Wrist };
    }
}
