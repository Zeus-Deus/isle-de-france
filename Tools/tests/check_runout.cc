#include "Windward.h"
#include <cassert>
#include <cstdio>
#include <cmath>
using namespace Lemuria;
int main()
{
#ifndef MORNE_HAS_LOADED_STEPS
    std::fputs("Rollout has no supported footfall sequence\n",stderr);
    return 1;
#else
    int passes=0;
    for(int hz:{15,18,24,28,30,60,90,120,165})for(double speed:{3.3,3.8,4.2,5.6})
    {
        double previous[2]={},lift[2]={};int total=0,last=0;
        FRunout end(speed,0.,0.);
        for(int i=1;i<=2*hz;++i)
        {
            FRunout pose(speed,(i-1.)/hz,i/double(hz));
            assert(pose.Forward>=end.Forward && pose.Forward<=speed*100.*FDeparture::BrakeSeconds*.5+.0001);
            for(int j:{0,1})
            {
                auto leg=pose.Sole(j);const double x=pose.Forward+leg.Ahead;
                assert(leg.Lift>=0 && leg.Lift<15. && std::abs(leg.Ahead)<67.);
                if(leg.Contact){++total;assert(j!=last && leg.Lift<.001);last=j;}
                if(i>1 && !leg.Contact && !lift[j] && !leg.Lift)assert(std::abs(x-previous[j])<.001);
                assert(std::abs(x-previous[j])*hz<1730.);
                previous[j]=x;lift[j]=leg.Lift;
            }
            assert(lift[0]*lift[1]==0.);end=pose;
        }
        assert(total>=4 && total<=8);
        for(int j:{0,1})assert(!lift[j] && std::abs(previous[j]-end.Forward-(j?6.:-6.))<.001);
        ++passes;
    }
    std::printf("%d stopping-speed cases with alternating prints and anchored support\n",passes);
#endif
}
