// An unloaded catch clicks once. A sprung leaf lands separately. Neither
// should sound like the clatter of a wet laundry press elsewhere in the row.
#include "IntakeAudio.h"
#include <cassert>
#include <cstdio>
#include <limits>
using namespace Lemuria;
#ifndef LEMURIA_PROOF_SOUNDS
int main(){assert(false && "nothing answers the finger on the copy bench");}
#else
int main()
{
    FIntakeAudio Free,Door,Left,Right,Far,Bad,Quiet;
    Free.Catch(false,.62f,.35f);Door.Catch(true,.62f,.35f);
    Left.Catch(false,.8f,-.8f);Right.Catch(false,.8f,.8f);
    Far.Catch(true,18.f,.1f);Bad.Catch(true,.7f,std::numeric_limits<float>::quiet_NaN());
    Quiet.Catch(false,-.5f,.5f);
    double Tap=0.,Crash=0.,Delta=0.,Pan=0.,Peak=0.;
    for(int I=0;I<48000;++I)
    {
        const auto A=Free.Next(),B=Door.Next(),C=Left.Next(),D=Right.Next();
        const auto Z=Far.Next(),Y=Bad.Next(),X=Quiet.Next();
        assert(!Z.L && !Z.R && !Y.L && !Y.R && !X.L && !X.R);
        assert(C.L==D.R && C.R==D.L && std::isfinite(C.L+D.R));
        Tap+=A.L*A.L;Crash+=B.L*B.L;Delta+=std::abs(A.L-B.L);Pan+=C.L*C.L-C.R*C.R;
        Peak=std::max(Peak,double(std::max(std::abs(C.L),std::abs(B.R))));
        if(I>34000)assert(!A.L && !A.R && !B.L && !B.R);
    }
    assert(Tap>.01 && Crash>Tap && Delta>1. && Pan>.1 && Peak<.25);
    std::printf("Catch %.5f, stop %.5f, peak %.4f, mirrored stereo and silence after release\n",Tap,Crash,Peak);
}
#endif
