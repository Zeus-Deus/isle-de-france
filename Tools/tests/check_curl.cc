#include <cassert>
#include <cmath>
#include <cstdio>
#include "Sluice.h"
#if __has_include("PullHand.h")
#include "PullHand.h"
#endif

// A fresh input must bring the fingers round both barrels before they
// move. Each reverse slide has to retrace the same non-intersecting band.
int main()
{
#if !__has_include("PullHand.h")
    std::fputs("no poses between the outstretched fingers and locked hand\n",stderr);return 1;
#else
    using namespace Lemuria;
    for(int Rate:{15,20,24,28,30,40,48,60,90,120})
    {
        FSluice Door;
        for(int I=0;I<2;++I)
        {
            const double X=9.12+I*10.;
            assert(Door.Pull(I,X,-1.65,-1.45,-30.,-7.5,true));
            int Seen=0,Last=0;bool Took=false,Done=false;
            const int Sequence[]={0,1,2,3,4,3,2,1,0};
            const double Lower[]={15.,12.,6.,0.,0.},Upper[]={15.,15.,12.,6.,0.};
            for(int K=1;K<=Rate*9;++K)
            {
                const double Dt=1./Rate,T=K*Dt,Old=Door.Handle[I];
                Door.Step(Dt,X,true);
                const auto P=FPullHand::Pose(T);
                assert(P.Skin>=0 && P.Skin<=4 && P.Mm>=Lower[P.Skin]-1e-8 && P.Mm<=Upper[P.Skin]+1e-8);
                if(P.Skin!=Last){++Seen;assert(Seen<9 && Sequence[Seen]==P.Skin);Last=P.Skin;}
                if(Door.Handle[I]!=Old)
                {
                    assert(P.Skin==4 && !Done && P.Mm==0.);
                    Took=true;
                }
                if(Door.Handle[I]==1. && Last!=4)Done=true;
            }
            assert(Seen==8 && Took && Done && Door.Through(I));
        }
        std::printf("%d Hz: both pulls reached, curled, wound and released in order\n",Rate);
    }
    for(int J=1;J<=210;++J)
    {
        const double T=J*.001;
        const auto In=FPullHand::Pose(.18+T),Out=FPullHand::Pose(FPullHand::Free-T);
        assert(std::abs(In.Mm-Out.Mm)<1.e-6);
        assert(FPullHand::Pose(.18+T-.001).Mm>=In.Mm-1.e-6);
    }
#endif
}
