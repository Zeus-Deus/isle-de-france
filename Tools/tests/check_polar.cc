#include "Windward.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <algorithm>
using namespace Lemuria;

// Physics, not a series of prescribed positions. Different control input
// changes the course. A steady wind changes ground travel, not the polar.
int main()
{
    const auto cruise=[](int Hz,double Bar,double Turn,FAir Air)
    {
        FGlide S;S.X=S.Y=S.Yaw=0.;S.Z=500.;S.Speed=10.2;
        for(int i=0;i<48*Hz;++i)
        {
            auto A=S;S.Advance(1./Hz,Turn,Bar,Air,false);
            assert(std::isfinite(S.X+S.Y+S.Z+S.Roll+S.Yaw+S.Pitch));
            assert(std::hypot(S.X-A.X,S.Y-A.Y)<18./Hz && std::abs(S.Roll-A.Roll)<1.9/Hz);
            assert(S.Z<A.Z && std::abs(S.Roll)<.79 && std::abs(S.Pitch)<.45);
        }
        return S;
    };
    const auto trim=cruise(60,0,0,{}),bar=cruise(60,1,0,{}),slow=cruise(60,-.4,0,{});
    const double ratio=trim.X/(500.-trim.Z);
    std::printf("trim %.3f m/s, %.3f:1, fast %.3f m/s, brake %.3f m/s\n",trim.Speed,ratio,bar.Speed,slow.Speed);
    assert(trim.Speed>9.6 && trim.Speed<10.9 && ratio>8.45 && ratio<9.5);
    assert(bar.Speed>12.5 && bar.Speed<14.6 && bar.Z<trim.Z-22. && slow.Speed<9.1);
    auto blown=cruise(30,0,0,{-2.15,1.8,0.});
    assert(std::abs(blown.X-trim.X+48.*2.15)<.03 && std::abs(blown.Y-48.*1.8)<.03 && std::abs(blown.Z-trim.Z)<.03);
    const auto left=cruise(30,0,-.8,{}),right=cruise(30,0,.8,{});
    assert(left.Yaw<-2. && std::abs(left.Y+right.Y)<.01 && std::abs(left.X-right.X)<.01);
    assert(left.Z<trim.Z-8. && right.Z<trim.Z-8.);
    for(int hz:{15,24,28,30,60,90,120,165})
    {
        const auto turn=cruise(hz,0,.8,{});
        assert(std::hypot(turn.X-right.X,turn.Y-right.Y)<.13 && std::abs(turn.Z-right.Z)<.06);
    }
    auto S=trim;auto Old=S;S.Advance(1./60.,1.,0.,{},false);
    assert(S.Roll>0. && S.Roll<.01 && std::abs(S.Yaw-Old.Yaw)<.001);
    for(int i=0;i<150;++i)S.Advance(1./60.,1.,0.,{},false);
    double bank=S.Roll;assert(bank>.32);
    for(int i=0;i<220;++i)S.Advance(1./60.,0.,0.,{},false);
    assert(std::abs(S.Roll)<.032);
    auto landing=trim;
    for(int i=0;i<72;++i)landing.Advance(1./60.,0.,0.,{},true);
    std::printf("flare speed %.2f sink %.2f, bank response %.2f rad\n",landing.Speed,landing.Sink,bank);
    assert(landing.Speed<6. && landing.Speed>2.7 && landing.Sink<1. && landing.Sink>.04);
}
