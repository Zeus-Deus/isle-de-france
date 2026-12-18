#include "TideGate.h"
#include "Logbook.h"
#include <cassert>
#include <cmath>
#include <cstdio>
int main()
{
    Lemuria::FLogbook Log;assert(!Log.Mount(1,true));assert(Log.Mount(0,true));
    for(int j=0;j<20;++j)Log.Settle(.024,0,0,0);
    assert(Log.Shutter(0));assert(Log.Mount(1,true));
    int Changes=0,Window=0,Short=1200,Long=0;
    for(int i=0;i<7200;++i)
    {
        double t=i/60.;double g=Lemuria::Opening(t);
        assert(std::isfinite(g) && g>=0. && g<=1.);
        assert(std::abs(g-Lemuria::Opening(t+.0166667))<.021);
        if(g>.54)++Window;
        else if(Window)
        {
            ++Changes;
            if(Changes!=1)Short=std::min(Short,Window);
            Long=std::max(Long,Window);Window=0;
        }
    }
    printf("Visible episodes %d; frames at 60Hz: %d..%d\n",Changes,Short,Long);
    assert(Changes>=5 && Changes<12 && Short>152 && Long<460);
    for(int j=0;j<20;++j)Log.Settle(.024,0,0,0);
    for(int j=0;j<3000;++j)
    {
        double g=Lemuria::Opening(j/60.);if(g>.54)continue;
        assert(!Log.Shutter(1,g));assert(Log.Count()==1 && Log.AtCamera());
    }
    Log.Settle(.02,9.,0.,0.);assert(!Log.Shutter(1,1.));
    for(int j=0;j<20;++j)Log.Settle(.024,0,0,0);
    int i=0;while(i<2400 && !Log.Shutter(1,Lemuria::Opening(i/60.)))++i;
    assert(i<1100 && Log.Count()==2 && Log.Spread()==3 && !Log.AtCamera());
    assert(Log.Restore(2) && !Log.Stable() && Log.Spread()==3);
}
