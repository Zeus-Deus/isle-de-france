#include "WorkRig.h"
#include "FilterRun.h"
#include <cassert>
#include <cstdio>
#include <limits>
#if __has_include("Glance.h")
#include "Glance.h"
#endif

// A tired measurer, a moving carrier, and someone they don't know. A
// person in the passage is not an unlimited command to rotate two heads.
int main()
{
#ifndef LEMURIA_LOOK_AHEAD
    assert(false && "the workers never acknowledge a knock");
#else
    using namespace Lemuria;
    for(int Rate:{15,24,30,40,60,90,120,165})
    {
        double Dt=1./Rate;
        FGlance G;FGlance::FCues C;
        C.Job={1.,-.16,-.6};C.Guest={2.,.98,.07};
        auto Sample=[&](double Seconds)
        {
            for(int I=0;I<std::lround(Seconds*Rate);++I)G.Tick(Dt,C);
        };
        Sample(1.);assert(!G.Attending() && G.Down()>9. && G.Turn()<0.);
        C.Near=true;C.Occupied=true;C.Tap=true;G.Tick(Dt,C);C.Tap=false;
        Sample(.68);assert(!G.Attending());
        C.Occupied=false;Sample(.24);assert(G.Attending());
        const auto Prior=G;const auto Clock=G.Age();
        G.Tick(0.,C);G.Tick(std::numeric_limits<double>::quiet_NaN(),C);
        assert(G.Age()==Clock && G.Turn()==Prior.Turn());
        Sample(.74);assert(G.Attending() && G.Turn()>12. && G.Down()<5.);
        FWorkerPose P;P.Turn[1].Y=6.;P.Turn[21].Z=8.;P.Root.X=71.;G.Pose(P);
        assert(P.Turn[1].Y==6. && P.Turn[21].Z==8. && P.Root.X==71.);
        assert(P.Turn[18].Z>5. && P.Turn[13].Z>2.);
        assert(P.Turn[59].Z>2. && P.Turn[60].Z>2.);
        C.Glare=true;Sample(.52);assert(!G.Attending() && G.Down()>8.);
        C.Glare=false;Sample(3.);assert(!G.Attending() && G.Turn()<0.);
        C.Guest={-1.,.04,0.};C.Tap=true;G.Tick(Dt,C);C.Tap=false;
        Sample(.6);assert(!G.Attending());
        C.Guest={1.8,-1.03,-.12};C.Near=false;Sample(3.);assert(!G.Attending());
        C.Near=true;Sample(1.);assert(G.Attending() && G.Turn()<-8.);
        Sample(4.);assert(!G.Attending());
        int Visits=0,Blinks=0;
        double Old=G.Turn(),Lid=0.;
        for(int I=0;I<Rate*25;++I)
        {
            G.Tick(Dt,C);Visits+=G.Attending();
            FWorkerPose A;G.Pose(A);
            assert(std::abs(G.Turn()-Old)/Dt<138. && std::abs(G.Turn())<=37.);
            Old=G.Turn();
            const double New=A.Turn[53].Y;
            if(Lid<19. && New>=19.)++Blinks;
            assert(New<=22.6 && New>=0. && New==A.Turn[56].Y);
            assert(std::abs(A.Turn[59].Z)<=14. && std::abs(A.Turn[60].Z)<=14.);
            Lid=New;
        }
        assert(!Visits && Blinks>=3 && Blinks<11);
        std::printf("%d Hz, %d blinks: the job resumes, no fixed stare\n",Rate,Blinks);
    }
#endif
}
