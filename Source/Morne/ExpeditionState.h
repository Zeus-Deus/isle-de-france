#pragma once
#include <algorithm>
#include <cstdint>
#include "DryGarden.h"
#include "Dispatch.h"
#include "FieldMargin.h"
#include "FilterRun.h"
#define LEMURIA_WORKING_SHIFT 1

namespace Lemuria
{
// Story state owns durable investigation and consequence context. Camera,
// pose, held input and streaming state remain transient and are never saved.
enum class EChapter : uint8_t
{
    Shore,
    Ridge,
    Launch,
    TideCourt,
    DryGarden,
    Lemuria
};

enum class ECompanionPresence : uint8_t
{
    Packet,
    Remote,
    Echo,
    Nearby
};

struct FExpeditionState
{
    int Observations=0;
    bool TideCourtReached=false;
    FDryGarden Garden;
    uint32_t Conversations=0;
    FFieldMargin Margin;
    FFilterRun Shift;
    // Keep the actual pair of words sent on shore. A later decision in
    // the works must never silently change the message Noemie received.
    uint32_t Dispatch=0;
    bool Told() const {return Dispatch!=0;}
    bool Reportable() const {return Shift.Ledger.MetSenn() || Shift.Ledger.MetNeri();}
    uint32_t CityBits() const {return Shift.Ledger.Bits()|(Dispatch<<11);}
    bool RestoreCity(uint32_t Value)
    {
        FLedger Visit;
        const auto SentCode=Value>>11;
        if(!TideCourtReached || !Value || !Visit.Restore(Value&2047u) || !Visit.Here() || SentCode>6u)return false;
        if(SentCode && !Visit.MetSenn() && !Visit.MetNeri())return false;
        if(SentCode>2u && unsigned(Visit.Meter.LastReceipt())!=(SentCode-1u)/2u)return false;
        // The signed obligation carries into a fresh shift, never an old
        // load in transit. Restore only after the whole entry is valid.
        Shift={};Shift.Ledger=Visit;Dispatch=SentCode;
        return true;
    }
    bool Report(int Choice)
    {
        if(!Reportable() || Told() || (Choice!=1 && Choice!=2))return false;
        Dispatch=uint32_t(Choice)+2u*unsigned(Shift.Ledger.Meter.LastReceipt());
        return true;
    }

    void RestoreObservations(int Count)
    {
        Observations=std::clamp(Count,0,2);
        TideCourtReached=false;
        Conversations=0;
        Margin={};Shift={};Dispatch=0;
        Garden.Restore(EDryGardenState::Closed);
    }

    void RestoreSaved(int Count,bool Reached,EDryGardenState GardenState)
    {
        Observations=std::clamp(Count,0,2);
        TideCourtReached=Reached;
        Garden.Restore(GardenState);
    }

    void Observe(int Station)
    {
        if(Station>=0 && Station<=1)Observations=std::max(Observations,Station+1);
    }

    void ReachTideCourt() { TideCourtReached=true; }
    void SetGardenState(EDryGardenState State) { Garden.Restore(State); }
    EDryGardenState GardenState() const { return Garden.State(); }

    bool RestoreConversations(uint32_t Bits)
    {
        if(Bits>>(ReplySlots*2))return false;
        for(int I=0;I<ReplySlots;++I)
            if(Answer(Bits,I)==3)return false;
        Conversations=Bits;
        return true;
    }
    int ChannelIndex(bool Aside=false) const
    {
        if(Aside && Margin.Bits())return Margin.Card();
        if(Reportable())return 14+(Told()?int((Dispatch-1u)/2u):int(Shift.Ledger.Meter.LastReceipt()));
        if(GardenState()==EDryGardenState::Salted)return 9;
        if(GardenState()==EDryGardenState::Drained)return 8;
        if(GardenState()==EDryGardenState::Trickle)return 7;
        if(TideCourtReached)return 6;
        const int Opening=Answer(Conversations,0);
        if(Observations>=2)return Opening==1 && Answer(Conversations,1)==2?4:5;
        if(Observations==1)return Opening==1?1:Opening==2?2:3;
        return 0;
    }
    const FDispatch& Channel(bool Aside=false) const {return Dispatches[ChannelIndex(Aside)];}
    int Sent(bool Aside=false) const
    {
        if(Aside)return Margin.Sent();
        if(Reportable())return Told()?1+int((Dispatch-1u)%2u):0;
        return Answer(Conversations,Channel().Slot);
    }
    const char* Message(bool Aside=false) const
    {
        const auto& Call=Channel(Aside);
        return Sent(Aside)==1?Call.AnswerA:Sent(Aside)==2?Call.AnswerB:Call.Incoming;
    }
    bool Reply(int Choice,bool Aside=false)
    {
        if(Aside)return Margin.Reply(Choice);
        if(Reportable())return Report(Choice);
        if(Sent() || (Choice!=1 && Choice!=2))return false;
        Conversations|=uint32_t(Choice)<<(2*Channel().Slot);
        return true;
    }

    EChapter Chapter() const
    {
        if(Shift.Ledger.Here())return EChapter::Lemuria;
        if(GardenState()!=EDryGardenState::Closed)return EChapter::DryGarden;
        if(TideCourtReached)return EChapter::TideCourt;
        if(Observations>=2)return EChapter::Launch;
        if(Observations==1)return EChapter::Ridge;
        return EChapter::Shore;
    }

    ECompanionPresence Companion() const
    {
        if(TideCourtReached)return ECompanionPresence::Echo;
        if(Conversations || Margin.Bits())return ECompanionPresence::Remote;
        return ECompanionPresence::Packet;
    }

    const char* ChapterName() const
    {
        switch(Chapter())
        {
        case EChapter::Shore:return "shore";
        case EChapter::Ridge:return "ridge";
        case EChapter::Launch:return "launch";
        case EChapter::TideCourt:return "tide_court";
        case EChapter::DryGarden:return "dry_garden";
        case EChapter::Lemuria:return "lemuria";
        }
        return "shore";
    }

    const char* CompanionName() const
    {
        switch(Companion())
        {
        case ECompanionPresence::Packet:return "noemie_packet";
        case ECompanionPresence::Remote:return "noemie_remote";
        case ECompanionPresence::Echo:return "receiver_echo";
        case ECompanionPresence::Nearby:return "noemie_nearby";
        }
        return "noemie_packet";
    }

    const char* Objective() const
    {
        if(Reportable())return Told()?Message():"Call Noemie from shore. Decide what to tell her.";
        if(Shift.Ledger.Here())return "Someone repaired Ada's machine. Two plates face the towpath.";
        if(GardenState()!=EDryGardenState::Closed)return Garden.Objective();
        if(TideCourtReached)return "Listen at the far return.";
        if(Observations>=2)return "Find camera 26 on the survey launch.";
        if(Observations==1)return "Follow orange webbing inland to the high station.";
        return "Read the field packet. Repeat your sister Ada's photograph at the orange tripod by the water.";
    }

    const char* CompanionCue() const
    {
        if(Reportable())return Told()?Message():"Noemie can't hear you through the rock. Use the field set back on shore.";
        if(GardenState()!=EDryGardenState::Closed)return "The field set can reach Noemie again on shore.";
        if(TideCourtReached)return "The receiver answers with a pattern, not a voice.";
        if(Conversations)return Sent()?Message():"There is a new message on the field set.";
        if(Observations>=2)return "Noemie wants the second bearing checked before the case is opened.";
        if(Observations==1)return "Noemie left the inland route marked, but not explained.";
        return "Noemie asks for the two exposures before the archive closes.";
    }
};
}
