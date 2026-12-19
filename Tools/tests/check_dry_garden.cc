#include "DryGarden.h"
#include <cassert>
#include <cstring>
#include <iostream>

int main()
{
    Lemuria::FDryGarden g;
    assert(g.State()==Lemuria::EDryGardenState::Closed);
    assert(std::strcmp(g.Objective(),"Find the dry branch beyond the return.")==0);

    assert(g.Begin(Lemuria::EDryGardenHandle::Bypass,1.0,.9,true));
    assert(g.Busy());
    g.Tick(.45);
    assert(g.State()==Lemuria::EDryGardenState::Closed);
    g.Tick(.65);
    assert(g.State()==Lemuria::EDryGardenState::Trickle);
    assert(g.Flow()>0.4 && g.Flow()<0.8);

    assert(g.Begin(Lemuria::EDryGardenHandle::Bypass,1.0,.9,true));
    g.Tick(1.2);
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
    g.Tick(1.1);
    assert(g.State()==Lemuria::EDryGardenState::Trickle);
    assert(g.Begin(Lemuria::EDryGardenHandle::Sluice,1.0,.9,true));
    g.Tick(1.1);
    assert(g.State()==Lemuria::EDryGardenState::Drained);
    assert(g.Begin(Lemuria::EDryGardenHandle::Sluice,1.0,.9,true));
    g.Tick(1.1);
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
