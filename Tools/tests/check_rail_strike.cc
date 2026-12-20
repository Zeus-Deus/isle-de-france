#include "WarmRail.h"
#include <cassert>
#include <cmath>
#include <cstdio>

// A disappearance anywhere in a strip of X is not a catch. Measure the
// actual lateral reach of the head, not just the distance along the wood.
int main(int Count,char**)
{
    using namespace Lemuria;
    FRailAnimal Gecko;
    int Strikes=0,Misses=0;
    double Worst=0.,LastMeal=-1.;
    for(int I=0;I<120*900;++I)
    {
        const auto Last=Gecko;
        Gecko.StepOnce(32.,0.,false);
        assert(Gecko.Meals==Last.Meals || Gecko.Meals==Last.Meals+1);
        if(Last.Bug && !Gecko.Bug && std::abs(Gecko.Ant)<Gecko.Lip)
            assert(Gecko.Meals==Last.Meals+1 && Last.Hiding==false);
        if(Gecko.Meals>Last.Meals)
        {
            assert(!Gecko.Bug && Last.Bug && Gecko.Age-LastMeal>.5);
            LastMeal=Gecko.Age;
            const double Body=Gecko.Heading();
            const double Aim=Body+.255*Gecko.Lookout;
            const double X=Gecko.At+1.5*std::cos(Body)+1.50*std::cos(Aim);
            const double Y=Gecko.Lateral()+1.5*std::sin(Body)+1.50*std::sin(Aim);
            const double Gap=10.*std::hypot(Gecko.Ant-X,Gecko.AntY()-Y);
            Worst=std::max(Gap,Worst);
            assert(Gap<2.8 && "prey credited out of reach of lips");
        }
#if defined(LEMURIA_HUNT_CONTACT)
        if(Gecko.Strike>0. && Last.Strike==0.)++Strikes;
        if(Gecko.Misses>Last.Misses)
        {
            ++Misses;assert(Gecko.Bug && Last.Bug && Gecko.Meals==Last.Meals);
            assert(Gecko.Misses==Last.Misses+1);
        }
        if(Gecko.Meals!=Last.Meals || Gecko.Misses!=Last.Misses)
        {
            if(Count>1)
                std::printf("bite %d %.9f %.9f %.9f %.9f %.9f %.9f %.9f %d\n",
                    int(Gecko.Meals!=Last.Meals),Gecko.At,Gecko.Lateral(),Gecko.Heading(),Gecko.Lookout,
                    Gecko.Breath,Gecko.Ant,Gecko.AntY(),Gecko.BugSign);
            assert(Last.Strike>.82 && Gecko.Strike>.99 && Gecko.Stride<.02);
            assert(std::abs(Gecko.At)<Gecko.Lip && !Gecko.Alarm);
        }
        if(Last.Strike>0. && Last.Strike<.6 && Last.Bug)
        {
            auto Interrupted=Last;
            for(int J=0;J<140;++J)Interrupted.StepOnce(.82,1.,false);
            assert(Interrupted.Meals==Last.Meals && Interrupted.Strike==0.);
        }
#endif
    }
    assert(Strikes>=Gecko.Meals+Misses && Misses>0 && Gecko.Meals>=6);
    std::printf("%d attempts, %d misses, %d meals, worst planar contact %.3f mm\n",Strikes,Misses,Gecko.Meals,Worst);
}
