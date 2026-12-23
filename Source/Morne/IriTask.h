#pragma once
#include "WorkRig.h"
#include "IriKeys.h"
#include "OvenTurn.h"

namespace Lemuria
{
// One visit to the board. The loaf leads both hands once they have closed;
// the elbow and shoulder take up the difference, not the fingers. All work
// below is in Iri's station axes until the final conversion to hall metres.
struct FIriTask
{
    static constexpr double Duration=FOvenTurn::Span;
    static constexpr double Grip=2.12,Lift=2.28,Land=7.02,Release=7.16;
    static constexpr double ReadStart=4.28,ReadEnd=5.54;
    static bool Occupied(double Phase)
    {
        return Phase*Duration>=.12 && Phase*Duration<8.88;
    }

private:
    using Keys=FIriKeys;
    using Angle=FWorkerPose::V;
    static constexpr double Rad=.017453292519943295;
    struct V
    {
        double X,Y,Z;
        V operator+(V B)const{return {X+B.X,Y+B.Y,Z+B.Z};}
        V operator-(V B)const{return {X-B.X,Y-B.Y,Z-B.Z};}
        V operator*(double S)const{return {X*S,Y*S,Z*S};}
        double Dot(V B)const{return X*B.X+Y*B.Y+Z*B.Z;}
        V Cross(V B)const{return {Y*B.Z-Z*B.Y,Z*B.X-X*B.Z,X*B.Y-Y*B.X};}
        double Length()const{return std::sqrt(Dot(*this));}
        V Unit()const{return *this*(1./Length());}
        Angle Value()const{return {X,Y,Z};}
    };
    static V Triple(const double* A){return {A[0],A[1],A[2]};}
    struct Q
    {
        double W;
        V A;
        Q Inv()const{return {W,A*(-1.)};}
        Q operator*(Q B)const{return {W*B.W-A.Dot(B.A),A*B.W+B.A*W+A.Cross(B.A)};}
        V Apply(V B)const{return B+A.Cross(B*W+A.Cross(B))*2.;}
        V Log()const
        {
            const double S=A.Length();
            return S<1.e-10 ? V{} : A*(2.*std::atan2(S,W)/S/Rad);
        }
    };
    static Q Turn(V A)
    {
        const double L=A.Length(),T=.5*L*Rad;
        return L<1.e-10 ? Q{1.,{}} : Q{std::cos(T),A*(std::sin(T)/L)};
    }
    static Q Aim(V From,V To)
    {
        const V A=From.Unit(),B=To.Unit();
        const double W=std::sqrt(.5*(1.+A.Dot(B)));
        return {W,A.Cross(B)*(.5/W)};
    }
    // Two rigid links, with the bend on the side selected by Pole.
    static V Bend(V Delta,V A,V B,V Pole)
    {
        const double L=Delta.Length();
        const V Axis=Delta*(1./L);
        const double X=(A.Dot(A)-B.Dot(B)+L*L)/(2.*L);
        const double H=std::sqrt(std::max(0.,A.Dot(A)-X*X));
        return Axis*X+(Pole-Axis*Axis.Dot(Pole)).Unit()*H;
    }

    // Shape-preserving Hermite. Stop at reversals and at both ends, but
    // do not stop at each passing pose or overshoot the board on landing.
    static double Slope(double A,double B){return A*B>0. ? 2.*A*B/(A+B) : 0.;}
    template<int N,int Width>
    static void Curve(const double (&Path)[N][Width],double T,double* Out)
    {
        int K=0;
        while(K<N-2 && T>Path[K+1][0])++K;
        const double* A=Path[K];
        const double* B=Path[K+1];
        const double Dt=B[0]-A[0],F=std::clamp((T-A[0])/Dt,0.,1.);
        for(int I=1;I<Width;++I)
        {
            const double D=(B[I]-A[I])/Dt;
            const double In=K==0?0.:Slope(D,(A[I]-Path[K-1][I])/(A[0]-Path[K-1][0]));
            const double Next=K==N-2?0.:Slope(D,(Path[K+2][I]-B[I])/(Path[K+2][0]-B[0]));
            Out[I-1]=F==1.?B[I]:A[I]+(B[I]-A[I])*F*F*(3.-2.*F)
                     +Dt*F*(1.-F)*((1.-F)*In-F*Next);
        }
    }
    static void Plant(FWorkerPose& P,int I,V Offset,Q Pelvis)
    {
        const double S=I?1.:-1.;
        const V Hip=V{-.033,0.,.912}+Offset+Pelvis.Apply({.001,S*.106,-.013});
        const V Ankle={-.020-S*.052,S*.143,.090};
        const V Thigh={.019,S*.006,-.417},Calf={-.033,S*.007,-.392};
        const V D=Ankle-Hip,Knee=Bend(D,Thigh,Calf,{1.,S*.16,0.});
        const Q Upper=Aim(Thigh,Knee),Lower=Aim(Calf,D-Knee);
        P.Turn[5+I]=(Pelvis.Inv()*Upper).Log().Value();
        P.Turn[7+I]=(Upper.Inv()*Lower).Log().Value();
        P.Turn[11+I]=(Lower.Inv()*Turn({0.,0.,S*6.})).Log().Value();
    }
    static void Take(FWorkerPose& P,int I,V Shoulder,Q Collar,V Wrist,Q Hand,
                     const double* Swivel,double Curl)
    {
        const double S=I?1.:-1.;
        const V Upper={.014,S*.159,-.229},Lower={.167,S*.111,-.137};
        const V Pole=Turn({S*Swivel[0],0.,0.}).Apply({0.,0.,-1.});
        const V D=Wrist-Shoulder,Elbow=Bend(D,Upper,Lower,Pole),Fore=D-Elbow;
        const Q U=Turn(Elbow.Unit()*Swivel[1])*Aim(Upper,Elbow);
        const Q F=Turn(Fore.Unit()*Swivel[2])*Aim(Hand.Apply(Lower),Fore)*Hand;
        P.Turn[14+I]=(Collar.Inv()*U).Log().Value();
        P.Turn[19+I]=(U.Inv()*F).Log().Value();
        P.Turn[21+I]=(F.Inv()*Hand).Log().Value();
        for(int K=0;K<15;++K)
        {
            const V Finger=Triple(I?Keys::Right[K]:Keys::Left[K]);
            // The outside fingers cup first; the thumb stays out of the way
            // until the last part of the squeeze. Zero offset at contact.
            constexpr double Lead[]={-.12,.04,.22,.12,-.32};
            const double Open=std::max(0.,1.-Curl);
            P.Turn[23+I+2*K]=(Finger*(Curl+Lead[K/3]*Open*Open)).Value();
        }
    }
    static double Reach(double T,double Start,double Close,double Open,double Back)
    {
        return 6.*std::clamp(std::min((T-Start)/(Close-Start),(Back-T)/(Back-Open)),0.,1.);
    }
public:
    static void Sample(double Phase,double Clock,FWorkerPose& P)
    {
        P=FWorkerPose{};
        const double T=Duration*std::clamp(std::isfinite(Phase)?Phase:0.,0.,1.);
        const bool Loaded=T>Lift && T<Land;
        double Work[20],Body[8];
        Curve(Keys::Weigh,T,Work);
        const double Lean=Reach(T,.37,2.,7.22,8.94);
        Curve(Keys::EaseIn,Lean,Body);
        const double* A=Loaded?Work+6:Body;
        const double Ease=1.-Lean/6.;
        const double Breath=.44*std::sin(1.63*Clock)*Ease*Ease*(3.-2.*Ease);
        const V Offset={.001*A[5],.001*A[6],-.001*A[7]};
        const V Spine={A[2],A[0]+Breath,A[1]};
        constexpr V Bind[]={{-.033,0.,.912},{-.048,0.,.986},{-.052,0.,1.079},{-.041,0.,1.174}};
        constexpr double Share[]={.19,.33,.32,.16};
        V Back=Bind[0]+Offset;
        Q Chest={1.,{}};
        for(int K=0;K<4;++K)
        {
            if(K)Back=Back+Chest.Apply(Bind[K]-Bind[K-1]);
            const V Flex=Spine*Share[K];
            P.Turn[1+K]=Flex.Value();
            Chest=Chest*Turn(Flex);
        }
        const Q Roll=Turn({0.,0.,Work[4]})*Turn({-Work[3],0.,0.})*Turn({0.,0.,Work[5]});
        const V Base=Triple(Work)*.001-Roll.Apply({0.,0.,.040});
        for(int I=0;I<2;++I)
        {
            Plant(P,I,Offset,Turn(Spine*Share[0]));
            const double S=I?1.:-1.;
            const V Shrug={-S*(4.-A[4]),0.,-S*A[3]};
            P.Turn[9+I]=Shrug.Value();
            const Q Collar=Chest*Turn(Shrug);
            const V Shoulder=Back+Chest.Apply({.033,S*.029,.194})+Collar.Apply({-.014,S*.153,-.017});
            double Free[10];
            if(I)Curve(Keys::ReachRight,Reach(T,.61,Grip,Release,8.76),Free);
            else Curve(Keys::ReachLeft,Reach(T,.42,1.98,7.29,8.99),Free);
            const double* Fit=Keys::Wrist[I];
            const V Wrist=Base+Roll.Apply((Triple(Fit)+Triple(Free))*.001);
            const Q Hand=Roll*Turn(Triple(Free+3))*Turn(Triple(Fit+3));
            Take(P,I,Shoulder,Collar,Wrist,Hand,Loaded?Work+14+3*I:Free+6,Free[9]);
        }
        // The loaf's exported zero is its foot, not the centre of rotation.
        const V Station={98.692,-13.457,.319875};
        P.Root=(Station+V{Offset.Y,-Offset.X,Offset.Z}).Value();
        P.Yaw=-90.;
        const V Axis=Roll.Log();
        P.Prop[0]={Loaded?(Station+V{Base.Y,-Base.X,Base.Z}).Value():Angle{98.76,-14.15,1.26},
                   {Axis.Y,-Axis.X,Axis.Z},true};
    }
};
}
