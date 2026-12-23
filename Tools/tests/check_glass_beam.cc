// Two parallel rooms can be at the same chainage. Walking past the scale
// must not select the underwater search beam or scorch pale flour.
#include "WorkLight.h"
#include "GlassRow.h"
#include <cassert>
#include <cstdio>
using namespace Lemuria;

int main()
{
    const auto Pool=FWorkLight::Meter(true,35.,.8,-1.45);
    const auto Dry=FWorkLight::Meter(true,35.,-12.14,1.94);
    assert(Pool.Rake>9. && Pool.Lumens>250. && Pool.Outer<16.);
    assert(Dry.Rake<5. && Dry.Lumens<180. && Dry.Outer>=14. && "submerged beam in market");
    const auto Box=FWorkLight::Meter(true,97.91,-14.15,1.94);
    assert(Box.Lumens>25. && Box.Lumens<58. && Box.Outer>19. && Box.Rake>3.);
    assert(FWorkLight::Meter(false,97.91,-14.15,1.94).Lumens==2140.);
    assert(FWorkLight::Meter(true,97.91,-4.62,1.94).Lumens==65.);
    int Samples=0;
    for(auto A:FGlassRow::Strips)
    {
        const double X=(A.Left+A.Right)*.5,Y=(A.Low+A.High)*.5;
        for(int I=0;I<2;++I)
        {
            auto Last=FWorkLight::Meter(true,X,Y,FGlassRow::EyeAt(X,Y));
            for(int J=1;J<=256;++J)
            {
                const double U=I?X:A.Left+(A.Right-A.Left)*J/256.;
                const double V=I?A.Low+(A.High-A.Low)*J/256.:Y;
                const auto W=FWorkLight::Meter(true,U,V,FGlassRow::EyeAt(U,V));
                assert(W.Lumens>25. && W.Lumens<=180. && W.Outer>=14. && W.Outer<24.);
                if(J>1)
                {
                    const double D=(I?A.High-A.Low:A.Right-A.Left)/256.;
                    assert(std::abs(W.Lumens-Last.Lumens)<200.*D);
                    assert(std::abs(W.Outer-Last.Outer)<14.*D && std::abs(W.Rake-Last.Rake)<9.*D);
                }
                Last=W;++Samples;
            }
        }
    }
    std::printf("%d dry beam centres, market %.1f lm, pool %.1f lm, bread %.1f lm\n",Samples,Dry.Lumens,Pool.Lumens,Box.Lumens);
}