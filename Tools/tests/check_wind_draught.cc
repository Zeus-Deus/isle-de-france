// The draught at the east flue should be legible without reading a number.
// A real pressure gate moves as the drawer nears, before the dry interval.
#include "FilterRun.h"
#include "WindRig.h"
#include <cassert>
#include <cstdio>

int main()
{
#ifndef LEMURIA_EAST_DRAUGHT
    assert(false && "the damp basket stops against a blank wall");
#else
    using namespace Lemuria;
    using W=FWindShift;
    using S=W::EStop;
    for(bool Named:{false,true})
    {
        FFilterRun Run;
        if(Named)assert(Run.Ledger.Meter.Restore(7));
        const auto& A=Run.Rind;
        const auto& Tray=A.Basket;
        double Last=0.,Top=0.,Low=0.,Prev=0.,Flow=0.;
        int Moving=0,Docked=0,Close=0;
        constexpr double Dt=1./120.;
        for(int I=0;I<120*380 && Tray.Delivered()<2;++I)
        {
            Run.Tick(Dt,EDryGardenState::Closed,true);
            const auto Pose=FWindRig::Pose(A);
            const double Gap=W::East-Pose.Tray.X;
            const double Open=Pose.Intake;
            assert(std::isfinite(Open+Pose.Tell) && Open>=0. && Open<=1.);
            assert(std::abs(Open-Last)<.031 && std::abs(Pose.Tell-Prev)<.046);
            if(Gap>=.65 || !Tray.Around())assert(Open==0. && Pose.Tell==0.);
            if(Open>0.)
            {
                assert(!Named && Pose.Tray.Z==W::High && Gap<.65);
                assert(Pose.Tell>=.14*Open && Pose.Tell<=.69*Open);
            }
            if(Tray.Stop()==S::Draught)
            {
                ++Docked;
                assert(Open==1. && Gap==0. && Tray.Dose()<W::Need);
                if(Docked==1)Low=Pose.Tell;
                Top=std::max(Top,Pose.Tell);Low=std::min(Low,Pose.Tell);
                Flow+=Open*Dt;
            }
            if(Tray.Stop()==S::Out && Open>0.){assert(Open>=Last);++Moving;}
            if(Tray.Stop()==S::Back && Open>0.){assert(Open<=Last && Tray.Dose()>=W::Need);++Close;}
            Prev=Pose.Tell;Last=Open;
        }
        assert(Tray.Delivered()==2 && Last==0. && Prev==0.);
        if(Named)assert(!Moving && !Docked && !Close && Flow==0.);
        else assert(Moving>50 && Close>50 && Docked>300 && Top-Low>.085);
        std::printf("%s: lifting %d, seated %d, leaving %d; witness %.6f..%.6f radians\n",
                    Named?"pair":"rota",Moving,Docked,Close,Low,Top);
    }
    FFilterRun Long,Slow;
    for(int I=0;I<150;++I)
    {
        Long.Tick(1.603,EDryGardenState::Closed,true);
        for(int J=0;J<100;++J)Slow.Tick(.01603,EDryGardenState::Closed,true);
        auto A=FWindRig::Pose(Long.Rind),B=FWindRig::Pose(Slow.Rind);
        assert(std::abs(A.Tell-B.Tell)<1.e-6 && std::abs(A.Intake-B.Intake)<1.e-6);
    }
#endif
}
