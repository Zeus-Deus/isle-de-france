#pragma once
#include "PilotChart.h"
#include <array>
#include <cmath>

namespace Lemuria
{
struct FVisitors
{
    struct FPoint
    {
        double X,Y,Z;
        FPoint operator+(FPoint B) const { return {X+B.X,Y+B.Y,Z+B.Z}; }
        FPoint operator-(FPoint B) const { return {X-B.X,Y-B.Y,Z-B.Z}; }
        FPoint operator*(double S) const { return {X*S,Y*S,Z*S}; }
        double Sq() const { return X*X+Y*Y+Z*Z; }
    };
    struct FSighting { double X,Y,Z,Yaw,Pitch,Roll,Scale,Stroke; int Kind; };
    // Indices stay bound to the same animal for the lifetime of the shoal.
    static constexpr int School=30, Grazers=8, Turtle=School+Grazers;
    std::array<FSighting,Turtle+1> Swarm{};

private:
    static constexpr double Degrees=57.29577951308232, Tau=6.283185307179586;
    struct FTrack { FPoint P,V,Goal; };
    FPoint LastDiver{},LastBoat{},Swim{},Wake{};
    bool WasWet=false;
    std::array<FTrack,Turtle+1> Tracks{};
    double Time=0.,Beat=0.,Glide=0.,Arc=.94;
    bool Ready=false;

    static double Clip(double V,double Lo,double Hi) { return V<Lo ? Lo : V>Hi ? Hi : V; }
    static double Seed(int I) { return (I*719+17)%997/997.; }
    static FPoint World(FPoint P) { return {P.X-422.,P.Y-580.,P.Z}; }
    static double Course(FPoint V) { return Degrees*std::atan2(V.Y,V.X); }

    // Across the pass. Each fish samples a different length of the turning
    // front. Vary its place across and through the shoal on slower rhythms.
    static FPoint Front(int I,double T)
    {
        const double A=Tau*Seed(7*I+3), B=Tau*Seed(11*I+2);
        const double U=.164*T+.34*std::sin(.109*T)+.098*std::sin(.39*T)
            +.85+.68*(Seed(I*5)-.5)+.058*std::sin(A+.63*T);
        const double Width=1.86*(Seed(I*13)-.5)+.27*std::sin(.37*T+B);
        return {-1.+(4.84+Width)*std::cos(U)+.64*std::sin(.215*T+.3),
                (3.85+Width)*std::sin(U)+.82*std::sin(.28*T+1.)+.46*std::cos(.079*T),
                -2.31+.69*(Seed(I*17)-.5)+.14*std::cos(.34*T+B)+.15*std::sin(.27*T)};
    }

    // Three small territories just off the crowns. Slow over a feeding patch,
    // lift and dart to the next one; the snout dips during each pause.
    static FPoint Browse(int I,double T)
    {
        const int J=I-School;
        const bool East=J<4,North=J>=6;
        const double A=T*(.208+.093*Seed(I))+(East ? 1.57*J : 3.14*(J%2));
        const double U=A+.48*std::sin(A*1.77+J);
        const double X=(East ? 3.49 : North ? 1.95 : -7.52)+(.7+.4*Seed(5*I))*std::cos(U)+.22*std::cos(.34*T+J);
        const double Y=(East ? -5.54 : North ? 6.72 : .98)
            +(East ? 1.33 : North ? 1.05 : 1.96)*std::sin(U)+.28*std::sin(.36*T+J);
        return {X,Y,(East ? -3.27 : North ? -3.82 : -5.68)+.17*std::cos(A*1.77+J)+.058*std::sin(T*1.87+J)};
    }

    // Stroke keys are cyclic. Hold outstretched part way through recovery,
    // not with paddles tucked under the shell. Let the thrust decay into it.
    void Paddle(double Dt)
    {
        if (Glide>0.) Glide-=Dt;
        else
        {
            const double Old=Beat;
            Beat+=Dt/(4.18+.26*std::sin(.28*Time));
            if (Beat>=1.) Beat-=1.;
            if (Old<.72 && Beat>=.72)
            {
                Beat=.72;
                Glide=1.45+1.35*std::sin(.313*Time);
            }
        }
        Arc+=Dt*(.087+.035*std::cos(Tau*(Beat-.31))+.009*std::sin(.33*Time));
    }
    FPoint Passage(const FPilotChart& Survey) const
    {
        const double X=-4.08+3.75*std::cos(Arc)+.54*std::sin(.14*Time);
        const double Y=-5.26*std::sin(Arc)+.64*std::cos(.093*Time);
        const double Depth=Survey.Depth(X-422.,Y-580.);
        return {X,Y,-2.62-.17*Clip(Depth-5.,0.,2.2)+.13*std::sin(.19*Time)+.021*std::cos(Beat*Tau)};
    }

    static FPoint Limited(FPoint V,double Speed)
    {
        const double D=V.Sq();
        return D>Speed*Speed ? V*(Speed/std::sqrt(D)) : V;
    }
    static double Radius(int I) { return I==Turtle ? .93 : I<School ? .17 : .12; }
    struct FReach { FPoint Low,High; };

    // Surveyed clear water relative to the anchorage. The full turning
    // spheres (including swept tips) fit *outside* these pivot limits.
    static FReach Territory(int I)
    {
        if (I==Turtle) return {{-10.,-8.,-3.23},{1.8,8.,-2.36}};
        if (I<School) return {{-9.,-8.,-3.04},{7.,8.,-1.62}};
        if (I<School+4) return {{1.4,-8.,-3.45},{5.05,-3.3,-2.62}};
        if (I>=School+6) return {{.1,4.9,-4.03},{3.55,8.35,-3.45}};
        return {{-10.,-2.8,-5.97},{-5.5,4.6,-4.95}};
    }

    // A passing swimmer can push a fish along a wall. Choose the closest
    // admissible point on the exclusion circle, including wall crossings;
    // simply pushing radially then clamping can trap it against the edge.
    static void Clear(FPoint& P,int I,FPoint Diver,bool Wet,FPoint Boat)
    {
        const FReach Box=Territory(I);
        const FPoint L=Box.Low,H=Box.High;
        P.X=Clip(P.X,L.X,H.X);
        P.Y=Clip(P.Y,L.Y,H.Y);
        P.Z=Clip(P.Z,L.Z,H.Z);
        const FPoint B=P-Boat;
        const double Keel=3.88+Radius(I);
        if (B.X*B.X+B.Y*B.Y<Keel*Keel) P.Z=Clip(P.Z,L.Z,Boat.Z-1.22-Radius(I));
        if (!Wet) return;
        const FPoint D=P-Diver;
        const double R=Radius(I)+(I==Turtle ? .91 : .69);
        if (D.Sq()>=R*R) return;
        const double Range=std::sqrt(R*R-D.Z*D.Z);
        const double Rho=std::sqrt(D.X*D.X+D.Y*D.Y);
        const FPoint Q={Diver.X+Range*(Rho>1.e-7 ? D.X/Rho : 1.),
                        Diver.Y+Range*(Rho>1.e-7 ? D.Y/Rho : 0.),P.Z};
        if (Q.X>=L.X && Q.X<=H.X && Q.Y>=L.Y && Q.Y<=H.Y) { P=Q; return; }
        FPoint Best=P;
        double Score=1.e6;
        const auto Try=[&](double X,double Y)
        {
            if (X<L.X || X>H.X || Y<L.Y || Y>H.Y) return;
            const FPoint T={X,Y,P.Z};
            if ((T-P).Sq()<Score) { Best=T; Score=(T-P).Sq(); }
        };
        for (const FPoint Side : {L,H})
        {
            const double Dx=Side.X-Diver.X,Dy=Side.Y-Diver.Y;
            if (std::abs(Dx)<Range)
            {
                const double Delta=std::sqrt(Range*Range-Dx*Dx);
                Try(Side.X,Diver.Y+Delta); Try(Side.X,Diver.Y-Delta);
            }
            if (std::abs(Dy)<Range)
            {
                const double Delta=std::sqrt(Range*Range-Dy*Dy);
                Try(Diver.X+Delta,Side.Y); Try(Diver.X-Delta,Side.Y);
            }
        }
        P=Best;
    }

    // Look ahead at the crossing, so a moving diver parts the shoal rather
    // than driving it backwards. The shared alarm reaches followers first
    // as a turn; close swimmers then split to whichever side opens up.
    static FPoint Dodge(FPoint D,FPoint Relative,double Reach,double Gain)
    {
        if (D.Sq()>36.) return {};
        const double Approach=-(D.X*Relative.X+D.Y*Relative.Y+D.Z*Relative.Z);
        const double Lead=Clip(Approach/(.07+Relative.Sq()),0.,.86);
        const FPoint Gap=D+Relative*(Lead*.8);
        const double Dist=std::sqrt(.025+Gap.Sq());
        if (Dist>=Reach) return {};
        FPoint Away=Gap*(1./Dist);
        const double Side=Gap.Y*Relative.X-Gap.X*Relative.Y;
        const double Pass=Clip(Side*3.,-1.,1.)*Lead;
        Away=Away+Limited({-Relative.Y,Relative.X,0.},1.)*Pass;
        Away.Z*=.36;
        const double Weight=1.-Dist/Reach;
        return Away*(Gain*Weight*Weight);
    }

    // Where a radial escape would hit the edge of a grazing patch or pass,
    // start slipping along it before the approaching diver cuts that way off.
    static FPoint Slide(int I,FPoint P,FPoint Diver,FPoint SwimSpeed)
    {
        const FReach Box=Territory(I);
        const FPoint D=P-Diver;
        const double Reach=Radius(I)+.8;
        if (D.Sq()>16.) return {};
        const double Motion=Clip(std::sqrt(SwimSpeed.Sq()),0.,2.8);
        const FPoint Future=D-SwimSpeed*.48;
        const double Force=Clip((Reach+.87-std::sqrt(Future.Sq()))*1.65,0.,1.);
        const auto Along=[&](double Gap,double Across,double Room,double Plus,double Minus)
        {
            if (Room>Reach || Gap<=0.) return 0.;
            const bool Positive=Minus<.8 || (Across>0. && Plus>.8);
            return (Positive ? 1. : -1.)*Clip((Reach-Room)*2.,0.,1.)*Clip(Gap*1.5,0.,1.);
        };
        const double West=P.X-Box.Low.X,East=Box.High.X-P.X;
        const double South=P.Y-Box.Low.Y,North=Box.High.Y-P.Y;
        const double X=Along(std::abs(D.Y),Future.X,D.Y>0. ? North : South,East,West);
        const double Y=Along(std::abs(D.X),Future.Y,D.X>0. ? East : West,North,South);
        return FPoint{X,Y,0.}*(Force*(.68+Motion));
    }

    // Hard non-penetration backstop, not the normal steering rule. Turtle
    // has right of way. Leave slack so a chain of corrections can settle.
    void Separate(FPoint Diver,bool Wet,FPoint Boat)
    {
        for (int I=0;I<=Turtle;++I) Clear(Tracks[I].P,I,Diver,Wet,Boat);
        for (int Pass=0;Pass<12;++Pass)
        {
            bool Moved=false;
            for (int I=Turtle;I>0;--I) for (int J=0;J<I;++J)
            {
                FPoint& A=Tracks[I].P;
                FPoint& B=Tracks[J].P;
                const double Gap=Radius(I)+Radius(J)+.048;
                FPoint Delta=A-B;
                if (Delta.Sq()>=Gap*Gap) continue;
                if (Delta.Sq()<1.e-12) Delta={.00001,0.,0.};
                const double Length=std::sqrt(Delta.Sq());
                Moved=Moved || Length<Gap-.002;
                Delta=Delta*((Gap-Length)/Length);
                if (I!=Turtle)
                {
                    Delta=Delta*.5;
                    A=A+Delta;
                    Clear(A,I,Diver,Wet,Boat);
                }
                B=B-Delta;
                Clear(B,J,Diver,Wet,Boat);
            }
            if (!Moved) break;
        }
    }

    void Pose(int I,double Dt)
    {
        auto& S=Swarm[I];
        const FPoint W=World(Tracks[I].P);
        if (Ready)
        {
            const FPoint Motion=(W-FPoint{S.X,S.Y,S.Z})*(1./Dt);
            const bool Shell=I==Turtle;
            const double Speed=std::sqrt(Motion.X*Motion.X+Motion.Y*Motion.Y);
            const double Turn=Speed>.035 ? std::remainder(Course(Motion)-S.Yaw,360.) : 0.;
            const double Rate=Shell ? 73. : 305.;
            const double Twist=Clip(Turn*(Shell ? 5. : 12.),-Rate,Rate);
            S.Yaw+=Twist*Dt;
            const double Lift=Shell ? 12. : 24.;
            double Pitch=Clip(Degrees*std::atan2(Motion.Z,Speed+.08),-Lift,Lift);
            if (I>=School && !Shell) Pitch-=Clip((.24-Speed)*110.,0.,23.);
            S.Pitch+=(Pitch-S.Pitch)*Dt*(Shell ? 3. : 8.);
            const double Lean=Clip(Twist*(Shell ? .36 : .125),-19.,19.);
            S.Roll+=(Lean-S.Roll)*Dt*(Shell ? 3. : 7.);
        }
        S.X=W.X; S.Y=W.Y; S.Z=W.Z;
        S.Stroke=I==Turtle ? Beat : 0.;
    }

    void Advance(const FPilotChart& Survey,double Dt,FPoint Diver,FPoint Boat,bool Wet)
    {
        Time+=Dt;
        Paddle(Dt);
        FPoint Centre{},Flow{};
        for (int I=0;I<School;++I)
        {
            Centre=Centre+Tracks[I].P*(1./School);
            Flow=Flow+Tracks[I].V*(1./School);
        }
        const FPoint Alarm=Wet ? Dodge(Centre-Diver,Flow-Swim,3.8,2.1) : FPoint{};
        std::array<FPoint,Turtle+1> Want{};
        for (int I=0;I<=Turtle;++I)
        {
            auto& T=Tracks[I];
            const bool Fish=I<School,Shell=I==Turtle;
            const FPoint Goal=Shell ? Passage(Survey) : Fish ? Front(I,Time) : Browse(I,Time);
            if (!Ready)
            {
                auto& S=Swarm[I];
                S.Kind=Shell ? 2 : Fish ? 0 : 1;
                S.Scale=Shell ? 1. : .84+.23*Seed(I*31);
                T.P=T.Goal=Goal;
                T.V=Shell ? FPoint{-.205,-.31,0.} : ((Fish ? Front(I,.1) : Browse(I,.1))-Goal)*10.;
                S.Yaw=Course(T.V);
                continue;
            }
            const FPoint Current=(Goal-T.Goal)*(1./Dt);
            const FPoint Seek=Limited((T.Goal-T.P)*(Shell ? .5 : .98),Shell ? .41 : .96);
            T.Goal=Goal;
            FPoint V=Current+Seek;
            if (Fish) V=V+Alarm+(Flow-T.V)*.14;
            if (Wet)
            {
                V=V+Dodge(T.P-Diver,T.V-Swim,Shell ? 4.25 : Fish ? 2.85 : 2.32,Shell ? 3.9 : 5.);
                V=V+Slide(I,T.P,Diver,Swim);
            }
            const FPoint Hull=T.P-Boat;
            if (Hull.Sq()<49.)
            {
                const double Wash=Clip((7.-std::sqrt(Hull.Sq()))*.19,0.,1.)*Clip(.07+Wake.Sq()*.12,0.,1.);
                V.Z-=Wash*(Shell ? .12 : .41);
                V=V+Limited({Hull.X,Hull.Y,0.},1.)*(Wash*.34);
            }
            if (!Shell)
            {
                const auto& Large=Tracks[Turtle];
                V=V+Dodge(T.P-Large.P,T.V-Large.V,2.24,4.6);
                for (int J=0;J<Turtle;++J) if (J!=I)
                {
                    const FPoint Delta=T.P-Tracks[J].P;
                    if (Delta.Sq()>.78) continue;
                    const FPoint Next=Delta+(T.V-Tracks[J].V)*.19;
                    const double Gap=Radius(I)+Radius(J)+.22;
                    if (Next.Sq()<Gap*Gap)
                        V=V+Delta*(3.25*(Gap-std::sqrt(Next.Sq()))/std::sqrt(.01+Delta.Sq()));
                }
            }
            const double Rise=Shell ? .19 : Fish ? .46 : .34;
            V.Z=Clip(V.Z,-Rise,Rise);
            Want[I]=Limited(V,Shell ? 1.18 : Fish ? 2.18 : 1.41);
        }
        if (Ready) for (int I=0;I<=Turtle;++I)
        {
            auto& T=Tracks[I];
            T.V=T.V+(Want[I]-T.V)*(Dt*(I==Turtle ? 4. : 9.));
            T.P=T.P+T.V*Dt;
        }
        Separate(Diver,Wet,Boat);
        for (int I=0;I<=Turtle;++I) Pose(I,Dt);
        Ready=true;
    }

public:
    // Retain one instance. Positions in world metres, attitude in degrees.
    // The first call seeds a complete shoal even at zero elapsed time.
    // Cap recovery after suspension; no fast forwarding through the reef.
    void Tick(const FPilotChart& Survey,double Dt,FPoint Diver,FPoint Boat,bool Immersed)
    {
        Diver=Diver+FPoint{422.,580.,0.};
        Boat=Boat+FPoint{422.,580.,0.};
        if (!Ready)
        {
            Advance(Survey,0.,Diver,Boat,Immersed);
            LastDiver=Diver; LastBoat=Boat; WasWet=Immersed;
        }
        if (!(Dt>0.)) return;
        Dt=Clip(Dt,0.,.25);
        if (!WasWet || !Immersed) { LastDiver=Diver; Swim={}; }
        const FPoint Step=Diver-LastDiver,Drift=Boat-LastBoat;
        const double Blend=1.-std::exp(-Dt*9.);
        Swim=Swim+(Limited(Step*(1./Dt),3.)-Swim)*Blend;
        Wake=Wake+(Limited(Drift*(1./Dt),10.)-Wake)*Blend;
        const int Steps=int(std::ceil(Dt*30.));
        for (int K=1;K<=Steps;++K)
        {
            const double F=double(K)/Steps;
            Advance(Survey,Dt/Steps,LastDiver+Step*F,LastBoat+Drift*F,Immersed);
        }
        LastDiver=Diver; LastBoat=Boat; WasWet=Immersed;
    }
};
}
