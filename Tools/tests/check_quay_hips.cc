#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#if __has_include("Quay.h")
#include "Quay.h"
#endif

// Run the actual loaded stance in both directions. The limiting leg can
// change on a turn; never lengthen it to fit the desired eye height.
int main()
{
#if !defined(LEMURIA_QUAY_SUPPORT)
    std::fputs("no support envelope for a planted boot\n",stderr);return 1;
#else
    using namespace Lemuria;
    for(int Rate:{15,24,28,40,60,90})for(int Direction:{1,-1})
    {
        double Reach=0.,Shortest=100.,Old=0.,Slope=0.;
        const double H=1./Rate,Y=-210.,Angle=Direction==1?0.:180.;
        FQuay Q;
        for(int I=0;I<5*Rate;++I)
        {
            const double X=(Direction==1?8335.:8810.)+Direction*I*95.*H;
            Q.Tick(X,Y,Angle,Direction*95.,0.,H);
            const double Eye=FOverhang::WalkEye(.01*X,.01*Y)*100.;
            const double Hip=Q.SupportHeight(X,Y,Angle,Eye-71.);
            assert(std::isfinite(Hip) && Hip<=Eye-70.99);
            if(I)Slope=std::max(Slope,std::abs(Hip-Old)*Rate);
            Old=Hip;
            for(int J=0;J<2;++J)
            {
                const auto& Foot=Q.Boot[J];
                const double ReachY=Foot.Y-Y-Direction*(J?10.1:-10.1);
                const double D=std::hypot(Foot.X-X,ReachY,Hip-Foot.Z-10.);
                Reach=std::max(Reach,D);Shortest=std::min(Shortest,D);
            }
        }
        std::printf("%d Hz %d max %.2f min %.2f peak hip %.2f cm/s\n",Rate,Direction,Reach,Shortest,Slope);
        assert(Reach<=82.81 && Shortest>32. && Slope<165.);
    }
#endif
}
