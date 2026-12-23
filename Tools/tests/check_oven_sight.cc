// Player eyes, fitted worker eyes and the same stamped foot. No second camera.
#include "IriTask.h"
#include "Glance.h"
#include "GlassRow.h"
#include <cassert>
#include <cstdio>
#if !__has_include("OvenSight.h")
int main(){assert(false && "the baker cannot acknowledge a visitor or show a mark");}
#else
#include "OvenSight.h"
using namespace Lemuria;
using S=FOvenSight;
using V=FWorkSight::V;
using F=FWorkSight;
static double Dist(V A,V B){return std::hypot(A.X-B.X,A.Y-B.Y,A.Z-B.Z);}
static void Look(int Rate)
{
    FFilterRun R;
    auto& Work=R.Oven;
    assert(Work.Free() && Work.Ask());
    FBakerLook Baker;
    int Greeting=0,Busy=0,Checked=0;
    const double Dt=1./Rate;
    for(int I=0;I<Rate*12;++I)
    {
        double Phase=Work.Phase();
        FWorkerPose P;FIriTask::Sample(Phase,R.Clock(),P);
        const auto Before=P;FWorkSight::FCues C;
        C.Near=true;C.Guest={1.21,-.57,.09};C.Job={.52,-.08,-.42};C.Track=true;
        Baker.Tick(Work,Dt,C,P);
        if(Baker.Attending() && Work.Invited() && !Phase)++Greeting;
        if(FIriTask::Occupied(Phase)){assert(!Baker.Attending());++Busy;}
        for(int J=1;J<53;++J)if(J!=13 && J!=18)assert(!Dist(P.Turn[J],Before.Turn[J]));
        assert(!Dist(P.Prop[0].At,Before.Prop[0].At) && !Dist(P.Prop[0].Turn,Before.Prop[0].Turn));
        const auto& L=P.Prop[0];
        const V Eye{97.74,-14.15,1.94};
        const auto Dir=F::Minus(V{98.69,-14.,1.58},Eye);
        const auto N=F::Rotate(L.Turn,{0.,0.,-1.});
        const bool Showing=S::Reading(Eye,Dir,L.At,N,Phase);
        const double T=Phase*FIriTask::Duration;
        assert(Showing==(T>=FIriTask::ReadStart && T<=FIriTask::ReadEnd));
        if(Showing)
        {
            ++Checked;
            for(const V Miss:{V{97.74,-12.6,1.94},V{97.74,-15.,1.94},V{98.49,-14.,1.94},V{97.74,-14.,-1.90}})
                assert(!S::Reading(Miss,F::Minus(L.At,Miss),L.At,N,Phase));
            for(const V Miss:{V{},V{0.,0.,1.},V{1.,0.,.71},V{-1.,0.,0.}})
                assert(!S::Reading(Eye,Miss,L.At,N,Phase));
            assert(!S::Reading(Eye,Dir,L.At,{0.,0.,-1.},Phase));
            assert(!S::Reading(Eye,Dir,{98.76,-14.15,1.26},N,Phase));
            assert(!S::Reading(Eye,Dir,L.At,N,0.));
            const V Mark=FBakerLook::Focus(Phase,P);
            if(T>5.10 && T<5.41)assert(Dist(Mark,F::Add(L.At,F::Rotate(L.Turn,{.036,-.032,0.})))<1.e-7);
        }
        if(Work.Busy())assert(!Work.Ask());
        R.Tick(Dt,EDryGardenState::Closed,false);
    }
    assert(!Work.Busy() && !Work.Phase() && !Work.Checks());
    assert(Greeting>.45*Rate && Busy>8.*Rate && Checked>1.17*Rate);
    assert(Work.Free());
    std::printf("%d Hz, %.3f greeting, %.3f read\n",Rate,Greeting*Dt,Checked*Dt);
}
int main()
{
    for(int Rate:{15,30,37,60,101,165})Look(Rate);
    const V Face{98.69,-13.59,1.91};
    int Places=0;
    for(double X:{97.42,97.74,97.92,98.04})for(double Y:{-14.4,-14.2,-14.,-13.93})
    {
        const V Eye{X,Y,1.94};assert(FGlassRow::Free(X,Y,Eye.Z));
        assert(S::Address(Eye,F::Minus(Face,Eye),Face));
        assert(!S::Address(Eye,F::Minus(V{98.76,-14.15,1.26},Eye),Face));
        assert(!S::Address(Eye,F::Minus(Eye,Face),Face));
        assert(!S::Address(Eye,{},Face));++Places;
    }
    for(const V Miss:{V{97.74,-12.6,1.94},V{97.74,-14.,-1.90},V{98.5,-14.,1.94},V{97.74,-13.,1.94}})
        assert(!S::Address(Miss,F::Minus(Face,Miss),Face));
    std::printf("%d ordinary places to ask; neither the board nor the doorway can ask for you.\n",Places);
}
#endif
