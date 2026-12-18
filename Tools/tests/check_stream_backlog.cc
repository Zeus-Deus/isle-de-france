// Unit test for the live-only frame budget. This is a queue model, not an
// engine timing measurement. A completed camera frame expires after 250 ms.
#include "StreamPacing.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <deque>

namespace
{
// Older controllers changed scene resolution, but never slowed submissions.
template<class T>
auto Rate(T& P,double Now,int InFlight,int Limit,int)
    -> decltype(P.Budget(Now,InFlight,Limit)) { return P.Budget(Now,InFlight,Limit); }
template<class T>
int Rate(T&,double,int,int Limit,long) { return Limit; }

void Exercise(int Limit,double Heavy)
{
    Lemuria::FStreamPacing P(60);
    double Now=0.,LastFresh=0.,Longest=0.,Finish=0.;
    std::deque<double> Queue;
    int Prev=0,Peak=0,Lowest=Limit,After=0,Start=0;
    struct FCopy { double Submitted,Complete; };
    std::deque<FCopy> Frames;
    double LastCopy=0.,Worst=0.;
    int Received=0;
    bool Draining=false;
    while(Now<18.)
    {
        while(!Queue.empty() && Queue.front()<=Now) Queue.pop_front();
        bool Fresh=false;
        while(!Frames.empty() && Frames.front().Complete<=Now)
        {
            Fresh|=Now-Frames.front().Submitted<=.25;
            Frames.pop_front();
        }
        if(Fresh)
        {
            Worst=std::max(Worst,Now-LastCopy);
            LastCopy=Now;
            if(Now>=2. && Now<8.)++Received;
        }
        int Pending=std::min<int>(3,Queue.size());
        // The game can use only the last render thread report, never a
        // prediction of future GPU time or the depth of a transport queue.
        P.Sample(Now,true);
        int Cap=Rate(P,Now,Prev,Limit,0);
        // A 110 ms draw cannot be serviced by submitting every 100 ms.
        // Permit a 125 ms interval only after two outstanding markers;
        // that is also the maximum fresh interval in the audio path.
        if(Prev>=2)Draining=true;
        if(Cap>=10)Draining=false;
        assert(Cap<=Limit && Cap>=(Draining?8:10));
        if(Now<2.)assert(Cap==Limit);
        Prev=Pending;Peak=std::max(Peak,int(Queue.size()));
        Lowest=std::min(Lowest,Cap);
        if(Now>16.)After=Cap;
        if(Now>=2. && Now<8.)++Start;
        double Cost=Now>=2. && Now<8.?Heavy:.024;
        Finish=std::max(Finish,Now)+Cost;
        Queue.push_back(Finish);
        if(Frames.size()<3)Frames.push_back({Now,Finish});
        if(Finish-Now<=.25){Longest=std::max(Longest,Now-LastFresh);LastFresh=Now;}
        Now+=1./Cap;
    }
    std::printf("%d Hz / %.1f ms: peak queued %d, no fresh work %.3f s, min %d, recovered %d\n",
        Limit,1000.*Heavy,Peak,Longest,Lowest,After);
    std::printf("  readable %.2f/s, longest gap %.3f s\n",Received/6.,Worst);
    std::fflush(stdout);
    assert(Peak<=3 && Longest<1. && "offscreen work outruns completion");
    assert(Start>=(Heavy<=.1?60:54) && After==Limit);
    assert(Worst<1. && "completed frames missed their readback deadline");
    assert(Received>=int(4.2/std::max(Heavy,1./Limit)) && "too few readable frames");
    if(Heavy<.05 && Limit>=24)assert(Received>108 && "needlessly throttled slight overload");
}
}

int main()
{
    for(int Cap:{20,24,28,30})
    {
        for(double Heavy:{.042,.059,.073,.085,.097,.110}) Exercise(Cap,Heavy);
        Lemuria::FStreamPacing P(66);
        for(int I=0;I<360;++I)
        {
            double T=double(I)/Cap;
            assert(Rate(P,T,I%6==0?1:0,Cap,0)==Cap);
            assert(P.Sample(T,true)<=66);
        }
        // An idle budget, a disabled cap and a low user cap must not be raised.
        for(int L:{0,6,9,10})for(int I=0;I<24;++I)
            assert(Rate(P,30.+I*.1,3,L,0)==L);
    }
}
