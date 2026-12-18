#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include "WorkLight.h"

// A polished metal face is a different task to inspecting stone three
// metres away. Meet the plate on the shoulder of a broad pool of light.
int main()
{
    using Lemuria::FWorkLight;
    auto Cd=[](FWorkLight L){return L.Lumens/(6.283185307179586*(1.-std::cos(.017453292519943295*L.Outer)));};
    const auto Normal=FWorkLight::Meter(true,92.,5.6,1.94);
    const auto Cue=FWorkLight::Meter(true,99.95,5.6,1.94);
    if(Cd(Cue)>=Cd(Normal)*.33 || Cue.Rake<8. || Cue.Outer<16.8)
    {
        std::puts("Pale face still in the core of the street lamp");return 1;
    }
    assert(Cd(Cue)>200. && Cue.Lumens>60. && Cue.Outer<=18.);
    assert(Cd(Normal)>780. && Cd(FWorkLight::Meter(true,99.95,-.8,1.94))==Cd(Normal));
    for(int Rate:{15,24,28,40,60,90})
    {
        for(int Sign:{1,-1})
        {
            double XY=0.,Out=0.,Tilt=0.;auto Last=Normal;
            for(int I=0;I<=8*Rate;++I)
            {
                const double X=(Sign==1?91.:101.)+1.25*Sign*I/Rate;
                const auto Now=FWorkLight::Meter(true,X,5.6,1.94);
                if(I)
                {
                    XY=std::max(XY,std::abs(Now.Lumens-Last.Lumens)*Rate);
                    Out=std::max(Out,std::abs(Now.Outer-Last.Outer)*Rate);
                    Tilt=std::max(Tilt,std::abs(Now.Rake-Last.Rake)*Rate);
                }
                Last=Now;
            }
            assert(XY<85. && Out<2.1 && Tilt<4.);
        }
    }
    std::printf("Working intensity %.1f cd; close reading %.1f cd, %.1f degrees under the main ray. Verify with a luminous face.\n",Cd(Normal),Cd(Cue),Cue.Rake);
}
