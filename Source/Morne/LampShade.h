#pragma once
#include <algorithm>
#include <cmath>

namespace Lemuria
{
// How much of a hanging lamp is seen from under its hood, by elevation. The
// bowl is seven centimetres in radius and the hood's rim a hand's breadth out,
// so the edge of the shade spreads over some forty degrees. Traced shadows drew
// that as a hard disc or as grain; the lamp carries it in its light instead.
struct FLampShade
{
    static constexpr double Bowl=.070,Rim=.176,Above=.075;
    static constexpr int Samples=256;
    // Elevation in radians, from straight down to straight up.
    static double Seen(double Up)
    {
        const double Edge=(Above*std::cos(Up)-Rim*std::sin(Up))/Bowl;
        if(Up>1.2 || Edge<=-1.)return 0.;
        if(Up<0. || Edge>=1.)return 1.;
        // The part of a disc on one side of a straight edge.
        return 1.-(std::acos(Edge)-Edge*std::sqrt(1.-Edge*Edge))/3.14159265358979;
    }
    // A light profile runs from the way the lamp points, down, to its back.
    static double At(int Sample)
    {
        return Seen(((Sample+.5)/Samples-.5)*3.14159265358979);
    }
};
}
