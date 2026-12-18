#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#if __has_include("PoolWake.h")
#include "PoolWake.h"
#endif

// Moving, submerged, grounded, still and handed back are distinct. The
// wake stays at the position of the contact, never a disc on the camera.
int main()
{
#if !__has_include("PoolWake.h")
    std::puts("no moving contact on the second waterline");return 1;
#else
    using Lemuria::FPoolWake;
    for(int Rate:{15,20,24,28,40,60,90,120})
    {
        FPoolWake W;const double H=1./Rate;
        auto idle=[&](){for(auto R:W.Rings)assert(R.Age<0.);};
        idle();
        for(int I=0;I<Rate*3;++I)
        {
            W.Tick(H,true,76.+I*H,-2.1,-.97);idle();
        }
        for(int I=0;I<Rate*3;++I)W.Tick(H,true,79.,-2.1,.154);
        idle();
        int Hits=0;double Previous=-1.;
        for(int I=1;I<=6*Rate;++I)
        {
            const double X=79.+I*H;
            const int Before=W.Next;W.Tick(H,true,X,-2.1,.154+std::max(0.,X-81.)*.38);
            if(Before!=W.Next)
            {
                ++Hits;auto R=W.Rings[Before];
                assert(R.Age>=0 && R.Age<.1 && std::abs(R.X-X)<.07 && std::abs(R.Y+2.1)<.25);
                assert(Previous<0. || (R.X-Previous>.27 && R.X-Previous<.55));Previous=R.X;
            }
            for(auto R:W.Rings)if(R.Age>=0.)assert(X>=R.X && X-R.X<R.Age+.1 && R.Age<=1.65);
        }
        assert(Hits>=11 && Hits<=16);
        const auto Last=W;W.Tick(0.,true,900.,760.,.1);
        for(int J=0;J<4;++J)assert(W.Rings[J].Age==Last.Rings[J].Age && W.Rings[J].X==Last.Rings[J].X);
        for(int I=0;I<Rate*2;++I)W.Tick(H,true,85.,-2.1,1.94);
        idle();
        W.Tick(H,true,78.,-2.1,.15);idle();
        for(int I=0;I<Rate;++I)W.Tick(H,true,78.,-2.1+I*H,.14);
        assert(W.Rings[(W.Next+3)%4].Age>=0.);
        W.Tick(H,false,78.,-2.,.154);idle();
        std::printf("%d Hz, %d anchored impulses, dry, submerged, pause and withdrawal clear\n",Rate,Hits);
    }
#endif
}
