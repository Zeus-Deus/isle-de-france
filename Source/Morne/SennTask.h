#pragma once
#include "WorkRig.h"
#include "Shares.h"
#include <algorithm>
#include <cmath>

namespace Lemuria
{
// The perforated cup reads the pond, never the moving bronze below it.
// Zero of the mesh is the centre of the fired grip, +Z towards the thumb.
struct FSennTask
{
private:
    using V = FWorkerPose::V;
    struct Q { V Axis; double W; };
    static constexpr double Rad = .017453292519943295;
    static V Add(V A,V B){return {A.X+B.X,A.Y+B.Y,A.Z+B.Z};}
    static V Scale(V A,double T){return {A.X*T,A.Y*T,A.Z*T};}
    static V Mix(V A,V B,double T){return Add(Scale(A,1.-T),Scale(B,T));}
    static V Cross(V A,V B){return {A.Y*B.Z-A.Z*B.Y,A.Z*B.X-A.X*B.Z,A.X*B.Y-A.Y*B.X};}
    static double Dot(V A,V B){return A.X*B.X+A.Y*B.Y+A.Z*B.Z;}
    static Q Turn(V A)
    {
        const double L=std::sqrt(Dot(A,A));
        return {Scale(A,L>0.?std::sin(.5*Rad*L)/L:0.),std::cos(.5*Rad*L)};
    }
    static Q Compose(Q A,Q B)
    {
        return {Add(Cross(A.Axis,B.Axis),Add(Scale(A.Axis,B.W),Scale(B.Axis,A.W))),
                A.W*B.W-Dot(A.Axis,B.Axis)};
    }
    static V Apply(Q A,V B)
    {
        return Add(B,Scale(Cross(A.Axis,Add(Cross(A.Axis,B),Scale(B,A.W))),2.));
    }
    static V VectorOf(Q A)
    {
        const double L=std::sqrt(Dot(A.Axis,A.Axis));
        if(L<1.e-12)return {};
        const double S=A.W<0.?-1.:1.;
        return Scale(A.Axis,S*2.*std::atan2(L,S*A.W)/(Rad*L));
    }
    static double Ease(double A,double B,double T)
    {
        const double U=std::clamp((T-A)/(B-A),0.,1.);
        return U*U*(3.-2.*U);
    }
    static void Fit(FWorkerPose& P)
    {
        // Senn bind offsets (metres), not another copy of the actor transform.
        constexpr int Chain[]={3,4,9,14,19,21};
        constexpr V Local[]={
            {-.056714766,0,1.047249556},{-.022780150,0,.060677290},
            {.076567179,-.026478766,.240867853},{-.029575905,-.170220377,-.018290758},
            {.012159463,-.175109327,-.165197492},{.182005104,-.133097947,-.105892897}};
        Q R=Turn({0,0,P.Yaw});
        V Wrist=P.Root;
        for(int I=0;I<6;++I)
        {
            Wrist=Add(Wrist,Apply(R,Local[I]));
            R=Compose(R,Turn(P.Turn[Chain[I]]));
        }
        P.Prop[0]={Add(Wrist,Apply(R,{.057752579,-.012873170,-.065357124})),
                   VectorOf(Compose(R,Turn({72.001504,58.437108,134.203297}))),true};
    }
public:
    // For attention use Prop[0].At + Rotate(Prop[0].Turn, {-.3502,0,-.345})
    // in the survey frame: centre of the mouth, not the concealed heel.
    static void Sample(const FShares& Meter,double Seconds,FWorkerPose& P)
    {
        P.Root={106.71,-4.787,.32}; P.Yaw=180.;
        const double T=Meter.Elapsed(), Load=Meter.Bowl();
        // Follow the load down. If supply stops the independently rising bowl
        // takes the stroke back with it. Never snap on a change of destination.
        // The last .28 s of Bowl already ease in and out. Match its slope
        // at the join instead of accelerating the wrist twice at the strike.
        const double U=std::clamp((Load-.19)/.51,0.,1.);
        const double Follow=Load<.70?U*U*(1.496-.816*U):1.-(1.-Load)*(.32/.30);
        const double Lower=Follow*(1.-Ease(9.26,10.43,T));
        const double Read=Meter.Landed()?Ease(9.28,10.35,T)*(1.-Ease(10.68,11.98,T)):0.;
        const double Air=std::sin(T*90.*Rad+.37);
        const double Set=Ease(1.6,4.7,T)*(1.-Ease(5.5,7.62,T));
        constexpr int Arm[]={3,4,9,14,19,21};
        constexpr V Hold[]={{0,1.5,2},{1,3,4},{0,0,2},{30.544,-14.764,14.338},{10.103,-35.181,33.829},{-2.164,-1.315,-4.63}};
        constexpr V Dip[]={{1,4,3},{1,7,5},{0,0,2.4},{18.811,-19.859,13.299},{19.583,-30.207,15.787},{-.876,-3.046,-2.235}};
        constexpr V Lift[]={{1,2,2},{1,4,5},{0,0,2},{21.584,-20.203,17.247},{18.383,-37.421,28.435},{-3.834,-4.169,-5.447}};
        for(int I=0;I<6;++I) P.Turn[Arm[I]]=Mix(Mix(Hold[I],Lift[I],Read),Dip[I],Lower);
        P.Turn[3].Y+=.28*Air;
        P.Turn[4].Z+=.42*Air-.9*Set;
        P.Turn[14].Y-=2.2*Set;
        P.Turn[19].X-=1.4*Set;
        P.Turn[21].Z-=1.2*Set;

        // Four independent curls and a thumb crossing the upper land. A very
        // small take-up of pressure: the ceramic stays in the hand throughout.
        constexpr V Grip[]={
            {25.67685,28.24049,10.82564},{22.54008,16.46943,16.67353},{18.95716,13.85149,14.02314},
            {34.37012,26.07055,24.59969},{27.02044,19.74311,19.98778},{25.27102,18.46486,18.69368},
            {20.0152,8.25143,20.2976},{26.60228,19.43757,19.67845},{12.13499,8.86671,8.97659},
            {33.19122,20.88105,27.45721},{26.96972,19.70605,19.95026},{16.62315,12.14609,12.29661},
            {9.35572,22.72613,-.95082},{.08310,6.07189,-13.71881},{13.11644,-2.33937,-23.74791}};
        for(int I=0;I<15;++I) P.Turn[23+2*I]=Grip[I];
        const double Slack=1.-Ease(.08,.75,Lower);
        P.Turn[25]=Scale(Grip[1],1.-.009*Slack);
        P.Turn[33]=Scale(Grip[5],1.-.012*Slack);
        P.Turn[45]=Scale(Grip[11],1.-.021*Slack);
        P.Turn[51]=Scale(Grip[14],1.+.026*Slack);
        Fit(P);

        // The free hand counterbalances beside the apron, below the register.
        const double Drift=std::sin(Seconds*1.54);
        P.Turn[15]={-22.+1.4*Drift, -5.+6.*Lower,-4.};
        P.Turn[20]={-16.,16.+4.*Lower,1.+2.*Drift};
        P.Turn[22]={5.,1.,-4.};
        for(int I=0;I<12;++I)
        {
            const double Curl=(I%3==1?10.:6.)*(1.+.12*Drift+.14*Lower);
            P.Turn[24+2*I]=Scale({-.75,.52,-.47},Curl);
        }
        P.Turn[48]={2.,1.,3.}; P.Turn[50]={1.,2.,4.}; P.Turn[52]={1.,1.,2.};
    }
};
}