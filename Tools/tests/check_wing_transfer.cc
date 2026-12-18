#include "Windward.h"
#include <cassert>
#include <cstdio>
#include <cmath>
using namespace Lemuria;

// A portable input history. The integrated version must still make the
// release, bank, flare and foot transfers through real game controls.
int main()
{
#ifndef MORNE_HAS_WING_TRANSFER
    std::fputs("No wing transfer: the pilot cannot leave the shoulder\n",stderr);
    return 1;
#else
    int trips=0;
    for(int hz:{15,24,28,30,60,90,120,165})
    {
        double dt=1./hz;
        FDeparture W;
        assert(!W.Begin(false,true) && !W.Begin(true,false));
        assert(W.Begin(true,true) && !W.Begin(true,true));
        for(int i=0;i<hz*4;++i)W.Step(dt,1.,0.,false,true);
        assert(!W.Flying() && W.Staged() && W.Run==0.);
        assert(W.Undo() && !W.Active());
        for(int j=0;j<3;++j)
        {
            assert(W.Begin(true,true));
            // No launch by holding the button through fitting or while paused.
            for(int i=0;i<hz*3;++i) W.Step(dt,1.,0.,false,true);
            for(int i=0;i<hz;++i) W.Step(dt,0.,0.,false,true);
            assert(W.Staged() && !W.Flying());
            for(int i=0;i<hz;++i) W.Step(dt,1.,0.,false,false);
            assert(W.Staged() && W.Run==0.);
            for(int i=0;i<hz/5;++i) W.Step(dt,1.,0.,false,true);
            for(int i=0;i<hz*2;++i) W.Step(dt,0.,0.,false,true);
            assert(W.Run==0. && W.Staged());
            for(int i=0;i<hz*4 && !W.Flying();++i) W.Step(dt,1.,0.,false,true);
            assert(W.Flying() && !W.Undo() && W.Guide);
            assert(std::abs(W.Wing.X+153.45)<.01 && std::abs(W.Wing.Y-794.5)<.01);
            auto original=W.Wing;
            for(int i=0;i<hz;++i) W.Step(dt,1.,1.,true,false);
            assert(W.Wing.Time==original.Time && W.Wing.Roll==original.Roll && W.Guide);
            for(int i=0;i<hz*2;++i)W.Step(dt,1.,0.,false,true);
            assert(W.Guide && W.Wing.Distance>12.);
            W.Step(dt,0.,0.,false,true);
            if(j==1)
            {
                for(int i=0;i<2*hz;++i) W.Step(dt,0.,.5,false,true);
                assert(!W.Guide && W.Wing.Roll>.19);
                W.Step(dt,0.,0.,true,true);assert(W.Guide);
            }
            if(j==2)
            {
                W.Miss();assert(W.Missed() && !W.Flying());
                assert(W.Undo() && !W.Active());continue;
            }
            for(int i=0;i<hz*300 && W.Flying();++i)
            {
                auto S=W.Wing;W.Step(dt,0.,0.,false,true);
                assert(W.Flying() && W.Wing.Time>S.Time);
                assert(std::hypot(W.Wing.X-S.X,W.Wing.Y-S.Y)<18.*dt);
                if(W.Wing.Z<.158){assert(W.CanLand());W.Touch();break;}
            }
            assert(W.Rollout() && !W.Flying() && W.Wing.Distance>1700.);
            assert(W.Wing.X>40. && W.Wing.X<44. && W.Wing.Y>3.1 && W.Wing.Y<5.2);
            for(int i=0;i<5*hz;++i)W.Step(dt,0.,0.,false,true);
            assert(!W.Active());++trips;
        }
    }
    std::printf("Release guard, takeoff, pause, steering, return, missed landing and %d complete glides\n",trips);
#endif
}
