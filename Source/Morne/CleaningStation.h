#pragma once
#include <algorithm>
#include <cmath>

namespace Lemuria
{
// In anchorage metres like the other steering goals. Only the resolved
// public sighting belongs in world space. No camera or visibility input.
template<class Point,class Sighting>
struct TCleaningStation
{
    enum class EPhase { Open, Invite, Inspect, Part };
    // Stroke: [0,1) oscillation cycles. Effort: [0,1] fin amplitude control.
    Sighting Cleaner{};
    double Effort=0.;
    EPhase Phase=EPhase::Open;
    int Client=-1;
    double Age=0.;
    static constexpr Point Berth{2.43,7.44,-3.68};

private:
    Point Position=Berth+Point{.16,-.33,.012},Velocity{},Launch{};
    bool Peeling=false;
    static constexpr double PeelTime=.54;
    double PeelAge=0.;
    static constexpr double Degrees=57.29577951308232;
    double Rest=1.5,Still=0.,Duration=0.;
    static double Ease(double U)
    {
        U=std::clamp(U,0.,1.);
        return U*U*(3.-2.*U);
    }
    void Change(EPhase Next)
    {
        Peeling=Phase==EPhase::Inspect && Next==EPhase::Part;
        Launch=Position;
        Phase=Next;
        Age=Still=PeelAge=0.;
    }

public:
    // Only the two residents of this crown can answer. A passing hull,
    // other occupied water or a close swimmer can interrupt either animal.
    template<class Tracks>
    void Decide(double Dt,double Time,const Tracks& Fish,int North,Point Eye,Point SwimSpeed,bool Wet,Point Boat,Point Wake)
    {
        Age+=Dt;
        const Point Hull=Boat-Berth;
        // Anticipate a kick through the site, but leave a motionless
        // observer room to watch without repeatedly flushing the pair.
        const Point Ahead=Eye+SwimSpeed*.45;
        const bool Intrusion=Wet && ((Eye-Berth).Sq()<1.36*1.36 || (Ahead-Berth).Sq()<1.36*1.36 ||
                                    (Eye-Position).Sq()<1.19*1.19);
        const bool Alarm=Intrusion ||
            (Hull.X*Hull.X+Hull.Y*Hull.Y<4.8*4.8 && Wake.Sq()>.25);
        if (Phase==EPhase::Part)
        {
            // Back clear of the fins first, then let both animals steer.
            // A swimmer can arrive partway through a quiet departure; speed
            // up the remaining stroke without jumping ahead on its curve.
            if (Peeling) PeelAge+=Dt*(Intrusion ? PeelTime/.20 : 1.);
            if (Age>1.16)
            {
                Change(EPhase::Open);
                Client=-1;
                Rest=7.+3.*std::sin(.23*Time);
            }
            return;
        }
        if (Phase==EPhase::Open)
        {
            Rest=Alarm ? 3. : Rest-Dt;
            if (Rest>0.) return;
            for (int I=North;I<North+2;++I)
            {
                const Point D=Fish[I].P-Berth;
                if (D.X<-.06 || D.Sq()>.82*.82 || Fish[I].V.X>.19) continue;
                Client=I;
                Change(EPhase::Invite);
                break;
            }
            return;
        }
        const auto& T=Fish[Client];
        const double Gap=(T.P-Berth).Sq();
        if (Alarm || (Wet && (Eye-T.P).Sq()<1.29*1.29) ||
            (Fish[North+(Client==North)].P-Berth).Sq()<.45*.45)
        {
            Change(EPhase::Part);
            return;
        }
        if (Phase==EPhase::Invite)
        {
            Still=(Gap<.012*.012 && T.V.Sq()<.035*.035) ? Still+Dt : 0.;
            if (Still>.43 && Age>2.1 && (Position-Berth).Sq()<.35*.35 && Position.Y<Berth.Y-.16)
            {
                Duration=4.3+.49*std::sin(.79*Time);
                Change(EPhase::Inspect);
            }
            else if (Age>5.) Change(EPhase::Part);
        }
        else if (Age>Duration || Gap>.056*.056) Change(EPhase::Part);
    }

    // Keep the grazing goal advancing underneath this short diversion. On
    // release the original pursuit term brings the same animal back in.
    Point Steer(Point P,Point Free) const
    {
        if (Phase==EPhase::Part)
        {
            const double Mix=Ease((Age-.38)/.70);
            return Free*Mix+Point{-.29,.06,.02}*((1.-Mix)*Ease(Age/.43));
        }
        const Point Gap=Berth-P;
        const double Mix=Phase==EPhase::Invite ? Ease(Age/.48) : 1.;
        return Free*(1.-Mix)+Gap*(Mix*std::min(2.35,.395/std::sqrt(.0001+Gap.Sq())));
    }
    bool HoldingPair() const
    {
        return Client>=0 && (Phase!=EPhase::Part || (Peeling && PeelAge<PeelTime));
    }
    double Present() const
    {
        if (Phase==EPhase::Invite) return Ease((Age-.56)/1.07);
        if (Peeling) return 1.-Ease((PeelAge-.34)/.32);
        return Phase==EPhase::Inspect ? 1. : 0.;
    }

    // Transform a point on SM_Shoal1 from fractions of body length.
    static Point Shoulder(const Sighting& A,double T)
    {
        // Above the pectoral sweep, forward of the bending segment. Leave
        // a film of water even at the bottom of each short inspection dip.
        const double Dip=.5+.5*std::cos(10.6*T+.73*std::sin(5.*T));
        Point Q{.155+.053*std::cos(2.72*T),.075+.024*Dip*Dip,.074+.020*std::sin(4.5*T)};
        for (double Angle : {-A.Roll/Degrees,-A.Pitch/Degrees,A.Yaw/Degrees})
        {
            const double C=std::cos(Angle),D=std::sin(Angle);
            Q={Q.Y*C-Q.Z*D,Q.Y*D+Q.Z*C,Q.X};
        }
        return Q*(.17*A.Scale);
    }

    // The wrasse keeps its own territory. Couple the *snout*, never the
    // pivot, only for the final few centimetres and let go tail first.
    template<class School,class SteerAway,class Resolve>
    void Swim(double Dt,double Time,const School& Fish,Point Avoid,const SteerAway& Escape,const Resolve& Clear)
    {
        const Point Old=Position;
        const bool Invite=Phase==EPhase::Invite,Inspect=Phase==EPhase::Inspect;
        const bool Paired=!Invite && HoldingPair();
        const double Signal=Invite ? Ease(Age/.38)*(1.-Ease((Age-1.42)/.68)) : 0.;
        const double Rock=std::sin(8.82*Age+.38*std::sin(3.2*Age));
        const Point Wait=Berth+Point{.055+.133*std::cos(1.47*Time),-.345+.096*std::sin(1.47*Time),
                                     .031*std::sin(2.73*Time)};
        const Point Display=Berth+Point{.09+.025*std::sin(4.1*Age),-.216,.015+.048*Signal*Rock};
        if (!Paired)
        {
            const Point Goal=Invite ? Display : Wait;
            const Point Wish=(Goal-Position)*(Invite ? 4.7 : 3.2)+Avoid;
            const double Limit=Avoid.Sq()>.01 ? 1.54 : .45;
            const Point Desired=Wish*std::min(1.,Limit/std::sqrt(Wish.Sq()+.00001));
            Velocity=Velocity+(Escape(Desired)-Velocity)*(1.-std::exp(-Dt*14.));
            Position=Position+Velocity*Dt;
        }
        const double Course=Degrees*std::atan2(Velocity.Y,Velocity.X);
        const double Speed=std::sqrt(Velocity.Sq());
        const double Aim=Inspect ? 122.+11.*std::sin(3.2*Age) : Invite ? 116.+Signal*9.*Rock :
            Paired ? 122.-101.*Ease((Age-.21)/.39) : Speed>.024 ? Course : Cleaner.Yaw;
        const double Lift=Inspect ? 4.+Ease(Age/.74)*(-34.+12.*std::cos(3.*Age+1.6)) :
            Invite ? 7.-30.*Signal*Rock :
            std::clamp(Degrees*std::atan2(Velocity.Z,Speed+.05),-27.,27.);
        const double Twist=std::clamp(10.*std::remainder(Aim-Cleaner.Yaw,360.),-412.,412.);
        // First back away on the inspection bearing. Rotating the head at
        // zero clearance sweeps the mouth back through the pectoral fan.
        if (!Peeling || Age>.14)
        {
            Cleaner.Yaw+=Dt*Twist;
            Cleaner.Pitch+=(Lift-Cleaner.Pitch)*(1.-std::exp(-18.*Dt));
        }
        Cleaner.Roll+=(std::clamp(.065*Twist,-22.,22.)-Cleaner.Roll)*(1.-std::exp(-10.*Dt));
        if (Paired)
        {
            const auto& A=Fish[Client];
            const double Pitch=Cleaner.Pitch/Degrees,Yaw=Cleaner.Yaw/Degrees;
            const Point Nose{std::cos(Pitch)*std::cos(Yaw),std::cos(Pitch)*std::sin(Yaw),std::sin(Pitch)};
            const Point Pivot{A.X+422.,A.Y+580.,A.Z};
            const Point Target=Inspect ? Pivot+Shoulder(A,Age)-Nose*.041 : Berth+Point{.114,-.244,.02};
            const double U=Inspect ? .62*Ease(Age/.49)+.38*Ease((Age-.66)/.48) : Ease(PeelAge/PeelTime);
            Position=Launch+(Target-Launch)*U;
        }
        Clear(Position,Paired ? Client : -1);
        if (Paired && Dt>0.) Velocity=(Position-Old)*(1./Dt);
        const double Drive=std::clamp(.23+Speed*1.9+.38*Signal,.23,1.);
        Effort+=(Drive-Effort)*(1.-std::exp(-8.*Dt));
        Cleaner.Stroke=std::fmod(Cleaner.Stroke+Dt*(1.85+2.9*Effort),1.);
        Cleaner.X=Position.X-422.; Cleaner.Y=Position.Y-580.; Cleaner.Z=Position.Z;
        Cleaner.Scale=1.; Cleaner.Kind=3;
    }
    Point Location() const { return Position; }
    Point Drift() const { return Velocity; }
};
}
