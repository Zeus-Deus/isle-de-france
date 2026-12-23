"""One accepted cylinder transfer outlasts the stream's idle window.

Use the actual wake expression and crew rather than assuming a second
look command. Cancelling control must still suspend the loaded hands.
"""
from pathlib import Path
import os, re, subprocess, tempfile

root=Path(__file__).resolve().parents[2]
src=root/'Source/Morne'
relay=(src/'SurveyRelay.cpp').read_text()
boat=(src/'Skiff.h').read_text()
start=re.search(r'virtual FEvent Act\([^{}]+\{\s*(WakeUntil=[^;]+;)',relay)[1]
clear=re.search(r'virtual void Cancel\(\) override\s*\{[^{}]*?(WakeUntil=[^;]+;)',relay)[1]
assert 'W.Launch->Suspend();' in relay
awake=relay[relay.index('Result.Awake='):].split(';',1)[0]+';'
query=re.search(r'bool Fitting\(\) const \{[^{}]*\}',boat)
probe=r'''
#include "Crew.h"
#include <cassert>
#include <fstream>
#include <vector>
#include <cstdio>
using namespace Lemuria;
struct FPlatformTime {inline static double Clock;static double Seconds(){return Clock;}};
struct Launch {
    FCrew Crew;
    '''+(query[0] if query else '')+r'''
};
struct Control {
    double WakeUntil=0.;
    struct {bool Touring=false;struct Launch* Launch=nullptr;} W;
    bool Direction=false,Turning=false,Approaching=false;
    void Input(){'''+start+r'''}
    void Release(){'''+clear+r''' W.Launch->Crew.Suspend();}
    bool Wake(bool Native=false){struct {bool Awake;} Result;'''+awake+r'''return Result.Awake;}
};
int main(int argc,char** argv){
    assert(argc==4);
    std::ifstream Bed(argv[1],std::ios::binary),Sea(argv[2],std::ios::binary),Rock(argv[3],std::ios::binary);
    std::vector<unsigned char> bed((std::istreambuf_iterator<char>(Bed)),{}),cap((std::istreambuf_iterator<char>(Sea)),{}),stone((std::istreambuf_iterator<char>(Rock)),{});
    FPilotChart C;FFetch Waves;assert(C.Bind(bed.data(),bed.size())&&Waves.Bind(cap.data(),cap.size())&&C.BindRocks(stone.data(),stone.size()));
    for(int Rate:{15,24,37,60,101})for(int Stop:{0,1,7,9})for(bool Return:{false,true}){
        Launch L;Control R;R.W.Launch=&L;
        auto& P=L.Crew;auto& K=P.Kit;auto& Now=FPlatformTime::Clock;Now=120.;
        P.State=FCrew::EState::Deck;P.Hull.Rider=1.;P.Z=16.5;
        if(Return)K.Time=K.Aim=FOutfit::Length;
        const auto Point=K.Action().Waist;P.X=Point.X+8.;P.Y=Point.Y;
        const double Dt=1./Rate;
        auto tick=[&](){Now+=Dt;P.Tick(C,Waves,Now,Dt,0.,0.,R.Wake());};
        assert(!R.Wake());R.Input();assert(R.Wake() && P.Dress());
        for(int i=0;i<Rate*Stop;++i)tick();
        if(Stop){
            assert(K.Busy());R.Release();double Time=K.Time;
            for(int i=0;i<Rate*12;++i){tick();assert(!R.Wake() && K.Time==Time);}
            R.Input();
        }
        for(int i=0;i<Rate*12;++i)tick();
        assert(!K.Busy() && "stream froze the cylinder transfer before the strap settled");
        assert(K.Stowed()==Return && K.Worn()!=Return && !R.Wake());
        R.Input();Now+=8.05;assert(!R.Wake() && R.Wake(true));
        R.W.Launch=nullptr;assert(!R.Wake());
    }
    std::puts("40 transfers: no extra input, early/late handback, resumption and prompt idle.");
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/'fit'
    subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-Wall','-Wextra','-Wshadow','-Werror','-O2','-I',src,'-x','c++','-','-o',exe],input=probe,text=True,check=True)
    subprocess.run([exe,*(root/'Content/Field'/n for n in ('Slip.hgt','Cap.hgt','Rocks.hgt'))],check=True)
