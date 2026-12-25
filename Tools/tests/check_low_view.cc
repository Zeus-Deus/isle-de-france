// The strip below the picture is drawn for a swimmer at the surface only, and
// neither snaps nor flickers when waves lap at the eyes.
#include "LowView.h"
#include <cassert>
#include <cmath>
#include <cstdio>
using namespace Lemuria;
int main()
{
    const double Dt=1./30.;
    FLowView V;
    for(int I=0;I<90;++I){V.Watch(false,1.6);V.Step(Dt);}
    assert(V.Reach()==0.);                       // walking costs nothing
    double Last=0.,Jump=0.;
    for(int I=0;I<30;++I){V.Watch(true,.18);V.Step(Dt);Jump=std::fmax(Jump,std::fabs(V.Reach()-Last));Last=V.Reach();}
    assert(std::fabs(V.Reach()-FLowView::Most)<1e-9 && Jump<.12);
    for(int I=0;I<300;++I){V.Watch(true,.03+.08*std::sin(I*.3));V.Step(Dt);assert(V.Reach()==FLowView::Most);}
    for(int I=0;I<30;++I){V.Watch(true,-.6);V.Step(Dt);}
    assert(V.Reach()==0.);                       // diving costs nothing
    for(int I=0;I<30;++I){V.Watch(true,-.05);V.Step(Dt);}
    assert(V.Reach()==0.);
    for(int I=0;I<30;++I){V.Watch(true,.18);V.Step(Dt);}
    for(int I=0;I<30;++I){V.Watch(false,.18);V.Step(Dt);}
    assert(V.Reach()==0.);
    V.Watch(true,.18);V.Step(0.);assert(V.Reach()==0.);
    V.Step(9.);assert(V.Reach()==FLowView::Most);
    std::puts("low view: swimmer at the surface only, eased, steady in the waves");
}
