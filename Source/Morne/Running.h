#pragma once
#include <algorithm>
#include <cmath>
#define LEMURIA_RUNNING 1

namespace Lemuria
{
// A walk always has a shoe on the ground, so its feet cannot keep up with a
// run. Here both leave it between steps. Distances are in cm along the way
// travelled, measured from the hips. A loaded shoe stays where it landed.
struct FRunning
{
    static constexpr double Ahead=28.,Behind=46.,Planted=Ahead+Behind;
    struct FBoot
    {
        double Along=0.,Lift=0.,Heel=0.; // Heel: degrees, toe down
        bool Down=false;
    };
    double Phase=0.,Cycle=260.;
    // Length of a whole cycle, two steps, at a given speed in cm/s.
    static double Reach(double Speed)
    {
        const double Rate=2.65+.55*std::clamp((Speed-220.)/300.,0.,1.);
        return std::max(210.,2.*Speed/Rate);
    }
    double Stance() const {return Planted/Cycle;}
    double At(int Foot) const {const double P=Phase+.5*Foot;return P-std::floor(P);}
    void Start(int Leading,double Speed)
    {
        Cycle=Reach(Speed);
        Phase=Leading?.5:0.;
    }
    // Returns the foot which has just landed, or -1.
    int Step(double Travel,double Speed,double Dt)
    {
        // Only change the length of the stride while both shoes are clear.
        if(At(0)>=Stance() && At(1)>=Stance())
            Cycle+=(Reach(Speed)-Cycle)*(1.-std::exp(-7.*Dt));
        const double Before[]={At(0),At(1)};
        Phase+=std::clamp(Travel/Cycle,0.,.45);
        Phase-=std::floor(Phase);
        for(int I=0;I<2;++I)if(At(I)<Before[I])return I;
        return -1;
    }
    FBoot Boot(int Foot) const
    {
        const double P=At(Foot),S=Stance();
        FBoot Out;
        if(P<S)
        {
            const double T=P/S;
            Out.Down=true;Out.Along=Ahead-Planted*T;
            // The heel peels up over the toe in the last part of the push.
            const double Peel=std::clamp((T-.42)/.58,0.,1.);
            Out.Heel=34.*Peel*Peel*(3.-2.*Peel);
            return Out;
        }
        const double T=(P-S)/(1.-S);
        // Leave and meet the ground at the speed it is passing by.
        const double M=-Cycle*(1.-S)*.55,T2=T*T,T3=T2*T;
        Out.Along=(2.*T3-3.*T2+1.)*-Behind+(T3-2.*T2+T)*M+(-2.*T3+3.*T2)*Ahead+(T3-T2)*M;
        const double Fold=std::sin(3.141592653589793*std::pow(T,.78));
        Out.Lift=30.*Fold*Fold;
        Out.Heel=34.*(1.-T)*(1.-T)+38.*Fold*(1.-T)-9.*std::sin(3.141592653589793*T)*T;
        return Out;
    }
    // Rise of the hips: lowest in the middle of each loaded step.
    double Bounce() const {return -std::cos(12.566370614359172*(Phase-.5*Stance()));}
};

struct FSprint
{
    struct FFoot {double X=0.,Y=0.,Lift=0.,Heel=0.,OffX=0.,OffY=0.;bool Down=false;} Foot[2];
    FRunning Gait;
    bool On=false;
    double Covered=0.;
    double Cover(double Travel,double Dt)
    {
        if(Dt>0.)Covered+=(Travel/Dt-Covered)*(1.-std::exp(-12.*Dt));
        return Covered;
    }
    static bool Wanted(bool Already,double Speed) {return Speed>(Already?205.:235.);}
    void Start(double LeftX,double LeftY,double RightX,double RightY,double Dx,double Dy,double Speed)
    {
        Foot[0]=FFoot();Foot[1]=FFoot();
        Foot[0].X=LeftX;Foot[0].Y=LeftY;Foot[1].X=RightX;Foot[1].Y=RightY;
        Gait.Start((RightX-LeftX)*Dx+(RightY-LeftY)*Dy>0.?1:0,Speed);
        Foot[0].Down=Gait.Boot(0).Down;Foot[1].Down=Gait.Boot(1).Down;
        On=true;
    }
    // D is the way travelled, R the runner's right. Both are unit vectors.
    int Step(double X,double Y,double Dx,double Dy,double Rx,double Ry,double Travel,double Speed,double Dt)
    {
        const int Landed=Gait.Step(Travel,Speed,Dt);
        for(int I=0;I<2;++I)
        {
            auto& F=Foot[I];
            const auto B=Gait.Boot(I);
            const double Side=I?8.6:-8.6;
            const double Wx=X+Dx*B.Along+Rx*Side,Wy=Y+Dy*B.Along+Ry*Side;
            if(B.Down && F.Down && Landed!=I)
            {
                F.OffX=F.X-Wx;F.OffY=F.Y-Wy;
                // Only a turn far sharper than a runner can make drags it.
                const double Far=std::hypot(F.OffX,F.OffY);
                if(Far>34.){F.OffX*=34./Far;F.OffY*=34./Far;}
            }
            else
            {
                const double Keep=std::exp(-13.*Dt);
                F.OffX*=Keep;F.OffY*=Keep;
            }
            F.X=Wx+F.OffX;F.Y=Wy+F.OffY;F.Down=B.Down;F.Heel=B.Heel;
            F.Lift=B.Lift+14.*std::sin(std::clamp(B.Heel,0.,60.)*.017453292519943295);
        }
        return Landed;
    }
    void Rest(double Dt)
    {
        On=false;
        for(auto& F:Foot){F.Lift*=std::exp(-14.*Dt);F.Heel=0.;}
    }
};
}
