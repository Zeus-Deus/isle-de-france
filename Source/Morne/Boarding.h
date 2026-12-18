#pragma once
#include <cmath>
#include <algorithm>

namespace Lemuria
{
// In centimetres in the launch frame. One reversible motion over the real
// five outside treads, a rubber cap, the inboard step and the walking sole.
struct FBoarding
{
    static constexpr int Steps=10;
    static constexpr double Period=.49;
    struct FToe { double Y,Z;bool Moving=false; };
    struct FSeat
    {
        double Y,Z,HipY,HipZ,EyeY,EyeZ,Load;
        FToe Foot[2];bool Hold;
    };
    static double Mix(double A,double B,double U) {return A+(B-A)*U;}
    static double Ease(double A,double B,double U)
    {
        const double X=std::clamp((U-A)/(B-A),0.,1.);return X*X*(3.-2.*X);
    }
    static FToe Plant(int N,double Sand)
    {
        if(N<=0)return {-164.,Sand};
        // Stand on the front of the rubber block with the ball of the foot.
        // Putting the entire arch on it drives the knee through the next rung.
        if(N<=5)return {-134.8,-40.9+24.*(N-1)};
        if(N==6)return {-97.,66.55};
        if(N==7)return {-74.5,43.05};
        if(N==8)return {-48.,16.5};
        return {-30.,16.5};
    }
    static FToe Sole(double T,int Side,double Sand)
    {
        const int N=int(T);
        if(T>=Steps || (N&1)!=Side)return Plant(N-((N&1)==Side?1:0),Sand);
        const auto A=Plant(N-1,Sand),B=Plant(N+1,Sand);
        const double U=(T-N-.08)/.84;
        if(U<=0.)return A;
        if(U>=1.)return B;
        if(N<6)
        {
            // Clear the front of the uprights *before* raising the shoe.
            const double Pull=std::min(A.Y,-148.);
            const double Y=Mix(A.Y,Pull,Ease(0.,.26,U))+(B.Y-Pull)*Ease(.58,.93,U);
            return {Y,A.Z+3.*Ease(0.,.24,U)+(B.Z-A.Z+2.)*Ease(.24,.62,U)-5.*Ease(.86,1.,U),true};
        }
        if(N==6)
        {
            const double Y=Mix(A.Y,B.Y,Ease(.26,.69,U));
            return {Y,Mix(A.Z,74.,Ease(0.,.28,U))+(B.Z-74.)*Ease(.69,1.,U),true};
        }
        if(N==7 || N==8)
        {
            // Over the cap a high heel closes the knee against the chest.
            // Carry the foot just clear of the rubber, not a full tread up.
            const double Arc=N==7?4.65:6.;
            const double Y=Mix(A.Y,B.Y,Ease(.08,.64,U));
            return {Y,Mix(A.Z,A.Z+Arc,Ease(0.,.21,U))+(B.Z-A.Z-Arc)*Ease(.64,1.,U),true};
        }
        return {Mix(A.Y,B.Y,Ease(0.,1.,U)),B.Z+4.*std::sin(U*3.14159265359),true};
    }
    static double Splay(double T)
    {
        const double Open=Ease(.06,.68,T)*(1.-Ease(4.72,6.20,T));
        return Mix(.07983,1.21,Open);
    }
    static double Lean(double T)
    {
        return 2.+26.*(1.-Ease(1.25,2.77,T))+7.*Ease(3.21,4.36,T)*(1.-Ease(4.68,6.66,T));
    }
    static FSeat At(double T,double Sand)
    {
        T=std::clamp(T,0.,double(Steps));
        FSeat P{};
        for(int I=0;I<2;++I)P.Foot[I]=Sole(T,I,Sand);
        // Body settles against the upper bar, then straightens over the cap.
        // Only the two feet stop between treads. Let the sternum rise steadily.
        const double Bend=Ease(.22,2.1,T)*(1.-Ease(5.,7.3,T));
        P.Y=Mix(-169.,-137.,Ease(0.,2.8,T))+107.*Ease(4.,9.2,T);
        P.HipY=Mix(-171.,-141.,Ease(0.,2.,T))+108.*Ease(3.53,9.3,T);
        P.HipY-=7.*Ease(.06,1.82,T)*(1.-Ease(4.5,7.6,T))
                +16.*Ease(3.55,5.25,T)*(1.-Ease(5.25,7.,T));
        P.Z=Mix(Sand,-32.,Ease(.12,2.37,T))+83.*Ease(1.48,5.87,T)-34.5*Ease(6.36,8.01,T);
        // The last planted foot has to leave the bottom BEFORE we can
        // straighten the supporting leg. Blend from its supported height,
        // rather than driving the head with the fast moving boot's limit.
        // Stand into the first heel as the trailing toe leaves the sand.
        // A deeper start needs the rise earlier to clear the knee joint.
        const double Deep=Ease(68.,88.,-Sand);
        P.HipZ=Mix(Sand+91.35,P.Z+91.35-13.*Bend,Ease(1.18-.095*Deep,1.94-.092*Deep,T));
        // Flex through the rail before lifting the unloaded trailing foot.
        P.HipZ-=8.5*Ease(3.1,4.25,T)*(1.-Ease(5.32,6.23,T));
        for(const auto& F:P.Foot)
        {
            const double H=F.Y-P.HipY;
            const double Limit=F.Z+10.+std::sqrt(std::max(0.,82.63*82.63-H*H));
            P.HipZ=std::min(P.HipZ,Limit);
        }
        // The lean already carries the shoulders forward. Keep the eye
        // above the chest until the next rung takes the weight.
        P.EyeY=P.HipY+12.+8.*Bend+.36*(Lean(T)-2.);
        P.EyeZ=P.HipZ+67.65-4.*Bend;
        P.Hold=T>=1.93 && T<=4.07;
        P.Load=Ease(.43,1.9,T);
        return P;
    }
    // Walkable sole inset by shoulder and shin clearance. Leave the low
    // port passage open all the way to the camera. Slide along the console.
    static bool Inside(double X,double Y)
    {
        if(X< -101. || X>193. || Y< -55.+std::max(0.,X-136.)*.24 || Y>55.-std::max(0.,X-136.)*.24)return false;
        if(X< -36. && Y>13.+std::max(0.,X+66.)*.72)return false;
        if(X> -99. && X< -5. && Y< -39.)return false;
        if(X>13. && X<140. && Y> -20.)return false;
        if(X>121. && Y<3.)return false;
        return true;
    }
};
}
