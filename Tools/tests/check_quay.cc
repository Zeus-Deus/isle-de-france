#include <cassert>
#include <cmath>
#include <cstdio>
#include "Footing.h"
#if __has_include("Quay.h")
#include "Quay.h"
#endif

// Traverse both ways. An ankle planted beneath the eye must remain
// fixed until it actually lifts, even while looking across the counter.
int main()
{
#if !__has_include("Quay.h")
    std::fputs("no submerged stair contacts\n",stderr);return 1;
#else
    using namespace Lemuria;
    for(int Rate:{15,24,28,40,60,90})
    {
        FQuay Q;const double H=1./Rate;double Span=0.,Closest=100.,Jump=0.;int N=0;
        auto Sample=[&](double X,double Y,double Yaw,double U,double V)
        {
            auto Old=Q;N+=Q.Tick(X,Y,Yaw,U,V,H)>=0;
            const auto& L=Q.Boot[0];const auto& R=Q.Boot[1];
            Closest=std::min(Closest,std::hypot(L.X-R.X,L.Y-R.Y));
            for(int I=0;I<2;++I)
            {
                auto A=Q.Boot[I],B=Old.Boot[I];
                assert(A.Z+1.e-6>=100.*FOverhang::Floor(.01*A.X,.01*A.Y));
                Span=std::max(Span,std::hypot(A.X-X,A.Y-Y));
                if(!Old.Loaded)continue;
                if(!A.Moving && !B.Moving)assert(A.X==B.X && A.Y==B.Y && A.Z==B.Z);
                Jump=std::max(Jump,std::abs(A.Z-B.Z)*Rate);
            }
        };
        for(int I=0;I<6*Rate;++I)Sample(8200.+I*H*95.,-210.,0.,95.,0.);
        for(int I=0;I<2*Rate;++I)Sample(8770.,-210.,I*H*45.,0.,0.);
        for(int I=0;I<8*Rate;++I)Sample(8770.,-210.+I*H*95.,90.,0.,95.);
        for(int I=0;I<2*Rate;++I)Sample(8770.,550.,90.+I*H*90.,0.,0.);
        for(int I=0;I<8*Rate;++I)Sample(8770.,550.-I*H*95.,270.,0.,-95.);
        for(int I=0;I<2*Rate;++I)Sample(8770.,-210.,270.-I*H*45.,0.,0.);
        for(int I=0;I<6*Rate;++I)Sample(8770.-I*H*95.,-210.,180.,-95.,0.);
        std::printf("%d Hz %d lands leg offset %.3f spacing %.3f rise %.3f\n",Rate,N,Span,Closest,Jump);
        assert(Span<46. && Closest>12. && Jump<370. && N>66);
    }
#endif
}
