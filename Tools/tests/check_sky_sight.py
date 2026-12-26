"""Exercise the player's early sky-sight gate with a real swimmer and wave table.

Only tests whether we may consider sky targets, not the subsequent frustum/trace.
"""
from pathlib import Path
import subprocess, tempfile

project=Path(__file__).resolve().parents[2]
source=project/'Source/Morne'
body=(source/'TropicLife.cpp').read_text().split('void FSpur::AddSkySight(')[1].split('{',1)[1]
gate=body.split('for(int32 I=',1)[0]
assert 'return;' in gate and 'SkyLive' in gate
harness=r'''
#include "Swimmer.h"
#include <cassert>
#include <fstream>
#include <iostream>
#include <vector>
using namespace Lemuria;
struct FVector {
    double X,Y,Z;
    FVector operator*(double k) const {return {X*k,Y*k,Z*k};}
};
struct Sea {
    FFetch Wave;
    bool Inside=false;
    bool InCourt() const {return Inside;}
    double SurfaceAt(double x,double y,double time) const {return Wave(x,y,time);}
};
struct EyeView {
    FVector Eye;
    Sea* Launch;
    double Time;
    const EyeView* GetWorld() const {return this;}
    double GetTimeSeconds() const {return Time;}
};
bool visible(const EyeView& W,bool SkyMounted=true,bool SkyLive=true) {
@GATE@
    return true;
}
auto data(const char* name) {
    std::ifstream in(std::string("Content/Field/")+name,std::ios::binary|std::ios::ate);assert(in);
    std::vector<unsigned char> bytes(in.tellg());in.seekg(0);
    in.read(reinterpret_cast<char*>(bytes.data()),bytes.size());assert(in);return bytes;
}
int main() {
    auto cap=data("Cap.hgt"),slip=data("Slip.hgt"),rocks=data("Rocks.hgt");
    Sea sea;FPilotChart chart;
    assert(sea.Wave.Bind(cap.data(),cap.size()) && chart.Bind(slip.data(),slip.size()) && chart.BindRocks(rocks.data(),rocks.size()));
    FSwimmer sw;assert(sw.Enter(21.,-45.,.2,chart.Depth(21.,-45.),false,sea.Wave(21.,-45.,0.)));
    const double dt=1.f/60;int crest=0,trough=0,parallax=0,bad=0;
    for(int frame=1;frame<=6000;++frame) {
        double t=frame*dt;
        sw.Step(chart,sea.Wave,t-dt,dt,0.,0.,frame%120>=95,0.,true);assert(sw.Active);
        if(frame<180)continue;
        // Snorkel.cpp: southward gaze at rest. The mask is ahead of the body.
        double x=sw.X+.0125*.29*std::sin(sw.Stroke),y=sw.Y-.17,z=sw.Z;
        double water=sea.Wave(x,y,t);EyeView view{{100*x,100*y,100*z},&sea,t};
        bool admitted=visible(view),dry=z>water;
        crest+=!dry && z>0.;trough+=dry && z<0.;parallax+=dry!=(z>sea.Wave(sw.X,sw.Y,t));
        bad+=admitted!=dry;
        if(frame==5511) {
            assert(sw.Wet && 0.<z && z<.002 && water>.10);
            assert(!admitted && "a wave above the eye must hide the sky even above datum");
        }
    }
    std::cout<<"crest, trough, offset crossings: "<<crest<<' '<<trough<<' '<<parallax<<std::endl;
    assert(crest && trough && parallax && !bad);
    EyeView high{{0.,0.,24600.},&sea,58.};assert(visible(high));
    assert(!visible(high,false) && !visible(high,true,false));
    sea.Inside=true;assert(!visible(high));
    high.Launch=nullptr;assert(visible(high));high.Eye.Z=-42.;assert(!visible(high));
}
'''.replace('@GATE@',gate.replace('return;','return false;'))
with tempfile.TemporaryDirectory() as work:
    binary=Path(work)/'sky-eye'
    subprocess.run(['clang++','-std=c++17','-Wall','-Wextra','-Wshadow','-Werror','-pedantic','-O2',
                    '-I',source,'-x','c++','-','-o',binary],input=harness,text=True,check=True)
    subprocess.run([binary],cwd=project,check=True)
