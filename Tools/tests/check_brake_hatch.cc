// Watch a delivery at the lower cabinet. Interlock the fork and the slat
// through the exchange; a credited stack may not disappear in plain sight.
#include "BrakeRig.h"
#include <cassert>
#include <cstdio>

int main(int argc,char** argv)
{
#ifndef LEMURIA_LAUNDRY_HATCH
    (void)argc;(void)argv;assert(false && "the receiving cabinet is open when the load is removed");
#else
    using namespace Lemuria;
    using Beat=FBrakeRun::EBeat;
    std::FILE* File=argc==2?std::fopen(argv[1],"wx"):nullptr;
    assert(argc==1 || File);
    for(int Rate:{15,24,30,60,120,165})for(int Count:{1,2})
    {
        FBrakeRun Run;
        auto Last=FBrakeRig::Pose(Run);
        assert(Last.Hatch.Z==Run.Foot && Run.Send(Count));
        double Covered=0.,Wait=0.;int Opened=0,Shut=0;bool WasOpen=false;
        for(int I=0;I<Rate*30;++I)
        {
            auto R=FBrakeRig::Pose(Run);
            const double Gap=R.Hatch.Z-Run.Foot;
            const bool Open=Gap>.10;
            if(Open!=WasOpen){if(Open)++Opened;else ++Shut;WasOpen=Open;}
            assert(R.Hatch.X==106.722 && R.Hatch.Y==Run.BedY && Gap>=0. && Gap<=.206);
            assert(std::abs(R.Hatch.Z-Last.Hatch.Z)*Rate<.79);
            if(std::abs(R.Finger.X-R.Hatch.X)<.172)assert(Gap>.18);
            if(Gap>.001)assert(Run.Down()==1.);
            if(Run.Beat()==Beat::Pass)Covered=Gap==0.?Covered+1./Rate:0.;
            if(Run.Received() && Run.Age()<.35 && Run.Beat()==Beat::Return)
            {
                assert(Gap==0. && Run.Transfer()==1. && Covered>.24 && !Run.Cargo());
                Wait+=1./Rate;
            }
            if(File && Rate==120 && Run.Down()==1.)
                std::fprintf(File,"%d %d %d %d %.10f %.10f %.10f %.10f %.10f\n",Count,I,int(Run.Beat()),Run.Cargo(),
                    Run.Age(),R.Hatch.X,R.Hatch.Y,R.Hatch.Z,R.Finger.X);
            if(Run.Free())break;
            Last=R;Run.Tick(1./Rate);
        }
        assert(Opened==2 && Shut==2 && Wait>.27 && Run.Free() && Run.Received()==unsigned(Count));
        std::printf("%d Hz, %d filters: shielded %.3f s before receipt and %.3f s after\n",Rate,Count,Covered,Wait);
    }
    if(File)assert(std::fclose(File)==0);
#endif
}
