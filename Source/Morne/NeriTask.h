#pragma once
#include "WorkRig.h"
#include "FilterRun.h"

namespace Lemuria
{
// The two posts and the clay share a rigid frame. Solve back from the
// measured grip in that frame; in particular, never chase a walking wrist
// with a second, independently filtered copy of the load.
struct FNeriTask
{
protected:
    using Angle=FWorkerPose::V;
    struct Vec
    {
        double X,Y,Z;
        Vec operator+(Vec B)const{return {X+B.X,Y+B.Y,Z+B.Z};}
        Vec operator-(Vec B)const{return {X-B.X,Y-B.Y,Z-B.Z};}
        Vec operator*(double S)const{return {X*S,Y*S,Z*S};}
        double Dot(Vec B)const{return X*B.X+Y*B.Y+Z*B.Z;}
        Vec Cross(Vec B)const{return {Y*B.Z-Z*B.Y,Z*B.X-X*B.Z,X*B.Y-Y*B.X};}
        double Length()const{return std::sqrt(Dot(*this));}
        Vec Unit()const{return *this*(1./Length());}
        Angle Value()const{return {X,Y,Z};}
    };
    static constexpr double Rad=.017453292519943295;
    struct Rot
    {
        double W;
        Vec A;
        Rot Inv()const{return {W,A*(-1.)};}
        Rot operator*(Rot B)const{return {W*B.W-A.Dot(B.A),A*B.W+B.A*W+A.Cross(B.A)};}
        Vec Apply(Vec V)const{return V+A.Cross(V*W+A.Cross(V))*2.;}
        Vec Log()const
        {
            double S=A.Length();
            return S<1.e-10 ? Vec{} : A*(2.*std::atan2(S,W)/(S*Rad));
        }
    };
    static Rot Turn(Vec A)
    {
        double L=A.Length(),T=.5*L*Rad;
        return L<1.e-10 ? Rot{1.,{}} : Rot{std::cos(T),A*(std::sin(T)/L)};
    }
    static Rot Aim(Vec From,Vec To)
    {
        Vec A=From.Unit(),B=To.Unit();double W=std::sqrt(.5*(1.+A.Dot(B)));
        return {W,A.Cross(B)*(.5/W)};
    }
    static Vec Mix(Vec A,Vec B,double F){return A+(B-A)*F;}
    static double Ease(double X,double A,double B)
    {
        double U=std::clamp((X-A)/(B-A),0.,1.);
        return U*U*(3.-2.*U);
    }
    // Measured on the skinned hand in a frame across the knuckles. The
    // little finger has a much shorter arc. Open the thumb back past the
    // heel before drawing away from the flare at the top of each pin.
    static void Fingers(FWorkerPose& P,int I,double Reach,double Open,double Swing)
    {
        constexpr Vec Grip[]={
            {19.3102,15.0666,20.594},{31.9825,24.9541,34.1088},{10.862,8.475,11.5841},
            {30.9951,16.0786,20.519},{45.9187,23.8202,30.3985},{20.6634,10.7191,13.6793},
            {16.2679,5.1695,5.7124},{36.151,11.4877,12.6941},{18.0755,5.7438,6.3471},
            {28.1446,11.0832,13.1925},{48.6135,19.1438,22.787},{19.616,7.7247,9.1947},
            {2.9263,27.4713,23.1087},{-6.7627,3.5514,-10.1811},{-23.7493,-9.0763,-23.6346}};
        constexpr Vec Spread[]={
            {4.2241,3.2958,4.5049},{6.0344,4.7083,6.4356},{3.6207,2.825,3.8614},
            {6.8878,3.573,4.5598},{8.4184,4.367,5.5731},{5.3572,2.779,3.5465},
            {9.9415,3.1591,3.4909},{10.8453,3.4463,3.8082},{7.2302,2.2975,2.5388},
            {8.5287,3.3586,3.9977},{10.2344,4.0303,4.7973},{6.8229,2.6868,3.1982},
            {15.4628,26.3819,27.2194},{7.8845,9.4268,4.2391},{4.5937,5.5684,2.427}};
        for(int K=0;K<15;++K)
        {
            Vec Loose=Grip[K]*((K>=12?.28:.30)+.044*Swing);
            Vec A=Mix(Loose,Mix(Grip[K],Spread[K],Open),Reach);
            P.Turn[23+2*K+I]=I ? Angle{-A.X,A.Y,-A.Z} : A.Value();
        }
    }
    static void Arm(FWorkerPose& P,int I,Rot Chest,Vec Spine,Vec Wrist,Rot Hand,
                    double Reach,double Swing,double Check)
    {
        double D=I?1.:-1.;
        const Vec Collar={.0086712,D*.02443,1.484278};
        const Vec Shoulder={-.0225527,D*.1587823,1.4846435};
        const Vec Upper={.0052706,D*.1439608,-.1873441};
        const Vec Lower={.152514,D*.1127711,-.1183548};
        P.Turn[9+I]={D*2.*Reach,0.,-D*(8.*Reach+Swing)};
        Rot Neckline=Chest*Turn({P.Turn[9+I].X,0.,P.Turn[9+I].Z});
        Vec Point=Spine+Chest.Apply(Collar-Vec{-.032967,0.,1.2363008})+Neckline.Apply(Shoulder-Collar);
        Vec Delta=Wrist-Point,Line=Delta.Unit();
        // Outside the closed grasp, soften the temporary IK target
        // before blending out. Never pass through straight-arm lock.
        double L=Delta.Length();
        if(L>.440)
        {
            double Excess=L-.440;
            L=.440+.010*Excess/(.010+Excess);
            Delta=Line*L;
        }
        double Along=(Upper.Dot(Upper)-Lower.Dot(Lower)+L*L)/(2.*L);
        double Bend=std::sqrt(std::max(0.,Upper.Dot(Upper)-Along*Along));
        Vec Pole={-.66,D*.84,-.74};
        Vec Elbow=Line*Along+(Pole-Line*Line.Dot(Pole)).Unit()*Bend;
        Rot U=Aim(Upper,Elbow);
        Rot F=Aim(Hand.Apply(Lower),Delta-Elbow)*Hand;
        // On the empty journey the hands relax out of opposition and the
        // elbows swing with the actual step. Fold up to inspect the feed.
        // Shorter backswing on the pouch side; clear the hip roll.
        double Guard=(I?1.:.64)*Ease(Swing,.48,-.42);
        Rot Rest=Aim(Upper,{.13+.435*Swing+.18*Check+.065*Guard,D*(.49+.08*Check+.21*Guard),-.91});
        Rot Free=Aim(Rest.Apply(Lower),{.55+.364*Swing+.42*Check+.04*Guard,-D*(.12+.19*Check-.34*Guard),-.81+1.23*Check})*Rest;
        P.Turn[14+I]=Mix(Rest.Log(),(Neckline.Inv()*U).Log(),Reach).Value();
        P.Turn[19+I]=Mix((Rest.Inv()*Free).Log(),(U.Inv()*F).Log(),Reach).Value();
        P.Turn[21+I]=Mix({D*3.,-4.-6.*Check,-D*7.},(F.Inv()*Hand).Log(),Reach).Value();
    }
public:
    static void Sample(const FFilterRun& Run,double Seconds,FWorkerPose& P)
    {
        using Job=FFilterRun::EWork;
        const auto S=Run.Step();P.Walk(S);
        const Job J=Run.Work();
        const double U=Run.Progress(),Age=Run.Age();
        const bool Bind=J==Job::Bind,Out=J==Job::Unload,Walk=J==Job::Carry;
        const bool Lift=J==Job::Lift,Ready=Run.Stock()>0;
        const int Count=Bind?Run.Manifest():Run.Load();
        const double Pair=Count==2?1.:0.;
        // Reserve under the hood, advance to the stop, check both edges.
        // At delivery the freight runs completely into the second hood
        // before the manifest clears. Hold on the carriage for a full slow
        // player tick even with the shorter, single-filter stroke.
        double Feed=Bind?Ease(U,.025,.435):Out?1.-Ease(U,.64,.95):1.;
        double Up=Lift?Ease(U,0.,1.):Walk?1.:Out?1.-Ease(U,.045,.36):0.;
        double Reach=Bind?Ease(U,0.,.51):Out?1.-Ease(U,.612,.987):(Lift || Walk?1.:0.);
        const double Phase=Seconds*1.72;
        const double Breath=std::isfinite(Phase)?std::sin(Phase):0.;
        // Sort may wait indefinitely. Only anticipate when stock exists;
        // Age/Progress is the actual span, including any late supply.
        const double Check=J==Job::Sort ? (Ready && U>0.?Ease(Age/U-Age,3.10,.08):0.) : Bind?1.-Reach*Reach:0.;
        const double Beat=S.Swing;
        const double Lean=Reach*(15.-(13.5+3.4*Pair)*Up)+4.*Check+.62*Breath
                          +Beat*Beat*(Walk?1.3:1.75);
        const double Twist=(Walk?10.4:12.5)*Beat+2.7*Check;
        const Vec Pivot={-.033677895,0.,.994501829};
        constexpr Vec Back[]={{-.0655412,0.,1.0578932},{-.0439524,0.,1.1317568},{-.032967,0.,1.2363008}};
        Rot Chest=Turn({S.Pelvis.X,S.Pelvis.Y,S.Pelvis.Z});Vec Spine=Pivot;
        for(int K=0;K<3;++K)
        {
            Spine=Spine+Chest.Apply(Back[K]-(K?Back[K-1]:Pivot));
            Vec A=Vec{-.61*S.Pelvis.X,Lean-.92*S.Pelvis.Y,Twist}*(K==0?.32:K==1?.38:.30);
            P.Turn[2+K]=A.Value();Chest=Chest*Turn(A);
        }
        // Settle nearer the belt under two discs. Let the turn and the
        // weight shift through the wrists, damping the vertical footfall.
        Vec At=Mix({.755-.35*Feed,0.,1.326-S.Z},
                   {.365-.017*Pair+.004*Beat*Beat,-.009*Beat,1.438-.016*Pair-S.Z+.53*(S.Z-.315)},Up);
        // Lift just above travel height before settling into the turn.
        if(Lift)At.Z+=(.007+.005*Pair)*Ease(U,.22,.71)*(1.-Ease(U,.71,1.));
        Rot Tray=Turn({.74*Beat,.6*Beat*Beat,2.4*Beat});
        Rot Pin=Tray*Turn({0.,14.,0.});
        if(Count>0)
        {
            Rot World=Turn({0.,0.,S.Yaw});
            Vec Origin=Vec{S.X,S.Y,S.Z}+World.Apply(At);Rot Frame=World*Tray;
            for(int K=0;K<=Count;++K)
            {
                double Height=K?.022+.046*(K-1):0.;
                P.Prop[K]={(Origin+Frame.Apply({0.,0.,Height})).Value(),Frame.Log().Value(),true};
            }
        }
        for(int I=0;I<2;++I)
        {
            double D=I?1.:-1.;
            double Open=Bind?1.-Ease(U,.61+.045*I,.89+.04*I):Out?Ease(U,.421+.018*I,.586+.017*I):0.;
            double Inspect=Bind?Ease(U,.18,.43)*(1.-Ease(U,.49,.665)):0.;
            Vec Mark=(Bind || (Out && Up==0.)) ? Vec{.405,0.,1.326-S.Z} : At;
            Vec Wrist=Mark+Tray.Apply({0.,D*.186,.094})+
                Pin.Apply({-.080-.016*Open*(1.-Open)-I*.035*Inspect,
                    D*(.036+.062*Open+.012*Inspect),(.063-.038*I)*Inspect-.004*Ease(Open,0.,.35)});
            Rot Hand=Pin*Turn({-D*33.1995,-43.1785,-D*9.0989});
            double Swing=-D*Beat;
            Arm(P,I,Chest,Spine,Wrist,Hand,Reach,Swing,Check*(I?.42:1.));
            Fingers(P,I,Reach,Open*(1.72-.72*Open),Swing);
        }
    }
};
}
