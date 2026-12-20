// The carrier and brake have one set of components. Use the same handoff
// through intermediate wet/dry changes and long intervals outside the room.
#include "BrakeRig.h"
#include "NeriTask.h"
#include <cassert>
#include <cstdio>

int main()
{
    using namespace Lemuria;
    for(int Rate:{15,30,60,120})for(int Pile:{1,2})
    {
        FFilterRun Run;
        assert(Run.Ledger.Meter.Restore(Pile==2?7:11));
        int Last=0,Passed=0,Received=0;
        FWorkerPose Before{};
        for(int I=0;I<Rate*278;++I)
        {
            FWorkerPose Worker{};FNeriTask::Sample(Run,Run.Clock(),Worker);
            FWorkerPose R=Worker;
            const auto Brake=FBrakeRig::Pose(Run.Brake);
            bool AtBrake=false;
#ifdef LEMURIA_LIVE_TRANSFER
            AtBrake=Brake.Take(R);
#endif
            const int Count=Run.Brake.Cargo();
            assert(!Count || !Worker.Prop[0].Show);
            assert(AtBrake==bool(Count) && "the hand relinquishes its last load before the freight component takes it");
            for(int J=0;J<3;++J)
            {
                const auto& A=R.Prop[J];
                assert(A.Show==(Worker.Prop[J].Show || Brake.Show[J]));
                if(!A.Show)continue;
                if(!AtBrake)
                {
                    const auto& B=Worker.Prop[J];
                    assert(A.At.X==B.At.X && A.At.Y==B.At.Y && A.At.Z==B.At.Z);
                    assert(A.Turn.X==B.Turn.X && A.Turn.Y==B.Turn.Y && A.Turn.Z==B.Turn.Z);continue;
                }
                const auto& B=Before.Prop[J];
                assert(B.Show && std::abs(A.Turn.Z)==180. && !A.Turn.X && !A.Turn.Y);
                assert(std::abs(A.At.Y-5.98)<1.e-7 && A.At.X>=106.165 && A.At.X<107.241);
                assert(std::abs(A.At.Z-Run.Brake.Deck()-(J?.022+.046*(J-1):0.))<1.e-7);
                const double Delta=std::hypot(A.At.X-B.At.X,A.At.Y-B.At.Y,A.At.Z-B.At.Z);
                assert(Delta*Rate<1.04 && (Last || Delta<.00001));
            }
            if(AtBrake && !Last){assert(Count==Pile);++Passed;}
            if(!AtBrake && Last)
            {
                assert(!R.Prop[0].Show && Before.Prop[0].At.X>107.235 && Run.Brake.Vent()==0.);
                ++Received;
            }
            Before=R;Last=Count;
            Run.Tick(1./Rate,I<Rate*90?EDryGardenState::Salted:EDryGardenState::Drained,true);
        }
        assert(Passed>=4 && Received+int(Last>0)==Passed);
        std::printf("%d Hz, %d filters: %d unbroken handoffs, %d received\n",Rate,Pile,Passed,Received);
    }
}
