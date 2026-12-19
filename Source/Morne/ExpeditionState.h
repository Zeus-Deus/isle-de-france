#pragma once
#include <algorithm>
#include <cstdint>
#include "DryGarden.h"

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

    void RestoreObservations(int Count)
    {
        Observations=std::clamp(Count,0,2);
        TideCourtReached=false;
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

    EChapter Chapter() const
    {
        if(GardenState()!=EDryGardenState::Closed)return EChapter::DryGarden;
        if(TideCourtReached)return EChapter::TideCourt;
        if(Observations>=2)return EChapter::Launch;
        if(Observations==1)return EChapter::Ridge;
        return EChapter::Shore;
    }

    ECompanionPresence Companion() const
    {
        if(GardenState()!=EDryGardenState::Closed)return ECompanionPresence::Nearby;
        if(TideCourtReached)return ECompanionPresence::Echo;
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
        if(GardenState()!=EDryGardenState::Closed)return Garden.Objective();
        if(TideCourtReached)return "Listen at the far return.";
        if(Observations>=2)return "Find camera 26 on the survey launch.";
        if(Observations==1)return "Follow orange webbing inland to the high station.";
        return "Read the field packet and repeat Ada's waterline photograph.";
    }

    const char* CompanionCue() const
    {
        if(GardenState()!=EDryGardenState::Closed)return "Noemie hears the water change before she trusts the route.";
        if(TideCourtReached)return "The receiver answers with a pattern, not a voice.";
        if(Observations>=2)return "Noemie wants the second bearing checked before the case is opened.";
        if(Observations==1)return "Noemie left the inland route marked, but not explained.";
        return "Noemie asks for the two exposures before the archive closes.";
    }
};
}
