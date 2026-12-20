#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include "PullHand.h"

namespace Lemuria
{
enum class EDryGardenState : uint8_t
{
    Closed,
    Trickle,
    Drained,
    Salted
};

enum class EDryGardenHandle : uint8_t
{
    Bypass,
    Sluice
};

// Operate the feed in either direction. A second draw on the lower valve
// pulls brine into the beds. The high lane remains walkable in every state.
class FDryGarden
{
public:
    bool Begin(EDryGardenHandle Handle,float DistanceM,float FacingDot,bool HandContact)
    {
        if(Busy())return Refuse("busy");
        if(Handle!=EDryGardenHandle::Bypass && Handle!=EDryGardenHandle::Sluice)return Refuse("invalid_contact");
        if(!std::isfinite(DistanceM) || !std::isfinite(FacingDot) || DistanceM<0.f)
            return Refuse("invalid_contact");
        if(DistanceM>1.20f)return Refuse("out_of_reach");
        if(FacingDot<.62f || FacingDot>1.01f)return Refuse("not_facing");
        if(!HandContact)return Refuse("no_contact");
        if(Handle==EDryGardenHandle::Bypass && State_!=EDryGardenState::Closed &&
           State_!=EDryGardenState::Trickle)return Refuse(State_==EDryGardenState::Salted?"salted":"no_bypass");
        if(Handle==EDryGardenHandle::Sluice && State_!=EDryGardenState::Trickle &&
           State_!=EDryGardenState::Drained)return Refuse(State_==EDryGardenState::Salted?"salted":"no_flow");
        Active_=true;Handle_=Handle;Age_=0.;LastRefusal_="";return true;
    }

    void Tick(double Seconds,bool Seated)
    {
        if(!std::isfinite(Seconds) || !(Seconds>0.))return;
        // The fall precedes the counterweight. The moving assembly has no
        // authority to admit a body until the actual lower rail is clear.
        if(Draining())Drain_=std::min(1.,Drain_+Seconds/3.2);
        if(!Busy())return;
        const double Next=Age_+Seconds;
        if(Next>FPullHand::Wind && Age_<Stop && !Seated)
        {
            Abort();Refuse("lost_contact");return;
        }
        Age_=Next;
        if(Age_<FPullHand::End)return;
        State_=Result();Abort();LastRefusal_="";
    }

    void Abort()
    {
        Active_=false;Age_=0.;
    }

    void Restore(EDryGardenState State)
    {
        State_=State;Abort();Drain_=Draining()?1.:0.;LastRefusal_="";
    }

    EDryGardenState State() const {return State_;}
    EDryGardenHandle Handle() const {return Handle_;}
    bool Busy() const {return Active_;}
    double Age() const {return Age_;}
    double Progress() const {return Age_/FPullHand::End;}
    double Angle(EDryGardenHandle Which) const
    {
        const auto Degrees=[Which](EDryGardenState S)
        {
            if(Which==EDryGardenHandle::Bypass)return S==EDryGardenState::Closed?0.:22.;
            return S==EDryGardenState::Salted?44.:S==EDryGardenState::Drained?22.:0.;
        };
        const double From=Degrees(State_);
        if(!Busy() || Which!=Handle_)return From;
        return From+(Degrees(Result())-From)*Ease((Age_-FPullHand::Wind)/(Stop-FPullHand::Wind));
    }
    // Cancel can precede this frame's pose. Let a released lever come
    // back to the last detent, even when the player is already walking.
    // Never use the returning mesh to infer water state or hand contact.
    double Spindle(EDryGardenHandle Which,double Applied,double Dt) const
    {
        const double Target=Angle(Which);
        if((Busy() && Which==Handle_) || !(Dt>0.))return Target;
        return Applied+std::clamp(Target-Applied,-160.*Dt,160.*Dt);
    }
    double Drawdown() const {return .27*Ease(Drain_/.74);}
    double Lift() const {return 2.49*Ease((Drain_-.18)/.82);}
    bool LowWater() const {return Lift()>=2.30 && Drawdown()>.21;}
    float Flow() const
    {
        switch(State_)
        {
        case EDryGardenState::Trickle:return .62f;
        case EDryGardenState::Drained:return .24f;
        case EDryGardenState::Salted:return .08f;
        default:return 0.f;
        }
    }
    const char* LastRefusal() const {return LastRefusal_;}
    const char* StateName() const
    {
        switch(State_)
        {
        case EDryGardenState::Closed:return "closed";
        case EDryGardenState::Trickle:return "trickle";
        case EDryGardenState::Drained:return "drained";
        case EDryGardenState::Salted:return "salted";
        }
        return "closed";
    }
    const char* Objective() const
    {
        switch(State_)
        {
        case EDryGardenState::Closed:return "The pale grip feeds the beds. There's a dry way around the far end.";
        case EDryGardenState::Trickle:return "Follow the first waterline to the lower bed.";
        case EDryGardenState::Drained:return LowWater()?"The short way is clear. One more turn draws salt into the beds.":"The bars are lifting. Another turn will draw salt into the beds.";
        case EDryGardenState::Salted:return "There is salt on the seedlings. Someone left a count on the far wall.";
        }
        return "Find the dry branch beyond the return.";
    }

private:
    static constexpr double Stop=FPullHand::Unlock-.07;
    static double Ease(double U){U=std::clamp(U,0.,1.);return U*U*(3.-2.*U);}
    bool Draining() const {return State_==EDryGardenState::Drained || State_==EDryGardenState::Salted;}
    EDryGardenState Result() const
    {
        if(Handle_==EDryGardenHandle::Bypass)
            return State_==EDryGardenState::Closed?EDryGardenState::Trickle:EDryGardenState::Closed;
        return State_==EDryGardenState::Trickle?EDryGardenState::Drained:EDryGardenState::Salted;
    }
    bool Refuse(const char* Why){LastRefusal_=Why;return false;}
    EDryGardenState State_=EDryGardenState::Closed;
    EDryGardenHandle Handle_=EDryGardenHandle::Bypass;
    bool Active_=false;
    double Age_=0.,Drain_=0.;
    const char* LastRefusal_="";
};
}
