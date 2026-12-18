#pragma once
#include <algorithm>

namespace Lemuria
{
// Live-only budgets. Keep viewport geometry, the played camera, simulation
// step, lighting model and video protocol fixed.
struct FStreamPacing
{
    int Limit,Scale;
    int Slow=0;
    double Last=-1.,Headroom=0.;
    double RecoverAt=0.;
    int Cap=0,Behind=0;
    explicit FStreamPacing(int Ceiling=100) : Limit(std::clamp(Ceiling,48,100)),Scale(Limit) {}
    // An offscreen viewport has no swapchain to throttle a burst of CPU
    // submissions. When two prior GPU markers are still outstanding, give
    // the queue room to drain. Never wait for a fence or slow the input
    // thread to the rate of an individual viewer. Probe up in small steps.
    int Budget(double Now,int Pending,int Requested)
    {
        if(Requested<=10)return Requested;
        if(!Cap || Cap>Requested)Cap=Requested;
        if(Pending>=2)
        {
            // Two 100+ ms frames won't drain on the normal idle clock.
            // The mix and controller both admit a 125 ms interval.
            Cap=8;Behind=0;
        }
        else if(Pending && ++Behind>=2)
        {
            if(Cap>10)Cap=std::max(10,Cap-3);
            Behind=0;
        }
        if(Pending)RecoverAt=Now+.22;
        else
        {
            Behind=0;
            if(Cap<Requested && Now>=RecoverAt)
            {
                Cap=std::min(Cap+2,Requested);
                RecoverAt=Now+.35;
            }
        }
        return Cap;
    }
    int Sample(double Now,bool Active)
    {
        const double Delay=Now-Last;
        if(!Active || Last<0. || Delay<=0.)
        {
            Slow=0;Headroom=0.;Last=Active?Now:-1.;return Scale;
        }
        Last=Now;
        // A single missed deadline (including a pipeline compile) isn't
        // evidence of sustained overload. Avoid chasing the idle cap.
        Slow=Delay>.054?Slow+1:std::max(0,Slow-1);
        if(Slow>=3)
        {
            Scale=std::max(48,Scale-(Delay>.095?24:6));
            Slow=0;Headroom=0.;
        }
        else if(Delay<.040)
        {
            Headroom+=Delay;
            if(Headroom>=2.4){Scale=std::min(Limit,Scale+4);Headroom=0.;}
        }
        else Headroom=std::max(0.,Headroom-2.*Delay);
        return Scale;
    }
};
}
