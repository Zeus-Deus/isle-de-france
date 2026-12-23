// Exercise both drives on the real shift. The boom is outside the aisle
// until the entire cradle has passed the high strip, not just its origin.
#include "FilterRun.h"
#include "RowLight.h"
#if __has_include("WindRig.h")
#include "WindRig.h"
#endif
#include <cassert>
#include <cstdio>

int main()
{
    using namespace Lemuria;
    using W=FWindShift;
    assert(W::High-.029>2.52 && "drawer crosses the standing envelope");
#ifdef LEMURIA_LIVE_GANTRY
    using R=FWindRig;
    auto Fits=[](double A,double B){return std::abs(A-B)<1.e-7;};
    for(bool Named:{false,true})
    {
        FFilterRun Run;
        if(Named)assert(Run.Ledger.Meter.Restore(7));
        const auto& Load=Run.Rind.Basket;
        auto Last=R::Pose(Run.Rind);
        int Samples=0,Climbs=0,Flights=0,Backs=0;
        double Hold=0.;
        constexpr double Dt=1./120.;
        while(Load.Delivered()<2 && Samples<120*380)
        {
            Run.Tick(Dt,EDryGardenState::Closed,true);
            ++Samples;
            const auto P=R::Pose(Run.Rind);
            const double X=P.Tray.X,Z=P.Tray.Z;
            assert(X==Load.Pose().X && P.Tray.Y==W::Lane && Z==Load.Pose().Z);
            assert(Fits(P.Head.X-X,.255) && P.Head.Y==W::Lane && P.Head.Z==R::Beam);
            assert(Fits(P.Sail.X,74.985-W::Setback) && P.Sail.Y==-14.01 && P.Sail.Z==2.214);
            assert(P.Turn==Run.Rind.Wheel());
            // Four wheels remain in rolling contact in either direction.
            assert(Fits((P.Roll-Last.Roll)*R::Radius,X-Last.Tray.X));
            assert(Fits(P.Hub.Z-R::Radius,3.0) && P.Hub.X==P.Head.X);
            assert(Fits(P.Tube(0)+R::Sleeve,R::Beam) && Fits(P.Tube(R::Count-1),Z-.033));
            assert(P.Tube(R::Count-1)-.027<=Z-.05 && Z-.063<W::High);
            for(int I=1;I<R::Count;++I)
            {
                const double Delta=P.Tube(I-1)-P.Tube(I);
                assert(Delta>.005 && R::Sleeve-Delta>.047);
                assert(Fits(R::Size(I),R::Size(I-1)*.82));
            }
            for(const auto& Lamp:FRowLight::Bays)
                if(Lamp.X>X-.45 && Lamp.X<X+.68)assert(std::abs(Lamp.Y-W::Lane)>.625);
            assert(X+.287<75.76-.42 || Z-.063>2.52);
            assert(std::hypot(X-Last.Tray.X,Z-Last.Tray.Z)<1.5*Dt);
            if(Z>W::Low && Z<W::High){++Climbs;assert(X==W::Throat);}
            if(X>W::Throat && X!=Last.Tray.X){++Flights;assert(Z==W::High);if(Last.Tray.X>X)++Backs;}
            if(Load.Stop()==W::EStop::Draught)Hold+=Dt;
            Last=P;
        }
        assert(Load.Delivered()==2 && (Named?Hold==0.:Hold>5.));
        assert(Climbs>600 && Flights>600 && Backs>300);
        std::printf("%s: %d samples, %d vertical, %d crossing, %d west, %.3f seconds over the cold flue\n",
            Named?"pair":"rota",Samples,Climbs,Flights,Backs,Hold);
    }
    std::printf("line %.9f %.9f %.9f %.9f %.9f %.9f %.9f %.9f %.9f %d\n",
        W::Home,W::Throat,W::Window,W::East,W::Lane,W::Low,W::High,R::Beam,R::Sleeve,R::Count);
#else
    assert(false && "nothing carries the drawer after it loses the runners");
#endif
}
