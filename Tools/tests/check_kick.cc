#include "Swimmer.h"
#include <cassert>
#include <cstdio>

// A single pair of fins cannot produce two orthogonal full-power strokes.
// Compare a kick down into open water with a horizontal approach, not the
// apparent velocity relative to the moving, pitching launch left behind.
int main()
{
    using namespace Lemuria;
    for(int Rate:{15,24,28,40,60,90})
    {
        double Flat=0.,Diagonal=0.,Sink=0.,Rise=0.;
        for(int Trial:{0,1,2})
        {
            FSwimmer S;FFetch Wave;
            const double D=1./Rate;
            assert(S.Enter(-445.,-761.,-8.,130.,true));
            for(int I=0;I<Rate*4;++I)
            {
                const auto Old=S;
                S.Move([](double,double,double){return 130.;},Wave,I*D,D,.6,-.8,Trial==1,Trial==2,true);
                const double Speed=std::hypot(S.X-Old.X,S.Y-Old.Y,S.Z-Old.Z)*Rate;
                if(Trial==0)Flat=std::max(Flat,Speed);
                else Diagonal=std::max(Diagonal,Speed);
                if(Trial==1)Sink=std::max(Sink,-S.Rise);
                if(Trial==2)Rise=std::max(Rise,S.Rise);
            }
        }
        std::printf("%d Hz, cruise %.3f, diagonal %.3f, downward %.3f, ascent %.3f m/s\n",Rate,Flat,Diagonal,Sink,Rise);
        assert(Flat>1.17 && Flat<1.53 && Sink>1.03 && Rise>.72);
        assert(Diagonal<1.62 && Diagonal<Flat+.22);
    }
}
