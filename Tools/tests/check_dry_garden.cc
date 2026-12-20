#include "DryGarden.h"
#include <cassert>
#include <cstring>
#include <iostream>
#include <limits>
#include "PullHand.h"

int main()
{
    Lemuria::FDryGarden g;
    assert(g.State()==Lemuria::EDryGardenState::Closed);
    assert(std::strstr(g.Objective(),"pale") && std::strstr(g.Objective(),"dry way"));

    assert(!g.Begin(Lemuria::EDryGardenHandle(255),.58,.91,true));
    assert(g.Begin(Lemuria::EDryGardenHandle::Bypass,.58,.91,true));
    g.Tick(std::numeric_limits<float>::infinity(),true);
    assert(g.Busy() && !g.Progress());
    g.Tick(1.11f,true);
    assert(g.Busy() && g.State()==Lemuria::EDryGardenState::Closed);
    g.Abort();

    assert(g.Begin(Lemuria::EDryGardenHandle::Bypass,1.0,.9,true));
    assert(g.Busy());
    g.Tick(.45,true);
    assert(g.State()==Lemuria::EDryGardenState::Closed);
    g.Tick(Lemuria::FPullHand::End-.44,true);
    assert(g.State()==Lemuria::EDryGardenState::Trickle);
    assert(g.Flow()>0.4 && g.Flow()<0.8);

    assert(g.Begin(Lemuria::EDryGardenHandle::Bypass,1.0,.9,true));
    g.Tick(Lemuria::FPullHand::End,true);
    assert(g.State()==Lemuria::EDryGardenState::Closed);

    assert(!g.Begin(Lemuria::EDryGardenHandle::Sluice,1.4,.9,true));
    assert(std::strcmp(g.LastRefusal(),"out_of_reach")==0);
    assert(!g.Begin(Lemuria::EDryGardenHandle::Sluice,1.0,.2,true));
    assert(std::strcmp(g.LastRefusal(),"not_facing")==0);
    assert(!g.Begin(Lemuria::EDryGardenHandle::Sluice,1.0,.9,true));
    assert(std::strcmp(g.LastRefusal(),"no_flow")==0);
    assert(!g.Begin(Lemuria::EDryGardenHandle::Bypass,-1.0,.9,true));
    assert(std::strcmp(g.LastRefusal(),"invalid_contact")==0);

    assert(g.Begin(Lemuria::EDryGardenHandle::Bypass,1.0,.9,true));
    g.Tick(Lemuria::FPullHand::End,true);
    assert(g.State()==Lemuria::EDryGardenState::Trickle);
    assert(g.Begin(Lemuria::EDryGardenHandle::Sluice,1.0,.9,true));
    g.Tick(Lemuria::FPullHand::End,true);
    assert(g.State()==Lemuria::EDryGardenState::Drained);
    assert(g.Begin(Lemuria::EDryGardenHandle::Sluice,1.0,.9,true));
    g.Tick(Lemuria::FPullHand::End,true);
    assert(g.State()==Lemuria::EDryGardenState::Salted);
    assert(std::strstr(g.Objective(),"salt")!=nullptr);
    assert(!g.Begin(Lemuria::EDryGardenHandle::Bypass,1.0,.9,true));
    assert(std::strcmp(g.LastRefusal(),"salted")==0);
    assert(!g.Begin(Lemuria::EDryGardenHandle::Sluice,1.0,.9,true));
    assert(std::strcmp(g.LastRefusal(),"salted")==0);

    g.Restore(Lemuria::EDryGardenState::Drained);
    assert(g.State()==Lemuria::EDryGardenState::Drained && g.Flow()>.1);
    g.Abort();
    assert(!g.Busy() && g.State()==Lemuria::EDryGardenState::Drained);
    std::cout<<"Dry Garden reversible handles, refusals and consequences passed.\n";
}
