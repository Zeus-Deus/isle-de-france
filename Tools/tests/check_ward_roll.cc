// Third press is on the other floor. It has its own resonator and cannot
// interrupt a visitor's receipt or charge in the opposite channel.
#include "IntakeAudio.h"
#include <cassert>
#include <cstdio>
#include <cmath>
using namespace Lemuria;

int main()
{
    FIntakeAudio Ward,Other,Empty,Both;
    Ward.Roll(2,.76f,.9f);Other.Roll(1,.76f,.9f);Empty.Roll(3,.76f,0.f);
    Both.Roll(2,.76f,.9f);Both.Roll(0,.76f,-.9f);
    double L=0.,R=0.,Difference=0.,Together=0.,Peak=0.;
    for(int I=0;I<48000;++I)
    {
        auto S=Ward.Next(),T=Other.Next(),Blank=Empty.Next(),Pair=Both.Next();
        L+=S.L*S.L;R+=S.R*S.R;Difference+=std::abs(S.R-T.R);
        Together+=Pair.L*Pair.L;Peak=std::max(Peak,double(std::abs(Pair.L)));
        assert(!Blank.R && !Blank.L && std::isfinite(Pair.L+Pair.R));
        if(I>31000)assert(!S.L && !S.R && !Pair.L && !Pair.R);
    }
    assert(R>.1 && R>L*2. && "the night desk prints in silence");
    assert(Together>L && Peak<.31 && Difference>1.);
    auto Far=Ward;Far.Roll(2,17.f,.9f);
    for(int I=0;I<48000;++I){auto S=Far.Next();assert(!S.L && !S.R);}
    std::printf("ward stereo %.5f %.5f peak together %.5f\n",L,R,Peak);
}
