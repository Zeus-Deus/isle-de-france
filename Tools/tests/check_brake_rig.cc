// Carry a real load through the second set of hands. Optional argument:
// write the same metre-space transformations used by the game for the
// independent test of the lower platform, transfer, rope and sightlines.
#include "NeriTask.h"
#include <cassert>
#include <cstdio>
#if __has_include("BrakeRig.h")
#include "BrakeRig.h"
#endif

int main(int argc,char** argv)
{
#if !__has_include("BrakeRig.h")
    (void)argc;(void)argv;assert(false && "the goods counter moves without a carriage");
#else
    using namespace Lemuria;
    using Rig=FBrakeRig;
    std::FILE* F=argc==2?std::fopen(argv[1],"wx"):nullptr;
    assert(argc==1 || F);
    for(int Count:{1,2})
    {
        FFilterRun Work;assert(Work.Ledger.Meter.Restore(Count==2?7:11));
        Rig Last{};FWorkerPose OnTop{};int Began=0,Finished=0;bool Ready=false,Recording=false;
        for(int I=0;I<120*84;++I)
        {
            FWorkerPose Body{};FNeriTask::Sample(Work,Work.Clock(),Body);
            Rig Now=Rig::Pose(Work.Brake);
            assert(std::abs(Now.Left+Now.Right-(2.*Rig::Axle-2.*Rig::Knot-1.326+2.514))<1.e-8);
            assert(std::min(Now.Left,Now.Right)>.6);
            assert(std::abs(Now.Tray.Z+Now.Left+Rig::Knot-Rig::Axle)<1.e-8);
            assert(std::abs(Now.Rings.Z+Now.Right+Rig::Knot-Rig::Axle)<1.e-8);
            assert(std::abs(Now.Turn*Rig::Radius-(1.326-Now.Tray.Z))<1.e-8);
            assert(Now.Tray.Y==5.98 && std::abs(Now.Rings.Y-Now.Tray.Y-2.*Rig::Radius)<1.e-8);
            assert(!Work.Brake.Cargo() || !Body.Prop[0].Show);
            assert(Now.Show[0]==bool(Work.Brake.Cargo()) && Now.Show[0]==Now.Show[1]);
            assert(Now.Show[2]==(Work.Brake.Cargo()==2));
            if(Ready)
            {
                assert(std::abs(Now.Left-Last.Left)<.009 && std::abs(Now.Right-Last.Right)<.009);
                assert(std::abs(Now.Turn-Last.Turn)<.028 && std::abs(Now.Shoe-Last.Shoe)<.002);
                assert(std::abs(Now.Finger.X-Last.Finger.X)<.018);
            }
            for(int J=0;J<3;++J)if(Now.Show[J])
            {
                const auto A=Now.Ceramic[J];
                assert(A.Y==5.98 && A.X>=106.165 && A.X<=107.241);
                assert(std::abs(A.Z-Now.Tray.Z-(J?.022+.046*(J-1):0.))<1.e-8);
                const auto B=Last.Show[J]?Last.Ceramic[J]:OnTop.Prop[J].At;
                const auto Dist=std::hypot(A.X-B.X,A.Y-B.Y,A.Z-B.Z);
                if(!Last.Show[J])
                {
                    Began+=J==0;assert(OnTop.Prop[J].Show && Dist<1.e-6);
                    assert(std::abs(std::abs(OnTop.Prop[J].Turn.Z)-180.)<1.e-6);
                }
                assert(Dist<.009);
            }
            if(Last.Show[0] && !Now.Show[0])
            {
                ++Finished;assert(Last.Ceramic[0].X>107.239 && std::abs(Last.Ceramic[0].Z+2.514)<1.e-5);
                assert(Work.Brake.Received()==unsigned(Count));
            }
            // Hold the window through the last turn: the carrier's sway
            // briefly brings the near pin back towards the street.
            Recording=Recording || (Body.Prop[0].Show && Body.Prop[0].At.Y>5.975);
            if(F && Recording && I%2==0)
            {
                std::fprintf(F,"%d %d %d %d %.10f",Count,I,int(Work.Brake.Beat()),Work.Brake.Cargo(),Work.Brake.Age());
                auto Write=[&](FWorkerPose::V V){std::fprintf(F," %.10f %.10f %.10f",V.X,V.Y,V.Z);};
                Write(Now.Tray);Write(Now.Rings);Write(Now.Finger);for(auto A:Now.Ceramic)Write(A);
                std::fprintf(F," %.10f %.10f %.10f %.10f\n",Now.Left,Now.Right,Now.Turn,Now.Shoe);
            }
            if(Finished && Work.Brake.Free())break;
            Ready=true;Last=Now;OnTop=Body;Work.Tick(1./120.,EDryGardenState::Closed,true);
        }
        assert(Began==1 && Finished==1 && Work.Brake.Free());
        std::printf("%d filters, one continuous pose from hand to lower chute and one empty return.\n",Count);
    }
    if(F)assert(std::fclose(F)==0);
#endif
}
