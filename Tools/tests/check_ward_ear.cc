// An occupied man keeps his eyes closed through the thump. On an idle
// shift, a visitor gets one look, not somebody following their every move.
#include "OrenTask.h"
#include "WorkSight.h"
#if __has_include("KeeperLook.h")
#include "KeeperLook.h"
#endif
#include <cassert>
#include <cstdio>

int main()
{
#ifndef LEMURIA_KEEPER_LOOK
    assert(false && "Oren never looks up from his post");
#else
    using namespace Lemuria;
    using V=FWorkerPose::V;
    const auto Length=[](V A){return std::hypot(A.X,A.Y,A.Z);};
    for(int Rate:{15,30,60,120})for(int Load:{1,2})
    {
        FKeeperLook Look;
        FBrakeRun Run;
        const double Dt=1./Rate;
        int Seen=0,Close=0,Still=0,Arrival=0;double Peak=0.,Clock=0.;
        double First=-1.,Next=-1.;
        FWorkerPose Last;bool New=true;
        auto Frame=[&](bool Near,bool Tap,V Guest=V{1.18,.66,.23})
        {
            FWorkerPose Body,Base;
            FOrenTask::Sample(Run,Clock,Base);Body=Base;
            FWorkSight::FCues C;C.Guest=Guest;C.Near=Near;C.Mounted=true;C.Tap=Tap;
            C.Head={0.,0.,.099};C.Eye[0]={.094,.032,.055};C.Eye[1]={.094,-.032,.055};
            Look.Tick(Run,Dt,C,Body);
            for(int J=0;J<61;++J)
            {
                auto D=FWorkSight::Minus(Body.Turn[J],Base.Turn[J]);
                if(J!=13 && J!=18 && J!=59 && J!=60 && J!=55 && J!=58)assert(Length(D)<1.e-9);
                assert(std::isfinite(Length(Body.Turn[J])));
            }
            if(!New)Peak=std::max(Peak,Length(FWorkSight::Minus(Body.Turn[18],Last.Turn[18]))/Dt);
            if(Look.Attending())
            {
                assert(Near && !FOrenTask::Occupied(Run));++Seen;
                if(First<0.)First=Clock;
            }
            if(Run.Beat()==FBrakeRun::EBeat::Set && Run.Age()<.13)
            {
                assert(!Look.Attending() && Body.Turn[53].Y==22.);
                for(int J:{13,18,55,58,59,60})assert(Length(FWorkSight::Minus(Body.Turn[J],Base.Turn[J]))<1.e-6);
                ++Close;
            }
            if(Look.Attending() && Body.Turn[18].Z>8. && Body.Turn[59].Z>2.)++Arrival;
            New=false;Last=Body;Clock+=Dt;Run.Tick(Dt);
        };
        for(int I=0;I<Rate*2;++I)Frame(false,false);
        assert(!Seen);
        for(int I=0;I<Rate*6;++I)Frame(true,false);
        assert(Seen>Rate*.42 && Seen<Rate*2 && First>2.16 && First<2.8 && Arrival>0);
        Still=Seen;for(int I=0;I<Rate*5;++I)Frame(true,false);assert(Seen==Still);
        Next=Clock;First=-1.;for(int I=0;I<Rate*3;++I)Frame(true,I==0);
        assert(Seen>Still+Rate*.67 && First>Next+.045 && First<Next+.38);
        assert(Run.Send(Load));
        for(int I=0;I<Rate*24;++I)Frame(true,Run.Beat()==FBrakeRun::EBeat::Lower && Run.Age()>3.8);
        assert(Run.Free() && Close && Peak<115.);
        Still=Seen;for(int I=0;I<Rate*3;++I)Frame(false,true);
        for(int I=0;I<Rate*3;++I)Frame(true,true,{-1.,0.,0.});
        assert(Seen==Still);
        std::printf("%d Hz, %d: %d samples of attention, %d at impact; peak head speed %.2f deg/s\n",Rate,Load,Seen,Close,Peak);
    }
#endif
}
