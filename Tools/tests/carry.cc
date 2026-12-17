#include <cassert>
#include <cmath>
#include <cstdio>
#include "CarryPose.h"

int main()
{
    for (int i=0; i<3600; ++i)
    {
        double t=double(i)/60.;
        auto x=Shore::RestPose(t,0.,0.);
        std::printf("%.7f %.7f %.7f %.7f %.7f %.7f\n", x.Roll,x.Twist,x.Outside(-1),x.Pitch(-1),x.Outside(1),x.Pitch(1));
        for (double pace : {0.,.04,.47,.82,1.,1.2})
        {
            auto u=Shore::RestPose(t,pace,0.);
            auto v=Shore::RestPose(t,pace,1.);
            assert(std::isfinite(v.Twist) && std::abs(u.Roll) >= std::abs(v.Roll));
            if (pace>=1.) assert(u.Roll==0. && u.Twist==0. && u.Pitch(1)==0. && u.Pitch(-1)==0.);
        }
        if (i%2==0)
        {
            auto other=Shore::RestPose(double(i/2)/30.,0.,0.);
            assert(std::abs(x.Roll-other.Roll)<.00001);
        }
    }
}
