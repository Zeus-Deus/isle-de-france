#pragma once
#include "WorkRig.h"
#include "SuriKeys.h"
#include <algorithm>
#include <cmath>
#define LEMURIA_SURI_TASK 1

namespace Lemuria
{
// Fruit goes round slowly on this counter: up to the light, turned once,
// into the basket for today or back among the ones that can wait. The same
// piece makes both trips, so nothing appears in a hand or leaves the world.
// Solved in local metres (+X to the public, +Y her right, +Z from the paving).
struct FSuriTask
{
    static constexpr double Period=27.6;
    static constexpr double Start[]={1.2,14.6};
    static constexpr double Grasp=2.48,Let=7.95;
    static double Cycle(double Clock)
    {
        if(!std::isfinite(Clock))return 0.;
        const double T=std::fmod(Clock,Period);
        return T<0.?T+Period:T;
    }
    static bool Holding(double Clock)
    {
        const double T=Cycle(Clock);
        for(double A:Start)if(T>=A+Grasp && T<A+Let)return true;
        return false;
    }

private:
    using K=FSuriKeys;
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
    };
    struct Q
    {
        double W;V A;
        Q Inv()const{return {W,A*(-1.)};}
        Q operator*(Q B)const{return {W*B.W-A.Dot(B.A),A*B.W+B.A*W+A.Cross(B.A)};}
        V Apply(V B)const{return B+A.Cross(B*W+A.Cross(B))*2.;}
        V Log()const
        {
            const double G=W<0.?-1.:1.,S=A.Length();
            return S<1.e-10?V{0.,0.,0.}:A*(G*2.*std::atan2(S,G*W)/S/Rad);
        }
    };
    static V At(const double* A,double Side=1.){return {A[0],Side*A[1],A[2]};}
    static Q Quat(const double* A){return {A[3],{A[0],A[1],A[2]}};}
    static Angle Out(V A){return {A.X,A.Y,A.Z};}
    static Q Turn(V A)
    {
        const double L=A.Length(),T=.5*L*Rad;
        return L<1.e-10?Q{1.,{0.,0.,0.}}:Q{std::cos(T),A*(std::sin(T)/L)};
    }
    static Q Aim(V From,V To)
    {
        const V A=From.Unit(),B=To.Unit();
        const double W=std::sqrt(std::max(1.e-9,.5*(1.+A.Dot(B))));
        return {W,A.Cross(B)*(.5/W)};
    }
    static V Bend(V D,V A,V B,V Pole)
    {
        const double L=D.Length();const V Axis=D*(1./L);
        const double X=(A.Dot(A)-B.Dot(B)+L*L)/(2.*L);
        return Axis*X+(Pole-Axis*Axis.Dot(Pole)).Unit()*std::sqrt(std::max(0.,A.Dot(A)-X*X));
    }
    static double Slope(double A,double B){return A*B>0.?2.*A*B/(A+B):0.;}
    static constexpr int Rows=int(sizeof(K::Work)/sizeof(K::Work[0]));
    static void Curve(double T,double* Value)
    {
        int I=0;while(I<Rows-2 && T>K::Work[I+1][0])++I;
        const double *A=K::Work[I],*B=K::Work[I+1];
        const double Dt=B[0]-A[0],F=std::clamp((T-A[0])/Dt,0.,1.);
        for(int J=1;J<12;++J)
        {
            const double D=(B[J]-A[J])/Dt;
            const double In=I==0?0.:Slope(D,(A[J]-K::Work[I-1][J])/(A[0]-K::Work[I-1][0]));
            const double Next=I==Rows-2?0.:Slope(D,(K::Work[I+2][J]-B[J])/(K::Work[I+2][0]-B[0]));
            Value[J-1]=A[J]+(B[J]-A[J])*F*F*(3.-2.*F)+Dt*F*(1.-F)*((1.-F)*In-F*Next);
        }
        const double N=std::sqrt(Value[3]*Value[3]+Value[4]*Value[4]+Value[5]*Value[5]+Value[6]*Value[6]);
        for(int J=3;J<7;++J)Value[J]/=N;
    }
    static void Plant(FWorkerPose& P,int I,V Offset,Q Pelvis)
    {
        const double S=I?1.:-1.;
        const V Hip=At(K::Hips)+Offset+Pelvis.Apply(At(K::Hip,S));
        const V Ankle=At(K::Ankle,S)+V{I?-.035:.030,S*.022,0.};
        const V D=Ankle-Hip,Knee=Bend(D,At(K::Thigh,S),At(K::Calf,S),{1.,S*.17,0.});
        const Q Upper=Aim(At(K::Thigh,S),Knee),Lower=Aim(At(K::Calf,S),D-Knee);
        P.Turn[5+I]=Out((Pelvis.Inv()*Upper).Log());
        P.Turn[7+I]=Out((Upper.Inv()*Lower).Log());
        P.Turn[11+I]=Out((Lower.Inv()*Turn({0.,0.,S*7.})).Log());
    }
    static void Arm(FWorkerPose& P,int I,V Base,Q Chest,V Wrist,Q Hand,double Swing)
    {
        const double S=I?1.:-1.;
        const V Upper=At(K::Upper,S),Lower=At(K::Lower,S);
        const V Root=Base+Chest.Apply(At(K::Collar,S));
        // The collar follows a long reach before the elbow is ever straight.
        const V Rest=Root+Chest.Apply(At(K::Joint,S));
        const double Far=(Wrist-Rest).Length()/(Upper.Length()+Lower.Length());
        const double Give=std::clamp((Far-.72)/.28,0.,1.);
        const V Shrug={-S*5.*Give,0.,-S*19.*Give*Give*(3.-2.*Give)};
        P.Turn[9+I]=Out(Shrug);
        const Q Collar=Chest*Turn(Shrug);
        const V Shoulder=Root+Collar.Apply(At(K::Joint,S));
        const V D=Wrist-Shoulder;
        const V Pole=Turn({S*Swing,0.,0.}).Apply({-.22,0.,-1.});
        const V Elbow=Bend(D,Upper,Lower,Pole),Fore=D-Elbow;
        const Q U0=Aim(Chest.Apply(Upper),Elbow)*Chest;
        const Q F0=Aim(U0.Apply(Lower),Fore)*U0;
        const Q F1=Aim(Hand.Apply(Lower),Fore)*Hand;
        // Share a turned palm between upper arm, forearm and wrist.
        const V Axis=Fore.Unit();
        const double Twist=(F1*F0.Inv()).Log().Dot(Axis);
        const Q U=Turn(Elbow.Unit()*(.20*Twist))*U0;
        const Q F=Turn(Axis*(.72*Twist))*F0;
        P.Turn[14+I]=Out((Collar.Inv()*U).Log());
        P.Turn[19+I]=Out((U.Inv()*F).Log());
        P.Turn[21+I]=Out((F.Inv()*Hand).Log());
    }
    static Angle Hall(V L){return {K::Station[0]+L.Y,K::Station[1]-L.X,K::Station[2]+L.Z};}
    static Q Grip(double T){double A[11];Curve(T,A);return Quat(A+3);}

public:
    static void Sample(double Clock,FWorkerPose& P)
    {
        P=FWorkerPose{};
        if(!std::isfinite(Clock))Clock=0.;
        const double T=Cycle(Clock);
        double W[11];Curve(T,W);
        const double Ease=std::clamp((.50-W[7])/.10,0.,1.),Idle=Ease*Ease*(3.-2.*Ease);
        // Curled fingers stand on their tips, so the palm rides higher.
        W[2]+=.0168*Idle;
        const Q Hand=Quat(W+3);
        const double Breath=std::sin(1.51*Clock),Sway=std::sin(.43*Clock+.6);
        const V Spine={W[10]+.5*Sway,W[8]+.35*Breath,W[9]};
        const V Offset={-.0021*W[8],.0016*W[9]+.006*Sway,-.0006*std::max(0.,W[8])-.004};
        constexpr double Share[]={.24,.30,.29,.17};
        const double* Link[]={K::Hips,K::Spine1,K::Spine2,K::Spine3};
        V Back=Offset;Q Chest={1.,{0.,0.,0.}};
        for(int I=0;I<4;++I)
        {
            Back=Back+Chest.Apply(At(Link[I]));
            const V Flex=Spine*Share[I];
            P.Turn[1+I]=Out(Flex);Chest=Chest*Turn(Flex);
        }
        for(int I=0;I<2;++I)Plant(P,I,Offset,Turn(Spine*Share[0]));
        const V Ball=At(W);
        Arm(P,1,Back,Chest,Ball-Hand.Apply(At(K::Palm)),Hand,28.);
        Arm(P,0,Back,Chest,At(K::Rest),Quat(K::RestTurn),20.);
        // With nothing to take, the fingers hang half closed, the little one
        // furthest. They open on the way to the fruit, before the palm is there.
        constexpr double Hang[]={.82,.98,1.26,1.12};
        for(int I=0;I<15;++I)
        {
            const double Loose=I<12?Hang[I/3]*(1.+.035*std::sin(.71*Clock+.8*(I/3))):W[7];
            P.Turn[24+2*I]=Out(At(K::Right[I])*(W[7]+(Loose-W[7])*Idle));
            P.Turn[23+2*I]=Out(At(K::Left[I])*(1.-.006*(1.+Breath)));
        }
        P.Root={K::Station[0],K::Station[1],K::Station[2]};P.Yaw=-90.;
        // Offset moves the pelvis, not the feet: carry it in the root and
        // the ankles are solved against the paving above.
        const Angle Lift=Hall(Offset);P.Root=Lift;
        // The peel keeps the face it was picked up by, round both trips.
        V Where=At(K::Take);Q Roll={1.,{0.,0.,0.}};
        const double A=Start[0],B=Start[1];
        const Q First=Grip(A+Grasp),Second=Grip(B+Grasp);
        const Q There=Grip(A+Let)*First.Inv();
        if(T>=A+Grasp && T<A+Let){Where=Ball;Roll=Hand*First.Inv();}
        else if(T>=A+Let && T<B+Grasp){Where=At(K::Put);Roll=There;}
        else if(T>=B+Grasp && T<B+Let){Where=Ball;Roll=Hand*Second.Inv()*There;}
        const V Axis=Roll.Log();
        P.Prop[0]={Hall(Where),{Axis.Y,-Axis.X,Axis.Z},true};
    }
    // Where her attention belongs, in hall metres.
    static Angle Focus(double Clock,const FWorkerPose& P)
    {
        const double T=Cycle(Clock);
        for(int I=0;I<2;++I)
        {
            const double S=T-Start[I];
            const V Goal=At((I==0)?K::Put:K::Take);
            if(S>=.35 && S<6.35)return P.Prop[0].At;
            if(S>=6.35 && S<8.8)return Hall(Goal);
        }
        return {41.20+1.1*std::sin(.19*Clock),-13.2,1.52};
    }
    static bool Occupied(double Clock)
    {
        const double T=Cycle(Clock);
        for(double A:Start)if(T>=A+1.4 && T<A+8.3)return true;
        return false;
    }
};
}
