// Where Suri's eyes really point, through her own neck, against the fruit.
// usage: check_suri_gaze BIND     (61 rows of parent-local pivots, metres)
#include "SuriTask.h"
#include "Glance.h"
#include <cassert>
#include <cstdio>
#include <fstream>
using namespace Lemuria;
using S=FWorkSight;using V=S::V;using T=FSuriTask;

// Degrees between an eye's axis and its line to a hall point.
static double Miss(const FWorkerPose& P,const V (&Bind)[FWorkerPose::Count],int Eye,V Point)
{
    V Ray=S::Minus(S::Relative(P,Bind,Point),{0.,0.,0.});
    Ray=S::Minus(S::Inverse(P.Turn[13],Ray),Bind[18]);
    Ray=S::Minus(S::Inverse(P.Turn[18],Ray),Bind[59+Eye]);
    Ray=S::Inverse(P.Turn[59+Eye],Ray);
    return 57.29577951308232*std::atan2(std::hypot(Ray.Y,Ray.Z),Ray.X);
}

int main(int argc,char** argv)
{
    assert(argc==2);
    V Bind[FWorkerPose::Count];std::ifstream File(argv[1]);
    for(auto& B:Bind)File>>B.X>>B.Y>>B.Z;
    assert(File);
    int Bad=0;
    for(int Rate:{30,60,101})for(bool Visitor:{false,true})
    {
        FGlance Look;const double H=1./Rate;
        int Inspect=0,On=0,Met=0;double Worst=0.,Sum=0.,Lowest=0.;
        for(int I=0;I<int(2*T::Period*Rate);++I)
        {
            const double Clock=I*H;FWorkerPose P;T::Sample(Clock,P);
            S::FCues C;C.Near=Visitor;
            const V Guest{42.05,-12.02,1.94};
            S::Guest(C,P,Bind,Guest);
            C.Occupied=T::Occupied(Clock);C.Track=true;
            C.Job=S::Relative(P,Bind,T::Focus(Clock,P));
            Look.Tick(H,C);Look.Pose(P);
            Met+=Look.Attending() && Miss(P,Bind,0,Guest)<6. && Miss(P,Bind,1,Guest)<6.;
            Lowest=std::max(Lowest,Look.Down());
            const double Age=T::Cycle(Clock)-(T::Cycle(Clock)<T::Start[1]?T::Start[0]:T::Start[1]);
            // The slow turn in the light: she is judging this piece.
            if(Age<4.1 || Age>6.2)continue;
            const double A=std::max(Miss(P,Bind,0,P.Prop[0].At),Miss(P,Bind,1,P.Prop[0].At));
            ++Inspect;Sum+=A;Worst=std::max(Worst,A);On+=A<5.;
        }
        std::printf("%d Hz visitor=%d: judging mean %.1f worst %.1f deg, %.0f%% on the fruit; met the visitor %.2f s; chin %.1f\n",
                    Rate,Visitor,Sum/Inspect,Worst,100.*On/Inspect,Met*H,Lowest);
        if(On<.95*Inspect)++Bad;
        if(Visitor && Met*H<.5)++Bad;
        if(!Visitor && Met)++Bad;
    }
    if(Bad)std::puts("her eyes are not on the piece she is judging, or she never meets a visitor");
    return Bad?1:0;
}
