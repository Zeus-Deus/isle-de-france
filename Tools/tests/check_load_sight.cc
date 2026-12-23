// Distances in the installed sling frame. The cross probes are inside
// the slip button (12 mm radius), not clearance rays past its edge.
#include "LoadRig.h"
#include <cassert>
#include <cstdio>

int main()
{
    using F=Lemuria::FLoadRig;
    for(double Side:{-1.,1.})
    {
        const F::V Hidden{-.1818459204,0.,.4310225695};
        const F::V Offset{-.2361396544,0.,.4437975657};
        const F::V Button{.0342349941,.19*Side,-.147};
        for(double X:{-.008,0.,.008})for(double Y:{-.008,0.,.008})
            assert(!F::Sight(Hidden,{Button.X+X,Button.Y+Y,Button.Z}));
        assert(F::Sight(Offset,{Button.X-.008,Button.Y,Button.Z}));
        // The near part of the button shows below the rounded edge even
        // when the centre is hidden (standing 54.18 cm off the seat).
        const F::V Edge{-.1993225845,0.,.4351347258};
        assert(!F::Sight(Edge,{.02980574,.18999508*Side,-.147}));
        assert(F::Sight(Edge,{.02180574,.18999508*Side,-.147}));
        // A ray clearing the wood can still cross the leaning grip.
        assert(!F::Sight({.15,.186*Side,.45},{-.11,.186*Side,-.147}));
        assert(F::Sight({.15,.23*Side,.45},{-.11,.23*Side,-.147}));
    }
    assert(!F::Sight({0.,0.,.45},{0.,0.,-.147}));
    assert(!F::Sight({NAN,0.,.45},{0.,0.,-.147}));
    std::puts("Sling: bridge, partial button, both grips and clay.");
}
