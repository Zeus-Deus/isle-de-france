#include "SightFrame.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <initializer_list>
#include <limits>

using Lemuria::FSightFrame;

// Fixtures supply the perspective matrix scales, not a second game camera.
// With MaintainY the horizontal source angle belongs to the lens aspect;
// with MaintainX it belongs to the viewport itself.
static FSightFrame Perspective(double Fov,double Aspect,bool MaintainX=false)
{
    const double X=1./std::tan(Fov*std::acos(-1.)/360.);
    const double Y=X*(MaintainX?Aspect:1.777778);
    return {Y/Aspect,Y,10.};
}

int main()
{
    const auto Normal=Perspective(88.,16./9.),Focused=Perspective(47.,16./9.);
    const double Offset=100.*std::tan(20.*std::acos(-1.)/180.);
    assert(Normal.Contains(100.,0.,-Offset));
    assert(!Focused.Contains(100.,0.,-Offset));
    assert(Focused.Contains(100.,0.,0.));
    // Same displacement after a quarter roll: now horizontal, still in view.
    assert(Focused.Contains(100.,Offset,0.));
    assert(!Perspective(47.,9./16.).Contains(100.,15.,0.));
    assert(Perspective(47.,9./16.,true).Contains(100.,15.,0.));
    assert(Perspective(47.,32./9.).Contains(100.,50.,0.));
    assert(!Perspective(47.,32./9.,true).Contains(100.,50.,0.));
    assert(Perspective(47.,32./9.).Contains(100.,0.,20.));
    assert(!Perspective(47.,32./9.,true).Contains(100.,0.,20.));

    const FSightFrame Frame{2.,4.,10.};
    for(double Sign:{-1.,1.})
    {
        assert(Frame.Contains(100.,Sign*50.,Sign*25.));
        assert(!Frame.Contains(100.,Sign*std::nextafter(50.,51.),0.));
        assert(!Frame.Contains(100.,0.,Sign*std::nextafter(25.,26.)));
    }
    assert(Frame.Contains(10.,0.,0.));
    assert(!Frame.Contains(std::nextafter(10.,0.),0.,0.));
    assert(!Frame.Contains(-100.,0.,0.) && !Frame.Contains(0.,0.,0.));
    const double Inf=std::numeric_limits<double>::infinity();
    for(double Bad:{Inf,-Inf,std::numeric_limits<double>::quiet_NaN()})
    {
        assert(!Frame.Contains(Bad,0.,0.));
        assert(!Frame.Contains(100.,Bad,0.));
        assert(!Frame.Contains(100.,0.,Bad));
    }
    for(double Bad:{Inf,-Inf,std::numeric_limits<double>::quiet_NaN(),0.,-1.})
    {
        assert(!(FSightFrame{Bad,4.,10.}.Contains(100.,0.,0.)));
        assert(!(FSightFrame{2.,Bad,10.}.Contains(100.,0.,0.)));
        assert(!(FSightFrame{2.,4.,Bad}.Contains(100.,0.,0.)));
    }
    std::puts("Sight frame: focused and normal lenses, rolled coordinates, aspect and clip boundaries passed.");
}
