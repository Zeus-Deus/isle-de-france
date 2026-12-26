#pragma once
#include "PilotChart.h"
#include "Fetch.h"
#include "LaunchHull.h"
#include <array>

namespace Lemuria
{
// Horizontal school dynamics in metres. Z is world height, not immersion.
// A bank owns both its residents and its visiting jack, never a camera.
struct FLagoonLife
{
    static constexpr int School=16,Sites=8;
    struct FPoint
    {
        double X=0.,Y=0.;
        FPoint operator+(FPoint B) const {return {X+B.X,Y+B.Y};}
        FPoint operator-(FPoint B) const {return {X-B.X,Y-B.Y};}
        FPoint operator*(double S) const {return {X*S,Y*S};}
        double Dot(FPoint B) const {return X*B.X+Y*B.Y;}
        double Sq() const {return Dot(*this);}
        double Size() const {return std::sqrt(Sq());}
        FPoint Unit() const {return *this*(1./std::max(.00001,Size()));}
        FPoint Side() const {return {-Y,X};}
    };
    struct FBather {FPoint P,V;bool Wet=false;};
    struct FBody
    {
        FPoint P,V;
        double Z=0.,Yaw=0.,Pitch=0.,Roll=0.,Scale=1.,Stroke=0.,Effort=0.,Alarm=0.,Sip=0.;
        bool Jack=false;
        double Length() const {return Scale*(Jack?.545:.125);}
    };
    enum class EHunt {Cruise,Stalk,Strike,Recover};
    struct FBank
    {
        FPoint Home,Shelf,Food,Run;
        std::array<FBody,School+1> Fish{},Before{};
        EHunt Hunt=EHunt::Cruise;
        double Rest=0.,Age=0.,Bloom=0.;
        int Target=-1,Rations=0,Patch=0;
    };
    std::array<FBank,Sites> Banks{};
    double Time=0.;
    bool Ready=false;
    // Fixed biological clock; interpolate only the displayed pose. Headings
    // and tail cycles are unwrapped, so interpolation crosses zero normally.
    FBody Pose(int K,int I) const
    {
        const auto& A=Banks[K].Before[I];
        auto B=Banks[K].Fish[I];
        const double U=1.-Lag/Step;
        B.P=B.P+(A.P-B.P)*U;B.Z+=(A.Z-B.Z)*U;B.Yaw+=(A.Yaw-B.Yaw)*U;
        B.Pitch+=(A.Pitch-B.Pitch)*U;B.Roll+=(A.Roll-B.Roll)*U;
        B.Stroke+=(A.Stroke-B.Stroke)*U;B.Effort+=(A.Effort-B.Effort)*U;
        return B;
    }
    void Tick(const FPilotChart& Chart,const FFetch& Wave,const FLaunchHull& Hull,FBather Walker,double Now,double Dt)
    {
        if(!Ready)Seed(Chart);
        if(!(Dt>0.))return;
        Lag+=Dt;
        // Sample the sea on a stable lattice, even when frames straddle a
        // step. Resync the water (not the animals) after a pause or seek.
        if(Time==0. || std::abs(Now-(Origin+Time+Lag))>.004)Origin=Now-(Time+Lag);
        while(Lag+1.e-10>=Step)
        {
            Lag=std::max(0.,Lag-Step);Time+=Step;
            for(int K=0;K<Sites;++K)Advance(Banks[K],K,Chart,Wave,Hull,Walker,Origin+Time);
        }
    }
private:
    static constexpr double Step=1./30.,Tau=6.283185307179586;
    double Lag=0.,Origin=0.;
    static FPoint Axis(double A){return {std::cos(A),std::sin(A)};}
    static double Sat(double A){return std::clamp(A,0.,1.);}
    static double Room(const FPilotChart& Chart,FPoint P)
    {
        return Chart.RadiusDepth(P.X,P.Y);
    }
    // Passage's depth-dependent set, and short backwash on the inner lip.
    static FPoint Current(FPoint P,double Depth,double T,double Swash)
    {
        const double Set=Sat((Depth-.82)/2.7);
        return {Set*(.102+.067*std::sin(.003*P.Y+.019*T))+.013*std::sin(.31*T+.4*P.Y),
                Set*(-.065+.053*std::sin(.018*P.X+.013*T))+.37*Swash};
    }
    void Move(FBody& F,FPoint Aim,double Speed,double Z,FPoint Stream,const FPilotChart& Chart,
              const FFetch& Wave,double Now) const
    {
        // Don't enter water where the next trough can beach us. Look ahead
        // along the desired course and feel for the open side of a rock.
        const double Draft=F.Jack?.60:.39;
        const auto Probe=F.P+Aim.Unit()*(F.Jack?.67:.32);
        if(Room(Chart,Probe)<Draft+.03)
        {
            const FPoint X{.22,0.},Y{0.,.22};
            const FPoint Slope{Room(Chart,Probe+X)-Room(Chart,Probe-X),Room(Chart,Probe+Y)-Room(Chart,Probe-Y)};
            Aim=Aim.Unit()+Slope.Unit()*1.7;
        }
        const double Error=std::remainder(std::atan2(Aim.Y,Aim.X)-F.Yaw,Tau);
        const double Limit=Step*(F.Jack?4.6:8.2+6.*F.Alarm);
        const double Turn=std::clamp(Error,-Limit,Limit);
        F.Yaw+=Turn;
        F.Roll+=.22*(.37*Turn/Limit-F.Roll);
        const double Pace=F.V.Size();
        Speed*=1.-.72*Sat((std::abs(Error)-.55)/1.8);
        const double Rate=F.Jack?7.:5.;
        const auto Forward=Axis(F.Yaw);
        F.V=Forward*(Pace+std::clamp(Speed-Pace,-Step*Rate,Step*Rate))+Stream*.24;
        auto Next=F.P+F.V*Step;
        auto Floor=Room(Chart,Next);
        if(Floor<Draft)
        {
            Next=F.P;Floor=Room(Chart,Next);F.V={};
        }
        F.P=Next;
        const double Sea=Wave(Next.X,Next.Y,Now);
        const double Pad=F.Jack?.176:.074;
        const double Top=std::min(Sea-Pad,F.Jack?-.299:-.197);
        const double Old=F.Z;
        F.Z=std::clamp(Old+std::clamp((Z+.21*Sea-Old)*.11,-.012,.012),-Floor+Pad,std::max(-Floor+Pad,Top));
        const double Trim=std::clamp((F.Z-Old)*12.,-.14,.14);
        F.Pitch+=.23*(Trim+(F.Sip>0.?.24:0.)-F.Pitch);
        F.Effort+=.3*(Sat(F.V.Size()/(F.Jack?2.45:1.04)+.22*std::abs(Turn)/Limit)-F.Effort);
        F.Stroke+=Step*((F.Jack?.74:1.31)+F.Effort*(F.Jack?3.7:5.2))/F.Scale;
    }
    struct FTraffic
    {
        FBather Walker;
        FPoint Hull,Axis,Velocity;
        // Closest point on the moving vessel's spine, extended in the
        // direction of travel. Split to either side before its bow arrives.
        FPoint Dodge(FPoint P,bool Jack,double& Alarm) const
        {
            FPoint Avoid{};
            const auto Gap=P-Hull;
            if(Gap.Sq()<225.)
            {
                const double Speed=Velocity.Dot(Axis);
                const auto D=Gap-Axis*std::clamp(Gap.Dot(Axis),-1.95+std::min(0.,Speed),2.27+std::max(0.,Speed));
                const double Danger=Sat((2.28+(Jack?.37:0.)+.31*std::abs(Speed)-D.Size())*.83);
                Alarm=Danger;
                Avoid=(D.Sq()<.0001?Axis.Side():D.Unit())*Danger;
            }
            const auto Here=P-Walker.P;
            if(Walker.Wet && Here.Sq()<25.)
            {
                const double Lead=std::clamp(Here.Dot(Walker.V)/(.01+Walker.V.Sq()),0.,.86);
                const auto D=Here-Walker.V*Lead;
                const double Danger=Sat((1.12+.46*Walker.V.Size()+(Jack?.48:0.)-D.Size())*1.35);
                Alarm=std::max(Alarm,Danger);
                Avoid=Avoid+(D.Sq()<.0001?Walker.V.Side().Unit():D.Unit())*Danger;
            }
            return Avoid;
        }
    };
    void Hunt(FBank& B,int K,FPoint Centre,const FPilotChart& Chart,const FFetch& Wave,
              double Now,FPoint Stream,const FTraffic& Traffic) const
    {
        auto& Jack=B.Fish[School];
        B.Age+=Step;B.Rest-=Step;
        auto Change=[&B](EHunt Mode){B.Hunt=Mode;B.Age=0.;};
        // Pick a fish on the exposed shoulder. The strike is committed,
        // not a homing missile; a dodging fish can let it pass.
        if(B.Hunt==EHunt::Cruise && B.Rest<=0.)
        {
            double Best=7.;
            for(int I=0;I<School;++I)
            {
                const auto& F=B.Before[I];
                const double Score=(F.P-Jack.P).Size()-.62*(F.P-Centre).Size()+F.Alarm;
                if(Score<Best && Room(Chart,F.P)>.60)
                {
                    Best=Score;B.Target=I;
                }
            }
            if(B.Target>=0)Change(EHunt::Stalk);
        }
        const auto& Prey=B.Before[std::max(0,B.Target)];
        const auto To=Prey.P-Jack.P;
        if(B.Hunt==EHunt::Stalk && To.Size()<1.77 && To.Unit().Dot(Axis(Jack.Yaw))>.78)
        {
            B.Run=(To+Prey.V*.29).Unit();Change(EHunt::Strike);
        }
        if((B.Hunt==EHunt::Strike && (B.Age>.81 || B.Run.Dot(To)<.34)) ||
           (B.Hunt==EHunt::Stalk && B.Age>6.))
        {
            Change(EHunt::Recover);B.Rest=10.+3.6*std::sin(1.47*Time+K);B.Target=-1;
        }
        if(B.Hunt==EHunt::Recover && B.Age>3.1)Change(EHunt::Cruise);
        const auto Track=B.Home+FPoint{3.3*std::sin(.24*Time+K*2.),-2.8+.84*std::cos(.55*Time+K)};
        auto Aim=Track-Jack.P;
        double Speed=.53,Z=-.51;
        if(B.Hunt==EHunt::Stalk){Aim=To+Prey.V*.43;Speed=1.13;Z=Prey.Z-.095;}
        if(B.Hunt==EHunt::Strike){Aim=B.Run;Speed=2.86;Z=Prey.Z;}
        if(B.Hunt==EHunt::Recover)Speed=.76-.31*Sat(B.Age*.7);
        double Danger=0.;
        const auto Avoid=Traffic.Dodge(Jack.P,true,Danger);
        if(Danger>.05)
        {
            if(B.Hunt==EHunt::Stalk || B.Hunt==EHunt::Strike)
            {
                Change(EHunt::Recover);B.Rest=4.;B.Target=-1;
            }
            Aim=Aim.Unit()+Avoid*4.;Speed=.64+1.67*Danger;
        }
        Move(Jack,Aim,Speed,Z,Stream,Chart,Wave,Now);
    }
    void Advance(FBank& B,int K,const FPilotChart& Chart,const FFetch& Wave,
                 const FLaunchHull& Hull,FBather Walker,double Now) const
    {
        B.Before=B.Fish;
        FPoint Centre{},Flow{};
        for(int I=0;I<School;++I)
        {
            Centre=Centre+B.Before[I].P*(1./School);Flow=Flow+B.Before[I].V*(1./School);
        }
        const auto Stream=Current(Centre,Room(Chart,Centre),Now,Wave(Centre.X,Centre.Y,Now));
        B.Bloom+=Step;
        if(B.Rations<=0 || B.Bloom>8.5)
        {
            const double A=2.4*++B.Patch+K;
            B.Food=B.Home+FPoint{1.58*std::cos(A),1.01*std::sin(1.61*A)};
            B.Rations=5+B.Patch%7;B.Bloom=0.;
        }
        B.Food=B.Food+Stream*Step;
        const auto Forward=Axis(Hull.Yaw);
        const FTraffic Traffic{Walker,{Hull.X,Hull.Y},Forward,Forward*Hull.Surge+Forward.Side()*Hull.Sway};
        Hunt(B,K,Centre,Chart,Wave,Now,Stream,Traffic);
        const auto& Jack=B.Before[School];
        for(int I=0;I<School;++I)
        {
            auto& F=B.Fish[I];
            FPoint Space{},WaveFront{};
            double Relay=0.;
            for(int J=0;J<School;++J)if(I!=J)
            {
                const auto& Other=B.Before[J];
                const auto D=F.P-Other.P;
                const double L2=D.Sq();
                if(L2<.09)Space=Space+D*(.09/std::max(.0004,L2)-1.);
                if(L2<.49 && Other.Alarm>Relay+.07)
                {
                    Relay=Other.Alarm-.07;WaveFront=Other.V.Unit();
                }
            }
            const auto Gap=F.P-Jack.P;
            const double Range=Gap.Size();
            const double Threat=Sat(((B.Hunt==EHunt::Strike?1.87:1.29)-Range)*2.1);
            double Danger=0.;
            const auto Avoid=Traffic.Dodge(F.P,false,Danger);
            F.Alarm=std::max({F.Alarm-Step*.49,Threat,Relay,Danger});
            const auto Food=B.Food-F.P;
            const double A=Time*1.72+I*2.39+K;
            F.Sip-=Step;
            if(F.Alarm>.25)F.Sip=-.1;
            else if(F.Sip<-.72 && Food.Sq()<.34 && B.Rations>0 && std::sin(A)>.42)
            {
                --B.Rations;F.Sip=.22;
            }
            FPoint Aim=Food.Unit()*.49+(Centre-F.P)*.69+Flow*.91+Axis(A)*.23;
            double Speed=.235+.111*Sat(Food.Size())+.065*std::sin(.8*A);
            if(F.Sip>0.)Speed=.45;
            if(F.Alarm>.055)
            {
                // The leading edge opens away from the jack. Neighbours
                // turn a beat later, then pack into the inner shallows.
                const auto Flee=Gap.Unit()+Gap.Unit().Side()*(I%2?.73:-.73);
                const auto Shelter=(B.Shelf-F.P).Unit();
                Aim=Aim*(1.-F.Alarm)+Flee*(Threat*1.9)+WaveFront*(.95*Relay)+Shelter*(F.Alarm*.93);
                Speed+=F.Alarm*.92;
            }
            Aim=Aim+Avoid*4.8+Space*2.6+(B.Home-F.P)*Sat(((F.P-B.Home).Size()-3.)*.84);
            const double Z=-.329+.073*std::sin(A*.44)+.073*F.Alarm+(F.Sip>0.?.085:0.);
            Move(F,Aim,Speed,Z,Stream,Chart,Wave,Now);
        }
        // Resolve residual near misses after steering. Keep the jack on
        // its committed line and the two small bodies equally responsible
        // for crowding. Never push a fish into a sloping facet to do it.
        const auto& Hunter=B.Fish[School];
        const auto Spine=Axis(Hunter.Yaw);
        auto Shift=[&Chart](FBody& F,FPoint Delta)
        {
            if(Room(Chart,F.P+Delta)>std::max(.39,.073-F.Z))F.P=F.P+Delta;
        };
        for(int I=0;I<School;++I)
        {
            auto& F=B.Fish[I];
            for(int J=0;J<I;++J)
            {
                auto& G=B.Fish[J];
                const auto D=F.P-G.P;
                if(D.Sq()>=.0169)continue;
                const auto Delta=D.Unit()*(.5*(.13-D.Size()));
                Shift(F,Delta);Shift(G,Delta*(-1.));
            }
            const auto Gap=F.P-Hunter.P;
            const auto Side=Gap-Spine*std::clamp(Spine.Dot(Gap),-.18,.18);
            if(Side.Sq()<.0289)Shift(F,Side.Unit()*(.17-Side.Size()));
        }
    }
    void Seed(const FPilotChart& Chart)
    {
        // Sand lips picked from Slip + Rocks. The shallower leg is cover:
        // the silversides can cross it, the jack needs room for its fins.
        static constexpr FPoint Beds[Sites][2]={
            {{-14.,-10.1},{-14.4,-9.5}},{{-2.7,-8.7},{-1.6,-6.2}},
            {{19.4,-8.9},{18.6,-5.1}},{{40.8,-7.65},{41.3,-4.55}},
            {{-41.8,-12.5},{-42.6,-11.4}},{{74.5,-7.9},{73.4,-4.2}},
            {{-67.,-8.6},{-66.5,-4.1}},{{-.6,-51.2},{1.4,-48.3}}};
        for(int K=0;K<Sites;++K)
        {
            auto& B=Banks[K];B.Home=Beds[K][0];B.Shelf=Beds[K][1];
            for(int I=0;I<=School;++I)
            {
                auto& F=B.Fish[I];F.Jack=I==School;
                const double A=2.39996323*I+.73*K;
                F.P=B.Home+(F.Jack?FPoint{K%2 && K!=3?-2.4:2.4,-1.7}:
                    FPoint{.255*std::cos(A),.153*std::sin(A)}*std::sqrt(I+.25));
                F.Scale=F.Jack?.92+.09*std::sin(13.*K):.94+.111*std::cos(2.13*A);
                F.Yaw=F.Jack?std::atan2(B.Home.Y-F.P.Y,B.Home.X-F.P.X):.64*K+.13*std::sin(A);
                F.V=FPoint{std::cos(F.Yaw),std::sin(F.Yaw)}*(F.Jack?.45:.21);
                F.Z=-std::min(Chart.Depth(F.P.X,F.P.Y)*.51,F.Jack?.53:.312+.058*std::cos(A*2.));
                F.Stroke=.5+.5*std::sin(A*1.6);
            }
        }
        for(int K=0;K<Sites;++K)
        {
            auto& B=Banks[K];B.Before=B.Fish;
            B.Rest=2.+std::fmod(3.9*K,8.);B.Food=B.Home;B.Rations=8;
        }
        Ready=true;
    }
};
}
