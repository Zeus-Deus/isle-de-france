#include "BeachWalker.h"

// A world-space walking score, shared by live play and the fixed-clock comparison.
// This sets desired heading and gait; the normal movement, feet and audio do the rest.
void ABeachWalker::FollowShore(float Dt,double T)
{
    auto Arc=[T](double A,double B){return FMath::SmoothStep(A,B,T);};
    Aim.Yaw=-114.+58.*Arc(.52,4.35)+8.*Arc(4.5,6.6)-12.*Arc(7.,10.4)
        +7.*Arc(11.9,14.9)-21.*Arc(15.,18.1)+62.*Arc(18.9,21.8)+95.*Arc(21.3,25.15)
        +14.*Arc(26.65,32.2)+92.*Arc(32.4,36.9)-10.*Arc(37.8,40.5);
    Aim.Pitch=-8.+5.*Arc(.75,4.1)-16.*Arc(5.,7.1)-63.*Arc(7.5,9.25)
        +35.*Arc(10.85,13.2)+21.*Arc(13.45,17.1)+21.*Arc(17.2,19.7)+15.*Arc(21.3,25.)
        -9.*Arc(27.5,31.0)-11.*Arc(32.,36.8)+3.*Arc(37.4,40.8);
    const double First=Arc(1.0,1.96)*(1.-Arc(7.6,8.65));
    const double Swash=Arc(10.6,11.75)*(1.-Arc(16.75,18.));
    const double Return=Arc(25.15,26.95)*(1.-Arc(32.85,34.36));
    const double Amble=Arc(35.15,36.25)*(1.-Arc(39.,40.65));
    const FVector Course=FVector(.52,-.72,0)*First+FVector(.252,-.787,0)*Swash+FVector(-.13,.934,0)*Return+FVector(-.71,-.046,0)*Amble;
    Move(Dt,Course);
}
