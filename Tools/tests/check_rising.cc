// Standing up from a swim: the body is bent to the height of the eyes at the
// first picture and both straighten together, whatever the frame rate.
#include "Rising.h"
#include <cassert>
#include <cmath>
#include <cstdio>
using namespace Lemuria;

int main()
{
    for(double Eye:{88.,95.,103.,112.,130.})for(double Rate:{8.,24.,60.})
    {
        FRising R;R.Start(Eye);
        assert(R.Busy() && std::abs(R.Eye()-Eye)<.01 && "the view jumps on the first picture");
        double Last=Eye,Fast=0.,T=0.,Limbs=R.Limbs();
        assert(Limbs==1. && "the arms and legs jump on the first picture");
        while(R.Busy())
        {
            R.Tick(1./Rate);T+=1./Rate;
            assert(R.Eye()>=Last-1e-9 && "sinks on the way up");
            assert(R.Limbs()<=Limbs+1e-9 && Limbs-R.Limbs()<3.4/Rate+1e-9 && "limbs snap");Limbs=R.Limbs();
            Fast=std::max(Fast,(R.Eye()-Last)*Rate);Last=R.Eye();
        }
        assert(Limbs==0.);
        assert(std::abs(Last-FRising::Tall)<1e-9 && R.Crouch()==0. && T<FRising::Span+1./Rate+1e-9);
        assert(Fast<170. && "thrown up out of the water");
    }
    FRising R;R.Start(161.);assert(!R.Busy() && R.Crouch()==0.);
    R.Start(100.);R.Stop();assert(!R.Busy() && R.Share()==0. && R.Eye()==FRising::Tall);
    std::puts("The body gets up with the eyes, not ahead of them.");
}
