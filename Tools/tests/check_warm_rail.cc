#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <limits>
#if __has_include("WarmRail.h")
#include "WarmRail.h"
#endif

// Real game dimensions, local centimetres. The simulator receives no camera
// vectors or objectives. A nearby disturbance may interrupt a feed.
int main()
{
#if !__has_include("WarmRail.h")
    assert(false && "nothing inhabits the old gate");
#else
    using namespace Lemuria;
    for(int Rate:{15,24,30,40,60,90,120})
    {
        FWarmRail A,B;
        const double H=1./Rate;
        const auto Start=A.Age;
        A.Tick(-1.,0.,0.,false);A.Tick(std::numeric_limits<double>::quiet_NaN(),0.,0.,false);
        assert(A.Age==Start);
        int Paused=0,Travel=0,Hide=0,Hunt=0;double RestCycle=0.;
        double Near=100.,Far=-100.;
        for(int I=0;I<Rate*240;++I)
        {
            auto Last=A;A.Tick(H,45.,0.,false);B.Tick(H,45.,0.,false);
            assert(std::abs(A.Age-B.Age)<1.e-7 && A.At==B.At && A.Sign==B.Sign);
            assert(std::abs(A.At)<=40. && std::abs(A.Lateral())<1.6);
            assert(std::abs(A.At-Last.At)<H*22.+.001);
            assert(A.Stride>=0. && A.Stride<=1. && A.Cycle>=0. && A.Cycle<6.284);
            assert(A.Breath>=0. && A.Breath<12.567 && std::abs(A.Lookout)<=1.);
            if(A.Sign!=Last.Sign)assert(A.Concealed() && Last.Concealed());
            if(A.Concealed()){++Hide;continue;}
            if(A.At==Last.At && A.Stride==0. && Last.Stride==0.)
            {
                ++Paused;assert(A.Cycle==Last.Cycle && A.Breath!=Last.Breath);RestCycle=A.Cycle;
            }
            else ++Travel;
            if(A.Hunting())++Hunt;
            Near=std::min(Near,A.At);Far=std::max(Far,A.At);
        }
        assert(Far-Near>53. && Travel>Rate*10 && Paused>Rate*10 && Hide>Rate*3 && Hunt>Rate);
        assert(A.Meals>0 && A.Meals<18 && RestCycle>0.);
        // Step behind an animal as soon as it has cleared the band. It
        // must continue to shelter; a distant observer sees a different day.
        for(int I=0;I<Rate*90 && std::abs(A.At)>14.;++I){A.Tick(H,45.,0.,false);B.Tick(H,45.,0.,false);}
        assert(std::abs(A.At)<14.1);
        auto Alone=A;auto Low=A;
        const int Fed=A.Meals;
        for(int I=0;I<Rate*5;++I){A.Tick(H,.86,1.9,false);B.Tick(H,45.,0.,false);Low.Tick(H,.86,.04,true);}
        assert(A.Concealed() && A.Alarm>0. && A.Meals==Fed && Low.Alarm==0.);
        assert(A.Alarm!=B.Alarm && A.Age>Alone.Age+4.9);
        for(int I=0;I<Rate*4;++I){A.Tick(H,.46,0.,true);assert(A.Concealed());}
        bool Emerged=false;
        for(int I=0;I<Rate*45;++I){A.Tick(H,1.23,.0,true);Emerged|=!A.Concealed();}
        assert(Emerged && A.Alarm==0.);
        std::printf("%d Hz, %.1f cm foraging span, %d meals, refuge and recovery passed.\n",Rate,Far-Near,B.Meals);
    }
#endif
}
