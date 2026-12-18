#include <algorithm>
#include <cassert>
#include <cstdio>
#include <cmath>
#if __has_include("LaunchHull.h")
#include "LaunchHull.h"
using namespace Lemuria;
#endif

// Metres, seconds, radians. Use the actual force integrator with known seas.
int main()
{
#if !__has_include("LaunchHull.h")
    std::fputs("no displaced volume or dynamic trim on the survey launch\n",stderr);
    return 1;
#else
    auto Flat=[](double,double,double){return 0.;};
    auto Tide=[](double,double,double){return .245;};
    auto Sea=[](double X,double Y,double T){return .064*std::sin(X*1.1-.31*Y-2.6*T)+.083*std::sin(Y*2.4+.22*X-3.1*T);};
    for(int Rate:{15,20,24,28,40,60,90,120,165})
    {
        FLaunchHull A,B,C,D,E;A.Z=.105;D.Z=-.10;
        double rolling=0, pitching=0, dz=0;
        for(int i=0;i<Rate*10;++i)
        {
            double T=i/double(Rate),Dt=1./Rate;
            A.Float(Flat,T,Dt);D.Float(Flat,T,Dt);B.Float(Tide,T,Dt);
            C.Rider=.82;C.AtX=-.52;C.AtY=-.44;C.Float(Flat,T,Dt);
            E.Float(Sea,T,Dt);
            if(T>1.){rolling=std::max(rolling,std::abs(E.Roll));pitching=std::max(pitching,std::abs(E.Pitch));dz=std::max(dz,std::abs(E.Z));}
            assert(std::isfinite(E.Roll) && std::abs(E.Roll)<.25 && std::abs(E.Pitch)<.19 && std::abs(E.Z)<.25);
            assert(std::abs(B.Z)<.38 && std::abs(B.Roll)<.01);
        }
        std::printf("%3d Hz: draft offset %.4f, displacement %.2fkg, tide %.4f, trim %.4f %.4f %.4f, waves %.4f %.4f %.4f\n",Rate,A.Z,A.Volume*1025.,B.Z,C.Z,C.Pitch,C.Roll,dz,pitching,rolling);
        assert(std::abs(A.Z)<.009 && std::abs(A.Volume-.742)<.008 && std::abs(A.Z-D.Z)<.001);
        assert(std::abs(A.Roll)<1e-4 && std::abs(A.Pitch)<.005);
        assert(std::abs(B.Z-A.Z-.245)<.001);
        assert(C.Z<A.Z-.006 && C.Pitch>.0009 && C.Roll>.005);
        assert(rolling>.015 && pitching>.014 && dz>.02);
    }
#endif
}
