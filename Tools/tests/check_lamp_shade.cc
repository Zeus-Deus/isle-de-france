// The hood's shade: whole below the rim, nothing over the hood, and no edge.
#include "LampShade.h"
#include <cassert>
#include <cstdio>
using namespace Lemuria;

int main()
{
    using S=FLampShade;
    double Last=1.,Step=0.;
    for(int I=0;I<S::Samples;++I)
    {
        const double A=S::At(I);
        assert(A>=0. && A<=1. && A<=Last+1.e-12);
        Step=std::max(Step,Last-A);Last=A;
    }
    // Floor, goods and faces get all of it. Straight over the hood is dark.
    assert(S::At(0)==1. && S::At(S::Samples/2-1)==1. && S::At(S::Samples-1)==0.);
    // On a ceiling forty centimetres up, light and dark run into each other.
    const double Up=.40;double Half=0.,Dark=0.,Full=0.;
    for(double R=.02;R<30.;R+=.005)
    {
        const double A=S::Seen(std::atan2(Up,R));
        if(A<=.02)Dark=R;
        if(A<=.5)Half=R;
        if(A<=.98)Full=R;
    }
    std::printf("dark to %.2f m, half at %.2f m, full from %.2f m; largest step %.3f\n",Dark,Half,Full,Step);
    assert(Dark>.35 && Half>.8 && Half<1.1 && Full>2. && Step<.05);
}
