#pragma once
#include "PilotChart.h"
#include "CleaningStation.h"
#include <array>
#include <cmath>

#define LEMURIA_OPTIONAL_CLEANER 1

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
    TCleaningStation<FPoint,FSighting> Station;

    // Keep the original shoal if the resident mesh or its material is absent.
    void WithoutCleaner(){Staffed=false;Station={};}

private:
    bool Staffed=true;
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
    // The single resident uses the northern territory, not a Swarm slot.
    static constexpr int Resident=Turtle+1;
    static double Radius(int I) { return I==Resident ? .05 : I==Turtle ? .93 : I<School ? .17 : .12; }
    static double DiverRadius(int I) { return Radius(I)+(I==Turtle ? .91 : .69); }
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
        const double R=DiverRadius(I);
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
            const double Offer=I==Station.Client ? Station.Present() : 0.;
            const double Move=Speed>.035 ? std::remainder(Course(Motion)-S.Yaw,360.) : 0.;
            const double Turn=Move*(1.-Offer)+Offer*std::remainder(180.-S.Yaw,360.);
            const double Rate=Shell ? 73. : 305.;
            const double Twist=Clip(Turn*(Shell ? 5. : 12.),-Rate,Rate);
            S.Yaw+=Twist*Dt;
            const double Lift=Shell ? 12. : 24.;
            double Pitch=Clip(Degrees*std::atan2(Motion.Z,Speed+.08),-Lift,Lift);
            if (I>=School && !Shell) Pitch-=Clip((.24-Speed)*110.,0.,23.);
            Pitch=Pitch*(1.-Offer)+Offer*(19.+1.8*std::sin(Time*2.7));
            S.Pitch+=(Pitch-S.Pitch)*Dt*(Shell ? 3. : 8.);
            const double Lean=Clip(Twist*(Shell ? .36 : .125),-19.,19.);
            S.Roll+=(Lean-S.Roll)*Dt*(Shell ? 3. : 7.);
        }
        S.X=W.X; S.Y=W.Y; S.Z=W.Z;
        S.Stroke=I==Turtle ? Beat : 0.;
    }

    // A client leaving the station must not get herded into a corner of
    // the crown. Cross the swimmer's course early if the near side runs
    // out of water. Do not rely on pushing the fish across an edge later.
    FPoint Slipstream(FPoint P,FPoint Diver,FPoint Free) const
    {
        const double Speed=std::hypot(Swim.X,Swim.Y);
        const FPoint D=P-Diver;
        if (Speed<.4 || D.Sq()>10. || std::abs(D.Z)>.93) return Free;
        const FPoint Side{-Swim.Y/Speed,Swim.X/Speed,0.};
        const double Ahead=D.X*Side.Y-D.Y*Side.X;
        const double Offset=D.X*Side.X+D.Y*Side.Y;
        if (Ahead<0. || Ahead>2.25 || std::abs(Offset)>1.18) return Free;
        const FReach Box=Territory(School+6);
        const auto Room=[&](double Sign)
        {
            const FPoint Q=P+Side*(Sign*1.04-Offset);
            return std::min({Q.X-Box.Low.X,Box.High.X-Q.X,Q.Y-Box.Low.Y,Box.High.Y-Q.Y});
        };
        double Sign=Offset>0. ? 1. : -1.;
        if (Room(Sign)<.08 && Room(-Sign)>Room(Sign)+.12 && Ahead>1.) Sign=-Sign;
        const double Blend=Clip((2.25-Ahead)*2.,0.,1.)*Clip((1.18-std::abs(Offset))*4.,0.,1.);
        const FPoint Escape=Side*((Sign*1.08-Offset)*3.2);
        return Free*(1.-Blend)+Escape*Blend;
    }

    // A turn can put the swimmer across the escape selected by Slipstream.
    // Cut back around the diver before the circle meets a territory edge
    // and leaves disconnected arcs. Steer the desired velocity, so the
    // wrasse's return to its berth cannot cancel the turn.
    FPoint RoundDiver(int I,FPoint P,FPoint V,FPoint Diver,FPoint Wish) const
    {
        // Let the pair finish backing out of contact before splitting.
        if ((I==Station.Client || I==Resident) && Station.HoldingPair()) return Wish;
        const FPoint D=P-Diver;
        const double Range=DiverRadius(I);
        const double Distance=std::sqrt(D.Sq());
        const double Closing=Clip((D.X*Swim.X+D.Y*Swim.Y+D.Z*Swim.Z)/std::max(.01,Distance),0.,1.4);
        // Do not orbit a stationary observer. Recover the ordinary browse
        // as the swimmer slows below the slipstream turn speed.
        const double Motion=Clip(std::sqrt(Swim.Sq())/.4,0.,1.);
        const double Pressure=Motion*Clip((Range+.42+.45*Closing-Distance)/.36,0.,1.);
        if (Pressure<=0.) return Wish;

        // Use the tangent angle to the padded exclusion sphere. Bias the
        // choice of side towards the centre and behind the swimmer's kick.
        const auto Box=Territory(I);
        const FPoint In=(Box.Low+Box.High)*.5-P;
        const double Across=std::hypot(D.X,D.Y);
        if (Across<1.e-6) return Wish;
        const FPoint Normal{D.X/Across,D.Y/Across,0.};
        const FPoint Side{-Normal.Y,Normal.X,0.};
        const double Out=-(Normal.X*In.X+Normal.Y*In.Y);
        const double Blend=Pressure*Clip((Out+.12)/.65,0.,1.);
        FPoint Lead=In+V*.16-Swim*.48;

        // A swimmer following the turn can otherwise close the wall
        // before we have crossed the leading edge of the exclusion arc.
        const double Room=std::min({P.X-Box.Low.X,Box.High.X-P.X,P.Y-Box.Low.Y,Box.High.Y-P.Y});
        double Burst=1.94+Clip(Range-Room,0.,.4);
        if (I!=Resident)
        {
            // Keep their order along the tangent when shoulder to shoulder.
            // Opposing turns can otherwise pin both browsers between the
            // swimmer and a wall, unable to round either side in time.
            const FPoint Apart=P-Tracks[I==School+6 ? School+7 : School+6].P;
            const double Gap=std::sqrt(Apart.Sq());
            Burst+=Clip(Gap-.4,0.,.4);
            Lead=Lead+Apart*Clip((.72-Gap)*7.,0.,3.);
        }
        const double Sign=Side.X*Lead.X+Side.Y*Lead.Y>0. ? 1. : -1.;
        const double Sine=Clip((Range+.04)/Distance,0.,1.);
        const FPoint Escape=Side*(Sign*Sine)-Normal*std::sqrt(1.-Sine*Sine);
        FPoint CourseAway=Wish*(1.-Blend)+Escape*(Burst*Blend);
        // Browsers dive back to the crown under pressure; the smaller
        // wrasse breaks high so a grazer cannot pin it against the swimmer.
        const double Height=I==Resident ? Box.High.Z-.05 : Box.Low.Z+.05;
        CourseAway.Z+=Pressure*(Clip((Height-P.Z)*5.,-.65,.65)-CourseAway.Z);

        // Under a descending swimmer the horizontal section of the sphere
        // opens very fast. Make room laterally while still clear in depth.
        const double Below=Pressure*Clip((.72-Across)/.25,0.,1.);
        if (Below<=0.) return CourseAway;
        const double Radial=Clip((Room-.2)/Range,0.,1.);
        const FPoint Away=Normal*Radial+Side*(Sign*std::sqrt(1.-Radial*Radial));
        return CourseAway*(1.-Below)+Away*(Burst*Below);
    }

    // Reserve room for the next kick even above or below the fish. Near
    // the poles of a sphere its horizontal section expands arbitrarily
    // fast. Continue the surface along its 45-degree tangent instead:
    // one metre of descent now costs at most one metre of sideways travel.
    // Use the available depth as well as that lateral route. The soft
    // margin yields to the reach of this stroke; Clear remains the hard
    // backstop for an eye first appearing inside an occupied patch.
    void MakeRoom(int I,FPoint Old,FPoint& Q,FPoint Diver,double Dt) const
    {
        constexpr double RootTwo=1.4142135623730951;
        const double R=DiverRadius(I)+.055;
        const double Reach=(I==Resident ? 2.46 : 2.87)*Dt;
        const double Nearby=RootTwo*R+.20;
        if ((Old-Diver).Sq()>Nearby*Nearby) return;
        const FReach Box=Territory(I);
        for (int Pass=0;Pass<6;++Pass)
        {
            const FPoint D=Q-Diver;
            const double Width=std::sqrt(D.X*D.X+D.Y*D.Y);
            FPoint N{D.X,D.Y,Clip(D.Z,-Width,Width)};
            if (Width<1.e-7) N={Q.X<(Box.Low.X+Box.High.X)*.5 ? 1. : -1.,0.,D.Z<0. ? -1. : 1.};
            N=N*(1./std::sqrt(N.Sq()));
            const double Push=R-(N.X*D.X+N.Y*D.Y+N.Z*D.Z);
            bool Moved=Push>1.e-6;
            if (Moved) Q=Q+N*Push;

            const auto Leave=[&](FPoint Other,double Gap)
            {
                const FPoint A=Q-Other;
                if (A.Sq()>=Gap*Gap || A.Sq()<1.e-12) return;
                Q=Other+A*(Gap/std::sqrt(A.Sq()));
                Moved=true;
            };
            // Do not squeeze a neighbour against the advancing eye. Work
            // only with the two browsers and resident of this crown;
            // keep a little slack over the final separation distances.
            if (I==Resident)
            {
                for (int J=School+6;J<Turtle;++J) Leave(Tracks[J].P,.205);
            }
            else
            {
                Leave(Tracks[I==School+6 ? School+7 : School+6].P,.30);
                if (Staffed) Leave(Station.Location(),.205);
            }
            if (!Moved) break;
            Q.X=Clip(Q.X,Box.Low.X,Box.High.X);
            Q.Y=Clip(Q.Y,Box.Low.Y,Box.High.Y);
            Q.Z=Clip(Q.Z,Box.Low.Z,Box.High.Z);
            Q=Old+Limited(Q-Old,Reach);
        }
    }

    void Tend(double Dt,FPoint Diver,FPoint Boat,bool Wet)
    {
        const FPoint P=Station.Location(),V=Station.Drift();
        FPoint Avoid=Wet ? Dodge(P-Diver,V-Swim,1.42,6.)+Slide(Resident,P,Diver,Swim) : FPoint{};
        for (int I=0;I<=Turtle;++I)
        {
            const FPoint D=P-Tracks[I].P;
            if (D.Sq()<2.) Avoid=Avoid+Dodge(D,V-Tracks[I].V,Radius(I)+.23,1.84);
        }
        if (Wet) Avoid=Slipstream(P,Diver,Avoid);
        const auto Escape=[&](FPoint Wish){return Wet ? RoundDiver(Resident,P,V,Diver,Wish) : Wish;};
        Station.Swim(Dt,Time,Swarm,Avoid,Escape,[&](FPoint& Q,int Partner)
        {
            if (Wet && Ready && !Station.HoldingPair()) MakeRoom(Resident,P,Q,Diver,Dt);
            Clear(Q,Resident,Diver,Wet,Boat);
            for (int Pass=0;Pass<6;++Pass)
            {
                bool Moved=false;
                for (int I=Turtle;I>=0;--I) if (I!=Partner)
                {
                    const FPoint Delta=Q-Tracks[I].P;
                    const double Gap=Radius(Resident)+Radius(I)+.008;
                    if (Delta.Sq()>=Gap*Gap) continue;
                    Q=Tracks[I].P+(Delta.Sq()<1.e-12 ? FPoint{Gap,0.,0.} : Delta*(Gap/std::sqrt(Delta.Sq())));
                    Clear(Q,Resident,Diver,Wet,Boat);
                    Moved=true;
                }
                if (!Moved) break;
            }
        });
    }

    void Advance(const FPilotChart& Survey,double Dt,FPoint Diver,FPoint Boat,bool Wet)
    {
        Time+=Dt;
        Paddle(Dt);
        if (Ready && Staffed) Station.Decide(Dt,Time,Tracks,School+6,Diver,Swim,Wet,Boat,Wake);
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
            if (Wet && I>=School+6 && !Shell) V=Slipstream(T.P,Diver,V);
            if (I==Station.Client) V=Station.Steer(T.P,V);
            else if (I>=School+6 && !Shell && Station.Client>=0)
            {
                // Leave the active pair a way out. Otherwise a second
                // browser can cross the wrasse's line of withdrawal.
                V=V+Dodge(T.P-Station.Berth,T.V,.76,3.8);
            }
            const double Rise=Shell ? .19 : Fish ? .46 : .34;
            V.Z=Clip(V.Z,-Rise,Rise);
            Want[I]=Limited(V,Shell ? 1.18 : Fish ? 2.18 : 1.41);
            if (Wet && I>=School+6 && !Shell) Want[I]=RoundDiver(I,T.P,T.V,Diver,Want[I]);
        }
        if (Ready) for (int I=0;I<=Turtle;++I)
        {
            auto& T=Tracks[I];
            T.V=T.V+(Want[I]-T.V)*(Dt*(I==Turtle ? 4. : 9.));
            const FPoint Old=T.P;
            T.P=T.P+T.V*Dt;
            if (Wet && I>=School+6 && I<Turtle && !(I==Station.Client && Station.HoldingPair()))
                MakeRoom(I,Old,T.P,Diver,Dt);
        }
        Separate(Diver,Wet,Boat);
        for (int I=0;I<=Turtle;++I) Pose(I,Dt);
        if (Staffed) Tend(Dt,Diver,Boat,Wet);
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
