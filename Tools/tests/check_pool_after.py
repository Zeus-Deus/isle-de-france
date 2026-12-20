"""Run the actual intake application and readback with in-memory components.
Pass an output .cc path to compile the same probe separately.
"""
from pathlib import Path
import os,subprocess,sys,tempfile

src=Path(__file__).resolve().parents[2]/'Source/Morne'
code=(src/'Intake.cpp').read_text()
def part(start,end):
    a=code.index(start)
    return code[a:code.index(end,a)]

unit=r'''#include "Shares.h"
#include "Weir.h"
#include <cassert>
#include <cstdio>
#include <string_view>
using namespace Lemuria;
using int32=int;using TCHAR=char;
#define TEXT(a) a
struct Pose {double Z,Pitch;};
Pose Placed(double,double,double z=0.,double pitch=0.){return {(FWeir::Level+z)*100.,pitch};}
struct Node {
    Pose pose{};bool bHiddenInGame=true;double value=0.;
    void SetWorldTransform(Pose p){pose=p;}
    Pose GetComponentLocation(){return pose;}
    Pose GetComponentRotation(){return pose;}
    void SetHiddenInGame(bool hide){bHiddenInGame=hide;}
    void SetScalarParameterValue(std::string_view k,float v){assert(k=="Strike");value=v;}
    double K2_GetScalarParameterValue(std::string_view k){return k=="Strike"?value:0.;}
};
struct Sample {
    double height=-1.,strike=-1.;std::string_view jet="absent";
    void SetNumberField(std::string_view k,double v){if(k=="pool_height")height=v;if(k=="pool_ripple")strike=v;}
    void SetStringField(std::string_view k,std::string_view v){assert(k=="recipient");jet=v;}
};
'''+part('constexpr double Mouth[]','const TCHAR* const Tasks[]')+r'''
struct Room {
    Node nodes[13],*Upper=nodes,*Straight=nodes+1,*Turned=nodes+2,*Fork=nodes+3,*Pond=nodes+4;
    Node *Pools[4]={nodes+5,nodes+6,nodes+7,nodes+8},*Ripples[4]={nodes+9,nodes+10,nodes+11,nodes+12};
    bool AtScale=true;
    void apply(const FShares& Water){
'''+part('Fork->SetWorldTransform','Pond->SetScalarParameterValue')+part('const double Y=Mouth[','for(int32 I=0;I<2;++I)')+r'''
    }
    Sample read(const FShares& Water){
        auto* Works=this;Sample Out;
'''+part('if(Works->AtScale)','const auto Position=Works->Workers.Position')+r'''
        return Out;
    }
};
int main(){
    int errors=0;
    auto check=[&](const FShares& s,EShare target){
        Room room;room.apply(s);
        int i=int(target);
        assert(std::abs(room.Pools[i]->pose.Z*.01-FWeir::Level-s.Fluid(target))<1e-6);
        assert(std::abs(room.Ripples[i]->value-s.Stir(target))<1e-6);
        // Separate applied component values from recomputing the ledger.
        room.Pools[i]->pose.Z+=.25;room.Ripples[i]->value+=.001;
        auto out=room.read(s);
        assert(out.jet==(s.Flowing()?Duties[i]:""));
        if(std::abs(out.height-(s.Fluid(target)+.0025))>1e-6 || std::abs(out.strike-(s.Stir(target)+.001))>1e-6){
            std::printf("slot %d time %.3f expected pool %d; got %.6f strike %.6f\n",s.Index(),s.Elapsed(),i,out.height,out.strike);
            ++errors;
        }
        room.AtScale=false;auto away=room.read(s);
        assert(away.height==-1. && away.strike==-1. && away.jet=="absent");
    };
    FShares first;first.Tick(36.,true);check(first,EShare::Menders);
    first.Tick(8.99,true);check(first,EShare::Ward);
    auto cut=first;cut.Tick(.1,false);assert(!cut.Landed() && !cut.Flowing());check(cut,EShare::Menders);
    first.Tick(.01,true);assert(!first.Seen() && first.Landed());check(first,EShare::Ward);
    for(auto choice:{EReceipt::NameBoth,EReceipt::KeepQuiet}){
        FShares s;s.Tick(43.,true);
        for(int i=0;i<120;++i){s.Tick(1./60.,true);s.Watch(1./60.,true,true);}
        assert(s.Seen() && s.Landed());check(s,EShare::Ward);
        assert(s.Endorse(choice));check(s,EShare::Ward);
        s.Tick(1.,true);check(s,EShare::Ward);
        s.Tick(2.,true);check(s,EShare::Kitchen);
        const auto dest=choice==EReceipt::NameBoth?EShare::Menders:EShare::Ward;
        s.Tick(44.99,true);assert(s.Flowing() && s.Pending());check(s,dest);
        s.Tick(.01,true);assert(s.Landed() && !s.Pending());check(s,dest);
        s.Tick(1.,true);assert(s.Stir(dest)>0. && s.Stir(dest)<1.);check(s,dest);
        s.Tick(1.9,true);assert(s.Stir(dest)==0.);check(s,dest);
        s.Tick(1.2,true);assert(s.Flowing());check(s,EShare::Kitchen);
    }
    std::printf("Pool readback mismatches: %d\n",errors);return errors?1:0;
}
'''
if len(sys.argv)==2:
    Path(sys.argv[1]).write_text(unit)
else:
    with tempfile.TemporaryDirectory() as d:
        app=Path(d)/'pool'
        subprocess.run([os.environ.get('CXX','c++'),'-std=c++17','-O2','-Wall','-Wextra','-Wshadow','-Werror',
                        '-I',src,'-x','c++','-','-o',app],input=unit,text=True,check=True)
        subprocess.run([app],check=True)
