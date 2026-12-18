#include <cassert>
#include <cstdio>
#include <cmath>
#if __has_include("Sluice.h")
#include "Sluice.h"
#endif

// From the flooded lip into the independent pool. Both leaves must never
// permit a line between the sea and the bath, even for one frame.
int main()
{
#if !__has_include("Sluice.h")
    std::fputs("no interlocked channel\n",stderr);return 1;
#else
    using namespace Lemuria;
    for(int Rate: {15,20,24,28,40,60,90,120})
    {
        FSluice Door;
        double T=0.,H=1./Rate;
        const auto Run=[&](double X,double Seconds,bool Here=true)
        {
            for(int I=0;I<std::lround(Seconds*Rate);++I)
            {
                FSluice Old=Door;Door.Step(H,X,Here);T+=H;
                assert(Door.Raise[0]*Door.Raise[1]==0.);
                for(int J=0;J<2;++J)
                {
                    const double Delta=std::abs(Door.Raise[J]-Old.Raise[J]);
                    assert(Delta<=H*.88 && Door.Raise[J]>=0. && Door.Raise[J]<=1.);
                    if(!Here)assert(Delta==0. && Door.Handle[J]==Old.Handle[J] && Door.Hold==Old.Hold);
                    if(std::abs(X-11.-10.*J)<2.05)assert(Door.Raise[J]>=Old.Raise[J]);
                }
                assert(Door.Head>=0. && Door.Head<=1.);
                if(Door.Raise[0]>0.)assert(Door.Head==0.);
                if(Door.Raise[1]>0.)assert(Door.Head==1.);
            }
        };
        assert(!Door.Through(0) && !Door.Through(1));
        assert(!Door.Pull(0,8.,-.25,-1.45,0.,0.,true));
        assert(!Door.Pull(0,9.12,-1.68,-1.45,145.,0.,true));
        assert(!Door.Pull(1,19.12,-1.68,-1.45,-26.,0.,true));
        assert(!Door.Pull(0,9.12,-1.68,-1.45,-26.,0.,false));
        assert(Door.Pull(0,9.12,-1.68,-1.45,-26.,-8.,true));
        Run(9.12,.37);assert(Door.Handle[0]==0. && !Door.Through(0));
        Run(9.12,.32);assert(Door.Handle[0]>.4 && !Door.Through(0));Run(9.12,3.,false);
        assert(!Door.Pull(0,9.12,-1.68,-1.45,-26.,-8.,true));Run(9.12,4.);
        assert(Door.Through(0) && !Door.Through(1));Run(11.,16.);assert(Door.Through(0));
        assert(!Door.Pull(1,19.,-1.6,-.3,-26.,-8.,true));
        assert(Door.Pull(1,19.12,-1.68,-1.45,-26.,-8.,true));
        Run(12.32,6.);assert(Door.Through(0));Run(18.,2.8);assert(!Door.Through(0) && !Door.Through(1));
        Run(18.,6.);assert(!Door.Through(0) && Door.Through(1));
        Run(21.,8.);assert(Door.Through(1));Run(34.,14.);assert(Door.Through(1));
        // The inner leaf holds its seat while the diver is in the race.
        // A return stroke through the chamber automatically recovers the first.
        Run(21.3,.57);Run(19.2,3.);assert(Door.Through(1));
        Run(15.7,9.);assert(Door.Through(0) && !Door.Through(1));Run(11.,3.);Run(2.,6.);
        assert(!Door.Through(0) && !Door.Through(1) && Door.Head==0.);
        assert(Door.Pull(0,9.12,-1.68,-1.45,-26.,-8.,true));
        std::printf("%d Hz, %.2f s; reach, hold, handback, reversal and reset\n",Rate,T);
    }
#endif
}
