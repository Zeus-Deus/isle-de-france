#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#define LEMURIA_RETURNING_RINGS 1
#define LEMURIA_LAUNDRY_HATCH 1

namespace Lemuria
{
// One rope. Neri's receipt at the upper hood starts the trip; the laundry
// does not have the clay until it clears the lower carriage. Survey metres.
class FBrakeRun
{
public:
    enum class EBeat : std::uint8_t { Park, Check, Lower, Set, Pass, Return, Seat };
    static constexpr double Head=1.326,Foot=-2.514,Travel=Head-Foot;
    static constexpr double BedX=106.165,BedY=5.98,RingsY=6.62,Chute=1.075;
    EBeat Beat() const {return Job;}
    bool Free() const {return Job==EBeat::Park;}
    double Age() const {return Time;}
    int Cargo() const {return Stack;}
    std::uint64_t Received() const {return Clean;}
    bool Send(int Count)
    {
        if(!Free() || Count<1 || Count>2)return false;
        Stack=Count;Job=EBeat::Check;Time=0.;return true;
    }
    // At most one load can leave the fork between calls to Send. Return
    // the time after that instant so the lower room can use it exactly.
    double Tick(double Seconds)
    {
        double After=-1.;
        if(!std::isfinite(Seconds))return After;
        while(Seconds>0. && !Free())
        {
            const double Left=Duration()-Time;
            if(Seconds+1.e-9<Left){Time+=Seconds;break;}
            Seconds-=Left;Time=0.;
            if(Job==EBeat::Pass){Clean+=Stack;Stack=0;After=std::max(0.,Seconds);}
            Job=Job==EBeat::Seat?EBeat::Park:EBeat(unsigned(Job)+1);
        }
        return After;
    }
    double Down() const
    {
        switch(Job)
        {
        case EBeat::Lower:return Ease(Time/Duration());
        case EBeat::Set:case EBeat::Pass:return 1.;
        case EBeat::Return:return 1.-Ease((Time-ResetTime)/Ascent);
        default:return 0.;
        }
    }
    double Deck() const {return Head-Travel*Down();}
    double Counter() const {return Foot+Travel*Down();}
    // Opening of the spring shoe. Release it before the rope moves, and
    // wind the lower fork back out of the bay before the empty ascent.
    double Shoe() const
    {
        switch(Job)
        {
        case EBeat::Check:return Ease((Time-Duration()+.64)/.56);
        case EBeat::Lower:return 1.;
        case EBeat::Set:case EBeat::Seat:return 1.-Ease(Time/.57);
        case EBeat::Return:return Ease((Time-ResetTime+.65)/.57);
        default:return 0.;
        }
    }
    double Transfer() const
    {
        if(Job==EBeat::Pass)return Ease(Time/Duration());
        if(Job==EBeat::Return)return 1.-Ease((Time-PullAt)/.83);
        return 0.;
    }
    // Keep hot air inside the drying cabinet. The dogs wait under the
    // hood while the other side takes the sling, then come back empty.
    double Vent() const
    {
        switch(Job)
        {
        case EBeat::Set:return Ease((Time-.16)/.48);
        case EBeat::Pass:return 1.-Ease((Time-1.87)/.44);
        case EBeat::Return:return Ease((Time-.62)/.49)*(1.-Ease((Time-PullAt-.66)/.48));
        default:return 0.;
        }
    }
private:
    static constexpr double PullAt=1.14,ResetTime=2.45,Ascent=5.82;
    static double Ease(double U){U=std::clamp(U,0.,1.);return U*U*(3.-2.*U);}
    double Duration() const
    {
        switch(Job)
        {
        case EBeat::Check:return Stack==2?2.36:1.88;
        case EBeat::Lower:return Stack==2?6.85:6.2;
        case EBeat::Set:return .91;
        case EBeat::Pass:return 2.64;
        case EBeat::Return:return ResetTime+Ascent;
        case EBeat::Seat:return 1.48;
        default:return 0.;
        }
    }
    EBeat Job=EBeat::Park;
    double Time=0.;
    int Stack=0;
    std::uint64_t Clean=0;
};
}
