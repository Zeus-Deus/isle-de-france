// The trail key goes where the packet points, and a slow frame loses no time.
#include "FirstLead.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <initializer_list>
using namespace Lemuria;

int main()
{
    using L=FFirstLead;using W=L::EWay;
    // Arriving on the beach, deep in the grove, and once the print exists.
    assert(L::Choose(0,false,530.)==W::Straight);
    assert(L::Choose(0,false,5200.)==W::Back);
    assert(L::Choose(1,false,530.)==W::Trail && L::Choose(2,false,40000.)==W::Trail);
    // Asking for the way back is always the way back.
    assert(L::Choose(0,true,5200.)==W::Trail);
    assert(L::Finish(true,false,78.) && !L::Finish(true,true,78.) && !L::Finish(false,false,78.));
    assert(!L::Finish(true,false,4000.) && !L::Finish(true,false,8.));
    // Down to ten frames a second an hour is an hour.
    for(float Rate:{60.f,28.f,15.f,12.f,10.1f})
    {
        double Clock=0.,Real=0.;
        for(int I=0;I<2000;++I){Clock+=FFrameTime::Of(1.f/Rate);Real+=1.f/Rate;}
        std::printf("%4.1f frames a second: %.3f of real time\n",Rate,Clock/Real);
        assert(Clock/Real>.995);
    }
    // Anything longer is held under the limit at which a lifted screen is dropped.
    assert(double(FFrameTime::Of(.4f))<.10 && FFrameTime::Of(.4f)>.099f);
}
