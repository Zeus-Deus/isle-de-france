#include "Quay.h"
#include <cassert>
#include <cstdio>
using namespace Lemuria;

// Stopping between nosings may leave a boot short of its unconstrained
// rest point. It mustn't keep tapping to reach the middle of the same step.
int main()
{
    int Total=0,Bad=0;
    for(int Rate:{15,30,60,90,120})for(double Y:{-72.,-28.,0.,12.,18.,22.,41.,174.,350.,398.,612.,761.,822.})
    for(int Angle=-180;Angle<180;Angle+=15)for(int Dir:{-1,1})
    {
        FQuay Q;double H=1./Rate;int Late=0;
        for(int I=-Rate;I<Rate*6;++I)
        {
            const double T=I*H,Speed=I<0?Dir*92.:0.;
            const double Foot=Y+T*Speed;
            const double Eye=100.*FFreightStair::WalkEye(109.29,Foot*.01,-1.90);
            const int Landed=Q.Tick(10929.,Foot,Angle,0.,Speed,H,Eye);
            if(T>3. && (Landed>=0 || Q.Gait.Swing>=0))++Late;
        }
        if(Late && ++Bad<=4)std::fprintf(stderr,"Restless boot: %d Hz, y %.2f facing %d dir %d late %d\n",Rate,Y,Angle,Dir,Late);
        ++Total;
    }
    std::printf("%d of %d stops still moving\n",Bad,Total);std::fflush(stdout);
    assert(!Bad && "steps continue without any movement or turn");
}
