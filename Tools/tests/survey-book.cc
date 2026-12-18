// Non-rendering contract shared with the Unreal pawn: no gameplay or camera mocks.
#include "Logbook.h"
#include <cassert>
#include <cstdio>
using namespace Lemuria;
int main()
{
    FLogbook B;
    assert(!B.Exposed(0) && !B.Exposed(1) && B.Spread()==0);
    assert(!B.Shutter(0) && !B.Open && !B.AtCamera());
    B.Next();assert(B.Spread()==0);
    B.Read();assert(B.Open && B.Spread()==0);
    B.Next();assert(B.Spread()==1);B.Next();assert(B.Spread()==0);
    assert(!B.Mount(0,true));B.Read();assert(!B.Mount(0,false));
    assert(!B.Mount(1,true));assert(!B.Mount(2,true));
    assert(B.Mount(0,true));assert(!B.Mount(0,true));assert(B.AtCamera());
    assert(!B.Shutter(0));assert(!B.Shutter(1));B.Read();assert(!B.Open && !B.AtCamera());
    assert(B.Mount(0,true));assert(!B.Settle(.8,20.,0.,.0));assert(!B.Shutter(0));
    for(int i=0;i<36;i++)B.Settle(1./60.,2.,.45,.01);
    assert(B.Stable());B.Settle(.05,.4,6.,0.);assert(!B.Stable());
    for(int i=0;i<30;i++)B.Settle(1./60.,2.,.45,.01);
    assert(B.Shutter(0));assert(!B.AtCamera() && B.Exposed(0) && B.Spread()==2);
    assert(!B.Exposed(1) && !B.Shutter(0));B.Read();assert(B.Open && B.Spread()==2);B.Read();
    assert(B.Mount(1,true));for(int i=0;i<40;i++)B.Settle(1./60.,1.,.32,0.);
    assert(!B.Shutter(0));assert(!B.Shutter(1)); // wait for the gap in the silt, not an arbitrary time
    assert(B.Shutter(1,.86));assert(B.Exposed(1) && B.Spread()==3);
    B.ResetHands();assert(!B.Open && B.Exposed(1));
    assert(B.Mount(0,true));for(int i=0;i<40;i++)B.Settle(1./60.,2.,.1,0.);
    assert(B.Shutter(0));assert(B.Spread()==3 && B.Exposed(1));
    for(int n=-1;n<5;n++){
        FLogbook R;const bool ok=R.Restore(n);
        assert(ok==(n>=0 && n<=2));if(!ok)assert(!R.Exposed(0));
        if(ok)assert(R.Count()==n && !R.Open && !R.AtCamera());
    }
    for(int hz:{15,24,30,60,120}){
        FLogbook R;assert(R.Mount(0,true));int frames=0;
        while(!R.Stable() && frames<hz){R.Settle(1./hz,1.,.5,.01);frames++;}
        assert(double(frames)/hz>=.25 && double(frames)/hz<.48);
    }
    printf("Closing, looking, framing, ordered exposures, restore and timing checks passed\n");
}
