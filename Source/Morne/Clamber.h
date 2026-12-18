#pragma once
#include <cmath>
#include <algorithm>

namespace Lemuria
{
    // Centimetres in the climbing face's frame, not the current view axes.
    struct FPoint
    {
        double X=0,Y=0,Z=0;
        FPoint operator+(FPoint V) const {return {X+V.X,Y+V.Y,Z+V.Z};}
        FPoint operator-(FPoint V) const {return {X-V.X,Y-V.Y,Z-V.Z};}
        FPoint operator*(double S) const {return {X*S,Y*S,Z*S};}
    };
    inline double Distance(FPoint A,FPoint B)
    {
        const FPoint D=A-B;
        return std::sqrt(D.X*D.X+D.Y*D.Y+D.Z*D.Z);
    }
    struct FNotch {FPoint Foot,Hand;};
    struct FArmature
    {
        FPoint Clavicle,Hip,Ankle,Palm;
        double Lift=0,Curl=0;
    };
    struct FLoad
    {
        FArmature Side[2];
        FPoint Waist,Head;
    };
    inline double Settle(double X)
    {
        X=std::clamp(X,0.,1.);
        return X*X*(3.-2.*X);
    }
    inline FLoad SolveGrip(const FNotch* Chips,int Count,double Motion)
    {
        // Evaluate from the two last footholds, even when reversing. There
        // is no time drift: release both inputs and every contact is retained.
        const double K=std::clamp(Motion,0.,double(Count-2));
        const int J=std::min(int(K),Count-3);
        const double Phase=K-J, Sign=(J&1)?1.:-1.;
        const double Reach=Settle((Phase-.048)/.716);
        const double Raise=Settle((Phase-.322)/.656);
        const double Load=Settle((Phase-.077)/.866);
        const auto& A=Chips[J];const auto& B=Chips[J+1];const auto& C=Chips[J+2];
        const auto Root=(A.Foot+(C.Foot-A.Foot)*Load+B.Foot)*.5;
        const double Weight=4.*Load*(1.-Load);
        FLoad Out;
        // Sink into the supporting leg while the trailing boot is still on
        // its shelf; rising first would stretch the shin past full extension.
        Out.Waist=Root+FPoint{-14.6, -Sign*3.1*Weight,72.7-3.1*Weight};
        Out.Head=Out.Waist+FPoint{16.9,0.,63.1};
        for(int I=0;I<2;++I)
        {
            auto& L=Out.Side[I];
            const double S=I?1.:-1.;const bool Moving=S==Sign;
            L.Curl=Moving?4.*Reach*(1.-Reach):0.;
            L.Lift=Moving?4.*Raise*(1.-Raise):0.;
            L.Ankle=(Moving?A.Foot+(C.Foot-A.Foot)*Raise:B.Foot)+FPoint{-12.*L.Lift,2.*L.Lift*S,10.+4.4*L.Lift};
            L.Palm=(Moving?A.Hand+(C.Hand-A.Hand)*Reach:B.Hand)+FPoint{-11.5*L.Curl,S*2.7*L.Curl,3.8*L.Curl};
            L.Clavicle=Out.Waist+FPoint{17.1+2.7*L.Curl,S*19.7,44.7};
            L.Hip=Out.Waist+FPoint{0.,S*10.1,0.};
        }
        return Out;
    }
}
