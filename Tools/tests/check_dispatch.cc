#include "ExpeditionState.h"
#include <cassert>
#include <cstring>
#include <iostream>

int main()
{
    using namespace Lemuria;
    FExpeditionState A;
    assert(std::strstr(A.Objective(),"sister") && "a stranger should know who Ada is");
#if __has_include("Dispatch.h")
    FExpeditionState B,C;
    assert(std::strcmp(A.Channel().Id,"proof")==0);
    assert(A.Reply(1) && B.Reply(2));
    assert(A.Companion()==ECompanionPresence::Remote);
    assert(!A.Reply(2) && !B.Reply(1));
    assert(!C.Reply(3) && !C.Reply(0));
    assert(std::strstr(A.Message(),"print") && std::strcmp(A.Message(),B.Message()));
    auto Memo=A.Conversations;
    A.Observe(0);B.Observe(0);C.Observe(0);
    assert(std::strcmp(A.Channel().Id,"counterfoil")==0);
    assert(std::strcmp(B.Channel().Id,"waterline")==0);
    assert(std::strcmp(C.Channel().Id,"late")==0);
    assert(A.Reply(2) && B.Reply(1) && C.Reply(1));
    A.Observe(0);assert(!A.Reply(1));
    A.Observe(1);B.Observe(1);C.Observe(1);
    assert(std::strcmp(A.Channel().Id,B.Channel().Id));
    assert(A.Reply(1) && !A.Reply(2));
    A.ReachTideCourt();assert(A.Companion()!=ECompanionPresence::Nearby);
    A.SetGardenState(EDryGardenState::Trickle);assert(A.Companion()!=ECompanionPresence::Nearby);
    A.SetGardenState(EDryGardenState::Salted);assert(std::strcmp(A.Channel().Id,"salt")==0);
    A.RestoreObservations(0);assert(A.Conversations==0);
    assert(A.RestoreConversations(Memo) && std::strstr(A.Message(),"print"));
    assert(!A.RestoreConversations(3) && !A.RestoreConversations(~0u));
    assert(A.Conversations==Memo);
    std::cout<<"Noémie: first contact, disclosure, silence, memory and delayed replies passed.\n";
#else
    return 1;
#endif
}
