#include "Quay.h"
#include <cassert>
#include <cstdio>
using namespace Lemuria;

// A support chosen before tread placement can put two soles on one spot.
// A mover can also start a new step whose constrained endpoint is its start.
int main()
{
    int Stops=0,Still=0,Closed=0,Taps=0;double Near=100.,Far=0.;
    for(int Rate:{15,30,60,90})for(int Way:{-1,1})for(bool Freight:{false,true})
    for(int Offset=-17;Offset<=17;Offset+=2)for(int Angle=-180;Angle<180;Angle+=15)
    {
        double H=1./Rate;FQuay Q;
        for(int I=-Rate;I<Rate*4;++I)
        {
            double T=H*I,V=I<0?Way*91.:0.;
            double X=Freight?10929.:8386.+Offset+V*T,Y=Freight?351.+Offset+V*T:-210.;
            const double Eye=FOverhang::WalkEye(X*.01,Y*.01)*100.;
            const auto Old=Q;
            const int Landed=Q.Tick(X,Y,Angle,Freight?0.:V,Freight?V:0.,H,Eye);
            auto& L=Q.Boot[0];auto& R=Q.Boot[1];
            assert(!L.Moving || !R.Moving);
            double Distance=std::hypot(L.X-R.X,L.Y-R.Y);
            Near=std::min(Near,Distance);
            if(Distance<12.)++Closed;
            if(Old.Gait.Swing<0 && Q.Gait.Swing>=0)
            {
                auto& S=Q.Gait.Step;
                if(std::hypot(S.AimX-S.FromX,S.AimY-S.FromY)<1.9 && std::abs(S.Delta)<10.)++Taps;
            }
            for(int J=0;J<2;++J)
            {
                auto& A=Q.Boot[J];auto& B=Old.Boot[J];
                Far=std::max(Far,std::hypot(A.X-X,A.Y-Y));
                if(Old.Loaded && !A.Moving && !B.Moving)assert(A.X==B.X && A.Y==B.Y && A.Z==B.Z);
                if(!A.Moving)assert(A.X==FQuay::Land(A.X) && A.Y==FQuay::Across(A.X,A.Y));
            }
            if(T>2.65 && (L.Moving || R.Moving || Landed>=0))++Still;
        }
        ++Stops;
    }
    std::printf("%d stops, minimum spacing %.4f, max lag %.4f. Close %d, zero-length taps %d, late %d\n",Stops,Near,Far,Closed,Taps,Still);
    std::fflush(stdout);
    assert(!Closed && !Still && !Taps && Far<59.);
}
