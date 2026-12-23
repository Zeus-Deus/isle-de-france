// A touch releases the spring. Looking between sides is not a reading.
#include "ExpeditionState.h"
#include "GlassRow.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <limits>
#if __has_include("ProofBench.h")
#include "ProofBench.h"
#endif
using namespace Lemuria;

#ifndef LEMURIA_PROOF_BENCH
int main(){assert(false && "the copy still has no reversible carrier");}
#else
using B=FProofBench;
using P=B::FPoint;
using Target=B::ETarget;

B::FView gaze(P Eye,P Object)
{
    const P Aim{Object.X-Eye.X,Object.Y-Eye.Y,Object.Z-Eye.Z};
    return {Eye,Aim,true,true,true,true,true};
}
int main()
{
    int Ways=0;
    for(int Rate:{15,24,37,60,101})for(double X:{48.41,48.57,48.73})for(double Y:{-11.72,-11.86,-11.98})
    {
        P Eye={X,Y,1.94};assert(FGlassRow::Free(X,Y,Eye.Z));
        const double Dt=1./Rate;
        auto A=gaze(Eye,B::Middle(false)),C=gaze(Eye,B::Middle(true)),H=gaze(Eye,B::Button());
        B Desk;FProofVisit V;int Changed=0,Strikes=0,Stops=0;
        auto run=[&](B::FView View,int Frames,double Mm=.08,bool Here=true,bool Seated=true)
        {
            for(int I=0;I<Frames;++I)
            {
                auto E=Desk.Tick(V,Dt,View,Here,Seated,Desk.Reach()==1.?Mm:-1.);
                Changed+=E.Changed;Strikes+=E.Hit;Stops+=E.Landed;
                assert(Desk.Angle()>=0. && Desk.Angle()<=180.);
            }
        };
        P Back=Eye;Back.Y=-10.1;P Below=Eye;Below.Z=-1.9;
        for(P Wrong:{Back,Below,P{X,-13.,1.94},P{X,Y,std::numeric_limits<double>::quiet_NaN()}})
        {
            run(gaze(Wrong,B::Middle(false)),Rate);assert(!V.Compared() && Desk.Looking()==Target::None);
        }
        for(auto Flag:{&B::FView::Still,&B::FView::Clear,&B::FView::Visit,&B::FView::Fitted})
        {
            auto Miss=A;Miss.*Flag=false;run(Miss,Rate);assert(!V.Compared());
            Miss=H;Miss.*Flag=false;run(Miss,Rate);assert(!Desk.Begin(V,true));
        }
        run(A,Rate,.08,true,false);run(A,Rate,.08,false);run(C,Rate);assert(!Changed && !V.Compared());
        run(A,Rate/3);Desk.Cancel();run(A,Rate/3);assert(!Changed);
        run(A,Rate);assert(Changed==1 && V.Compared() && !V.Right());
        assert(Desk.Looking()==Target::Study && !Desk.Begin(V,true));
        run(H,Rate);assert(Desk.Ready(V) && !Desk.Begin(V,false) && Desk.Begin(V,true));
        run(H,Rate/4);const double Tuck=Desk.Reach();Desk.Cancel();assert(Desk.Reach()==Tuck);
        run(H,Rate);assert(!Desk.Busy() && !Desk.Moving() && !Strikes);
        for(int Fault=0;Fault<5;++Fault)
        {
            run(H,Rate);assert(Desk.Begin(V,true));
            while(Desk.Reach()<1.)run(H,1);
            if(Fault==0)run(H,1,.251);
            if(Fault==1)run(A,1);
            if(Fault==2)run(H,1,.1,false);
            if(Fault==3)run(H,1,.1,true,false);
            if(Fault==4)run(H,1,std::numeric_limits<double>::quiet_NaN());
            run(H,Rate);assert(!Desk.Busy() && !Desk.Moving() && !Strikes && !Stops);
        }
        assert(Desk.Begin(V,true));while(!Strikes)run(H,1);
        assert(Strikes==1 && Desk.Moving() && Desk.Busy() && !Desk.Begin(V,true));
        Desk.Cancel();double Last=Desk.Angle();assert(!Desk.Correct());
        for(int I=0;I<3*Rate;++I)
        {
            run(C,1,.08,false);const double Now=Desk.Angle();
            assert(Now>=Last && Now-Last<460.*Dt);Last=Now;
        }
        assert(!Desk.Busy() && !Desk.Moving() && Stops==1 && Last==180. && !V.Right());
        run(C,Rate,.08,true,false);run(A,Rate);assert(Changed==1 && !V.Right());
        run(C,Rate/3);Desk.Tick(V,.31,C,true,true,.08);run(C,Rate/3);assert(!V.Right());
        run(C,Rate);assert(Changed==2 && V.Right() && Desk.Correct());
        run(H,Rate);assert(Desk.Begin(V,true));run(H,Rate*3);
        assert(Strikes==2 && Stops==2 && Desk.Angle()==0. && V.Right());
        run(A,Rate);assert(Changed==3 && !V.Right());++Ways;
    }
    std::printf("%d approaches, two stops, interrupted stroke, missed grip, handback and independent spring return\n",Ways);
}
#endif
