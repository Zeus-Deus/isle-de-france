#include <cassert>
#include <cstdio>
#include <cmath>
#include <algorithm>
#if __has_include("ContactDial.h")
#include "ContactDial.h"
#endif

// A loose hand on an analogue scale, attached to the sounding bar. Its
// response is in audio frames, not a phase-locked free-running animation.
int main()
{
#if !__has_include("ContactDial.h")
    std::puts("no physical receiver at the grate");return 1;
#else
    using Meter=Lemuria::FContactDial;
    for(int Rate:{15,20,24,28,40,60,90,120})
    {
        Meter M;
        auto At=[&](double X,double Y,double Dot,bool Dry=true,bool Still=true){return M.Settle(1./Rate,X,Y,Dot,Dry,Still);};
        for(int I=0;I<2*Rate;++I)
        {
            assert(!At(100.,5.6,.95,false));assert(!At(91.,6.,.95));
            assert(!At(100.,5.6,.95,true,false));assert(!At(100.,5.6,-.9));
            assert(!At(100.,2.,.98));assert(!M.Heard);
        }
        int Calls=0;
        for(int I=0;I<18*Rate;++I)
        {
            if(At(100.03,5.62,.92)){++Calls;assert(I>=.6*Rate && I<.93*Rate);}
        }
        assert(Calls==1 && M.Heard);
        for(int I=0;I<Rate;++I)assert(!At(98.8,5.8,-.4));
        assert(M.Heard);assert(!At(91.,5.8,.4));assert(!M.Heard);
        for(int I=0;I<Rate;++I)if(At(100.,5.6,1.))++Calls;
        assert(Calls==2);
        int Last=-999,Count=0;double MaxNear=0.,MaxFar=0.;
        for(int I=0;I<Rate*10;++I)
        {
            int Frame=I*48000/Rate;double Rise=Meter::Angle(Frame)+48.;
            assert(Rise>=0. && Rise<96.);
            if(Frame<10656 || Frame>231000)assert(Rise<.001);
            if(Frame<100000)MaxNear=std::max(MaxNear,Rise);else MaxFar=std::max(MaxFar,Rise);
            if(Rise>13.){if(I-Last>1)++Count;Last=I;}
        }
        assert(Count==6 && MaxNear>28. && MaxFar>MaxNear*1.35);
    }
    assert(Meter::Angle(-1)==-48. && Meter::Angle(437760)==-48.);
    int Band[3]={};
    for(int I=0;I<Meter::Length;++I)
    {
        int Live=0;
        for(int J=0;J<3;++J)
        {
            const int Source=Meter::Frame(I,J);
            if(Source>=0){assert(Source==J*192000+Band[J]++);++Live;}
        }
        assert(Live>=1 && Live<=2);
    }
    for(int N:Band)assert(N==192000);
    assert(Meter::Length==437760 && Meter::Frame(117120,1)==192000 && Meter::Frame(245760,2)==384000);
    std::puts("Eight rates: requires a quiet look, one response per approach, six deflections, full tails.");
#endif
}
