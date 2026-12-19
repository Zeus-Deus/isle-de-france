#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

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

// Pure rules for the first inhabited-space vertical slice. Geometry, hands,
// audio and save ownership stay in the Unreal layer; this class only decides
// which reversible water consequence is legal.
class FDryGarden
{
public:
    bool Begin(EDryGardenHandle Handle,float DistanceM,float FacingDot,bool HandContact)
    {
        if(Busy())return Refuse("busy");
        if(!std::isfinite(DistanceM) || !std::isfinite(FacingDot) || DistanceM<0.f)
            return Refuse("invalid_contact");
        if(DistanceM>1.20f)return Refuse("out_of_reach");
        if(FacingDot<.62f || FacingDot>1.01f)return Refuse("not_facing");
        if(!HandContact)return Refuse("no_contact");
        if(Handle==EDryGardenHandle::Bypass && State_!=EDryGardenState::Closed &&
           State_!=EDryGardenState::Trickle)return Refuse(State_==EDryGardenState::Salted?"salted":"no_bypass");
        if(Handle==EDryGardenHandle::Sluice && State_!=EDryGardenState::Trickle &&
           State_!=EDryGardenState::Drained)return Refuse(State_==EDryGardenState::Salted?"salted":"no_flow");
        Active_=true;Handle_=Handle;Progress_=0.f;Before_=State_;LastRefusal_="";return true;
    }

    void Tick(float Seconds)
    {
        if(!Active_ || !(Seconds>0.f))return;
        Progress_=std::min(1.f,Progress_+Seconds/1.05f);
        if(Progress_>=1.f)
        {
            Active_=false;Progress_=0.f;
            if(Handle_==EDryGardenHandle::Bypass)
                State_=State_==EDryGardenState::Closed?EDryGardenState::Trickle:EDryGardenState::Closed;
            else if(State_==EDryGardenState::Trickle)State_=EDryGardenState::Drained;
            else if(State_==EDryGardenState::Drained)State_=EDryGardenState::Salted;
        }
    }

    void Abort()
    {
        if(Active_)State_=Before_;
        Active_=false;Progress_=0.f;
    }

    void Restore(EDryGardenState State)
    {
        State_=State;Active_=false;Progress_=0.f;LastRefusal_="";
    }

    EDryGardenState State() const {return State_;}
    EDryGardenHandle Handle() const {return Handle_;}
    bool Busy() const {return Active_;}
    float Progress() const {return Progress_;}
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
        case EDryGardenState::Closed:return "Find the dry branch beyond the return.";
        case EDryGardenState::Trickle:return "Follow the first waterline to the lower bed.";
        case EDryGardenState::Drained:return "Choose whether to continue and take the salt.";
        case EDryGardenState::Salted:return "The garden remembers the salt intrusion.";
        }
        return "Find the dry branch beyond the return.";
    }

private:
    bool Refuse(const char* Why){LastRefusal_=Why;return false;}
    EDryGardenState State_=EDryGardenState::Closed,Before_=EDryGardenState::Closed;
    EDryGardenHandle Handle_=EDryGardenHandle::Bypass;
    bool Active_=false;
    float Progress_=0.f;
    const char* LastRefusal_="";
};
}
