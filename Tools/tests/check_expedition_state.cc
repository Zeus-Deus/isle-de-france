#include "ExpeditionState.h"
#include <cassert>
#include <cstring>
#include <iostream>

int main()
{
    Lemuria::FExpeditionState s;
    assert(s.Observations==0);
    assert(s.Chapter()==Lemuria::EChapter::Shore);
    assert(std::strcmp(s.ChapterName(),"shore")==0);
    assert(std::strcmp(s.CompanionName(),"noemie_packet")==0);
    assert(std::strstr(s.Objective(),"packet")!=nullptr);

    s.Observe(0);
    assert(s.Observations==1);
    assert(s.Chapter()==Lemuria::EChapter::Ridge);
    assert(std::strcmp(s.CompanionName(),"noemie_packet")==0);

    s.Observe(1);
    s.Observe(-1);
    s.Observe(4);
    assert(s.Observations==2);
    assert(s.Chapter()==Lemuria::EChapter::Launch);
    assert(std::strstr(s.Objective(),"camera 26")!=nullptr);

    s.ReachTideCourt();
    assert(s.Chapter()==Lemuria::EChapter::TideCourt);
    assert(s.Companion()==Lemuria::ECompanionPresence::Echo);
    assert(std::strcmp(s.CompanionName(),"receiver_echo")==0);
    assert(std::strstr(s.CompanionCue(),"pattern")!=nullptr);

    s.SetGardenState(Lemuria::EDryGardenState::Trickle);
    assert(s.Chapter()==Lemuria::EChapter::DryGarden);
    assert(s.Companion()==Lemuria::ECompanionPresence::Nearby);
    assert(std::strstr(s.Objective(),"waterline")!=nullptr);
    s.RestoreSaved(2,true,Lemuria::EDryGardenState::Drained);
    assert(s.GardenState()==Lemuria::EDryGardenState::Drained);
    assert(s.Chapter()==Lemuria::EChapter::DryGarden);

    s.RestoreObservations(99);
    assert(s.Observations==2 && !s.TideCourtReached);
    s.RestoreObservations(-4);
    assert(s.Observations==0 && s.Chapter()==Lemuria::EChapter::Shore);
    std::cout<<"Expedition chapter, companion cue and bounded restore passed.\n";
}
