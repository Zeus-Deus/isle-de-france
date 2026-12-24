"""Exercise the player's IntakePose, including a stale camera after handback.

Use the real clocks, sight tests, presses, hands and story. Substitute component
transforms, a clear/blocked scene, a seated pad and an in-memory write counter.
No renderer, controller, relay or save slot is required.
"""
from pathlib import Path
import os
import subprocess
import tempfile

src = Path(__file__).resolve().parents[2] / 'Source/Morne'


def probe():
    intake = (src / 'Intake.cpp').read_text()
    start = intake.index('void FSkiff::IntakePose(')
    stop = intake.index('    if(!Show)', intake.index('W.Field->PersistStory();', start))
    skiff = (src / 'Skiff.cpp').read_text()
    release = skiff[skiff.index('void FSkiff::Suspend()'):skiff.index('bool FSkiff::Readable()')]
    copies = intake[intake.index('bool FSkiff::CopyPose('):intake.index('void FSkiff::DescribeCopy(')]
    aliases = '\n'.join(line for line in intake.splitlines() if '=Lemuria::FProof' in line and 'using ' in line)
    return fixture + 'namespace {\n' + aliases + '\n}\n' + release + copies + intake[start:stop] + '    assert(Before<=Water.Completed());\n}\n' + cases


fixture = r'''
#include "OrenTask.h"
#include "WardDesk.h"
#include "LoadRig.h"
#include "Refuge.h"
#include "WindStand.h"
#include "WindAudio.h"
#include "IntakeAudio.h"
#include "ProofWindow.h"
#include <cassert>
#include <cstdio>
using namespace Lemuria;
using FNight=FWardDesk;
using FSight=FRunSight;
using FTap=FKnock;
using EPlate=FLedger::EPlate;
struct FLeaf; // Engine/Public/Model.h also declares a global leaf.
constexpr int CopyDesk=4;
using int32=int;
struct FVector2D {
    double X,Y;
    FVector2D(double x,double y):X(x),Y(y){}
};
struct FVector {
    double X=0,Y=0,Z=0;
    FVector(double x=0,double y=0,double z=0):X(x),Y(y),Z(z){}
    FVector Quaternion() const {return *this;}
    FVector GetAxisY() const {return FVector(-Y,X,0).GetSafeNormal();}
    FVector operator*(double k) const {return {X*k,Y*k,Z*k};}
    FVector operator-(FVector b) const {return {X-b.X,Y-b.Y,Z-b.Z};}
    double Size() const {return std::hypot(X,Y,Z);}
    FVector GetSafeNormal() const {return *this*(1./Size());}
    static double DotProduct(FVector a,FVector b){return a.X*b.X+a.Y*b.Y+a.Z*b.Z;}
    FVector Vector() const {return *this;}
};
struct FMath {
    static double Abs(double x){return std::abs(x);}
    static double Square(double x){return x*x;}
    static double Cos(double x){return std::cos(x);}
    static double DegreesToRadians(double x){return x*std::acos(-1.)/180.;}
};
struct Component {
    bool bHiddenInGame=false;
    double travel=0.,Intensity=0.,OuterConeAngle=0.;
    bool IsVisible() const {return false;}
    FVector Eyes(int) const {return {};}
    bool AtOven() const {return mounted;}
    bool Listening() const {return listening;}
    bool mounted=false,listening=false;
    FVector GetForwardVector() const {return {};}
    FVector GetComponentLocation() const {return {};}
    Component GetComponentTransform() const {return *this;}
    FVector TransformPosition(FVector v) const {v.X-=100.*FNight::Travel*travel;return v;}
    FVector InverseTransformPosition(FVector v) const {
        auto p=FWeir::Local(v.X*.01,v.Y*.01);return {100*p.X,100*p.Y,v.Z-100*FWeir::Level};
    }
    FVector InverseTransformVectorNoScale(FVector v) const {return v;} // inputs in survey axes
};
using FTransform=Component;
Component Placed(){return {};}
FVector Centimetres(FSight::FPoint p){return {p.X,p.Y,p.Z};}
FVector Location(double x,double y,double z){return {x,y,z};}
#define SCENE_QUERY_STAT(x) 0
constexpr int ECC_Visibility=1;
struct FCollisionQueryParams {FCollisionQueryParams(int,bool,void*){}};
struct Book {
    FExpeditionState state;
    int writes=0;
    FExpeditionState& StoryState(){return state;}
    void PersistStory(){++writes;}
    bool indoors=false;
    void KeepOutside(bool in,bool=false){indoors=in;}
};
struct Pawn {
    Book* Field;
    struct Mix {FWindAudio WindSound;FIntakeAudio Intake;} *Sound=nullptr;
    bool StreamMix=true,Rehearsal=false,blocked=false;
    struct Capture {bool Capturing() const {return false;}} *Recorder=nullptr;
    struct {bool Awake=true;} Remote;
    FVector Eye,View;
    bool InFrame(FVector) const {return true;}
    Pawn* GetWorld(){return this;}
    bool LineTraceTestByChannel(FVector,FVector,int,FCollisionQueryParams) const {return blocked;}
};
struct Room {
    struct {void DisplayRow(bool){}} Freight;
    struct {
        bool ready=false,visible=false,level=true;
        double angle=-1.;
        Component stock;
        FPressRoll paper;
        bool Ready() const {return ready;}
        void Hide(){visible=false;}
        void Draw(double a,const FPressRoll& r){visible=true;angle=a;paper=r;}
        bool Aligned(double a) const {return ready && visible && level && a==angle;}
        bool Legible(const FPressRoll& r) const {return paper.Held(r.To) && paper.Mark==r.Mark;}
        const Component* Target(bool) const {return &stock;}
        FVector Centre() const {return {};}
    } Copies;
    bool AtBench=false,AtWindow=false;
    double LatchGap=-1.,PrintGap=-1.;
    struct {
        bool mounted=false,visible=false;
        FWindRig last{};
        bool Ready() const {return mounted;}
        void Draw(FWindRig rig,const FTransform&){last=rig;visible=true;}
        void Hide(){visible=false;}
    } Drying;
    Component paper,cloth,Workers,*Sheets[3]={&paper,&paper,&paper},*Linen=&cloth;
    bool Visited=false,AtScale=false,Downstairs=false,AtRack=false,OnThread=false;
    int Read=-1,WardHits=0;
    double LastContact=-1.,WardGap=-1.;
    FPortage::FFit LastBearing;
    void Display(bool){}
    void Slide(double t){cloth.travel=t;}
    double Extension() const {return cloth.travel;}
};
struct FSkiff {
    Book book; Pawn W{}; Room room,*Works=&room; Component* Beam=&room.paper;
    FOverhang Shelf; FRefuge Court; FSwimmer Swimmer; FDryGarden DryGardenLogic;
    FKnock Knock; FWardDesk WardDesk; FPortage SpareCarry;
    bool ToBoat=false,ToRail=false,ToReef=false,ToLadder=false,FarSide=false,Inspecting=false,GardenShown=true,Goods=false;
    double LookTime=0.,MaskLift=1.,LiftGauge=0.;
    struct {void Cancel(){} void Suspend(){}} Crew;
    void CheckDepth(bool b){Inspecting=b;}
    bool HasTools() const {return Swimmer.Active && Swimmer.Equipped;}
    FProofBench CopyBench;FProofWindow CopyWindow;
    bool face=false,mark=false;
    void CancelCopy(){CopyWindow.Cancel();CopyBench.Cancel();}
    bool CopyPose(double,bool,bool,double);
    bool OvenWindow(bool& f,bool& m) const {f=face;m=mark;return f || m;}
    FTransform DeskFrame(int) const {return {};}
    double DeskGap() const {return Knock.Reach()==1. || WardDesk.Reach()==1. ||
        CopyBench.Reach()==1. || CopyWindow.Reach()==1.?.015:-1.;}
    void DrawPortage(const FFilterRun&,bool){}
    int ovenFrames=0;
    bool windowShown=false,windowAttended=false;
    void OvenPose(double dt,bool visible,bool attended){
        if(dt>0.)++ovenFrames;
        windowShown=visible;windowAttended=attended;
    }
    FPortage::FFit CarriedGap() const {return {};}
    FPortage::FView PortageView() const {return {};}
    void Suspend(); void Cancel(); void IntakePose(double);
    FSkiff(){
        W.Field=&book;book.state.RestoreSaved(2,true,EDryGardenState::Closed);
        book.state.Shift.Ledger.Enter(); Shelf.Branch={true,false,true,true};
        Court.Inside=true;Court.Support=1.;Swimmer.Active=Swimmer.Equipped=true;
    }
    void aim(double x,double y,double z,FSight::FPoint point){
        auto p=FWeir::World(x,y);Swimmer.X=p.X;Swimmer.Y=p.Y;Swimmer.Z=FWeir::Level+z;
        W.Eye={100*p.X,100*p.Y,100*Swimmer.Z}; W.View={point.X-x,point.Y-y,point.Z-z};
    }
    void frames(int n){for(int i=0;i<n;++i)IntakePose(.05);}
};
'''

cases = r'''
int main(){
    int failures=0;
    auto check=[&](bool ok,const char* what){if(!ok){++failures;std::printf("FAIL: %s\n",what);}};
    for(bool native:{false,true}){
        FSkiff f;auto& state=f.book.state;auto& run=state.Shift;
        f.W.StreamMix=!native;f.W.Remote.Awake=false;
        f.aim(104.7,-5.60,1.94,{105.5,-5.52,1.16});f.frames(920);
        assert(f.room.AtScale && run.Ledger.Meter.Debt() && run.Made() && run.Ledger.Meter.Completed()==4);
        check(run.Ledger.Meter.Seen()==native,"fourth drop requires a witness, not just a camera");
        f.aim(105.4,-4.92,-1.90,FNight::Knot(1.));
        bool open=false,closed=false;
        for(int i=0;i<3200;++i){
            f.frames(1);open|=f.room.OnThread;closed|=open && f.room.Extension()==0.;
        }
        assert(open && closed && run.Sent() && run.Wash.Turns() && run.Wash.Dried()>0.);
        check(state.Ward.Seen()==native,"unattended opening versus native study");
    }
    // Break the look just before impact. A late return can see the pool,
    // but must watch a fresh diversion before testifying.
    {
        FSkiff f;auto& meter=f.book.state.Shift.Ledger.Meter;
        f.aim(104.7,-5.60,1.94,{105.5,-5.52,1.16});f.frames(894);
        assert(meter.Diverting() && meter.Flowing() && !meter.Seen());
        // A new driver may already be awake before the next game tick.
        f.Suspend();f.frames(10);
        check(meter.Debt() && !meter.Seen(),"a replacement driver inherited a partial look");
    }
    for(bool release:{false,true}){
        FSkiff f;auto& meter=f.book.state.Shift.Ledger.Meter;
        f.aim(104.7,-5.60,1.94,{105.5,-5.52,1.16});f.frames(894);
        assert(meter.Diverting() && meter.Flowing() && !meter.Seen());
        f.W.Remote.Awake=false;if(release)f.Suspend();f.frames(1);
        f.W.Remote.Awake=true;f.frames(10);
        check(meter.Debt() && !meter.Seen(),"an interrupted fourth is not evidence");
        f.frames(960);assert(meter.Seen());
        // A prior signature still takes effect without a witness.
        auto& ledger=f.book.state.Shift.Ledger;
        f.aim(105.,FSight::Y(0),1.94,{FSight::X,FSight::Y(0),FSight::Z});
        for(int i=0;i<2;++i){f.frames(30);assert(f.Knock.Begin(ledger,true));f.frames(24);}
        assert(ledger.Offered());
        f.aim(105.,FSight::Y(0),1.94,{105.58,-4.12,1.385});f.frames(8);
        assert(f.Knock.Reading()==EPlate::Public && !f.Knock.Ready(ledger));
        f.W.Remote.Awake=false;if(release)f.Suspend();f.frames(15);
        assert(f.Knock.Roll[0].Selection()==-1.);
        check(!f.Knock.Ready(ledger),"no consent from a resting camera");
        f.W.Remote.Awake=true;f.frames(12);assert(f.Knock.Begin(ledger,true));f.frames(8);
        assert(meter.Pending());f.W.Remote.Awake=false;f.Suspend();
        f.book.writes=0;f.frames(960);
        assert(!meter.Pending() && meter.Count(EShare::Menders)==1 && f.book.writes==1);
    }
    for(bool release:{false,true}){
        FSkiff f;auto& state=f.book.state;auto& wash=state.Shift.Wash;
        wash.Receive(1);wash.Tick(21.,state.Shift.Rind);f.aim(105.4,-4.92,-1.90,FNight::Knot(1.));
        f.W.blocked=true;f.frames(20);assert(!f.room.OnThread && !state.Ward.Seen());
        f.W.blocked=false;f.W.View.Z=0.;f.frames(20);assert(!f.room.OnThread && !state.Ward.Seen());
        f.aim(105.4,-4.92,-1.90,FNight::Knot(1.));f.frames(12);
        assert(f.room.OnThread && !state.Ward.Seen());
        f.W.Remote.Awake=false;if(release)f.Suspend();f.frames(6);
        assert(f.room.OnThread && f.room.AtRack);
        check(!state.Ward.Seen() && !f.book.writes,"no credit during expiry or handback");
        f.W.Remote.Awake=true;f.frames(15);
        check(!state.Ward.Seen() && !f.book.writes,"resume starts a fresh study");
        f.frames(1);assert(state.WardBits()==2 && f.book.writes==1);
        f.W.Remote.Awake=false;f.Suspend();f.frames(20);
        assert(state.WardBits()==2 && f.book.writes==1 && f.WardDesk.Paper.Held(22));
    }
    for(int desk:{0,1,2})for(bool release:{false,true})for(bool hit:{false,true}){
        FSkiff f;auto& state=f.book.state;auto& ledger=state.Shift.Ledger;
        const bool night=desk==2;
        if(night)f.aim(105.42,FNight::Y,-1.90,{FNight::X,FNight::Y,FNight::Z});
        else f.aim(105.,FSight::Y(desk),1.94,{FSight::X,FSight::Y(desk),FSight::Z});
        auto ready=[&](){return night?f.WardDesk.Ready(state.Ward):f.Knock.Ready(ledger);};
        auto reach=[&](){return night?f.WardDesk.Reach():f.Knock.Reach();};
        auto& paper=night?f.WardDesk.Paper:f.Knock.Roll[desk];
        f.W.StreamMix=false;f.W.Remote.Awake=false;f.frames(20);assert(ready());
        f.W.StreamMix=true;f.Suspend();
        f.W.Remote.Awake=false;f.frames(20);
        assert(night?f.WardDesk.Reading():f.room.Read==desk && f.Knock.Reading()!=EPlate::None);
        check(!ready(),"sleeping at a legible desk must not prime a knock");
        f.W.Remote.Awake=true;f.frames(6);check(!ready(),"fresh dwell required at desk");
        f.frames(2);assert(ready());
        assert(night?f.WardDesk.Begin(state.Ward,true):f.Knock.Begin(ledger,true));
        f.frames(7);assert(reach()==1. && !f.book.writes);
        if(hit){f.frames(1);assert(f.book.writes==1 && paper.Feed()>0. && paper.Feed()<1.);}
        f.W.Remote.Awake=false;if(release)f.Suspend();f.frames(1);
        if(hit)assert(paper.Feed()>0. && paper.Feed()<1.);
        else check(reach()>0. && reach()<1.,"withdraw instead of striking on the expired frame");
        f.frames(24);assert(!f.Knock.Busy() && !f.WardDesk.Busy() && !reach());
        check(f.book.writes==int(hit) && f.Knock.Hits()+f.room.WardHits==unsigned(hit),"contact retained exactly once");
        check((night?state.Ward.Spoken():desk?ledger.MetNeri():ledger.MetSenn())==hit,"only seated contact changes story");
        assert(paper.Held(night?state.Ward.Card():ledger.Card(desk!=0)));
    }
    // The dry aisle remains occupied even when the garden is culled. Idle
    // human input can interrupt a study, but not a household delivery.
    for(bool mounted:{false,true}){
        FSkiff f;Pawn::Mix mix;f.W.Sound=&mix;f.room.Drying.mounted=mounted;
        f.Shelf.Branch.Glass=true;f.GardenShown=false;f.W.Remote.Awake=false;
        f.aim(77.09,-14.71,1.94,{74.75,-14.73,1.39});
        auto& run=f.book.state.Shift;int moving=0;
        for(int i=0;i<3200;++i){
            f.frames(1);assert(f.room.Drying.visible==mounted && !f.room.Downstairs);
            if(mounted){
                const auto p=FWindRig::Pose(run.Rind);const auto q=f.room.Drying.last;
                assert(q.Tray.X==p.Tray.X && q.Tray.Z==p.Tray.Z && q.Tell==p.Tell && q.Turn==p.Turn);
                if(q.Tray.X>FWindShift::Window)++moving;
            }
        }
        // The ward really did receive the diverted water. Only that debt,
        // not an unattended observation or an endorsement, is durable.
        assert(run.Rind.Basket.Delivered() && (moving>0)==mounted);
        assert(f.ovenFrames==3200 && f.windowShown && !f.windowAttended && run.Oven.Checks());
        assert(f.book.writes==1 && run.Ledger.Meter.Bits()==1u && !f.book.state.WardBits());
        f.aim(105.4,-4.92,-1.90,FNight::Knot(1.));f.GardenShown=true;f.frames(1);
        assert(!f.room.Drying.visible && f.room.Downstairs && !f.book.state.Ward.Seen());
        assert(!f.windowShown);
    }
    for(bool mounted:{false,true})for(bool staff:{false,true})for(bool struck:{false,true}){
        FSkiff f;auto& state=f.book.state;auto& visit=state.Proof;auto& kit=f.room.Copies;
        f.Shelf.Branch.Glass=true;f.GardenShown=false;kit.ready=mounted;f.room.Workers.mounted=staff;
        f.aim(48.57,-11.78,1.94,FProofBench::Middle(false));f.frames(1);
        if(!mounted || !staff){f.frames(40);assert(!kit.visible && !state.ProofBits() && !f.book.writes);continue;}
        f.W.blocked=true;f.frames(17);f.W.blocked=false;kit.level=false;f.frames(17);kit.level=true;
        f.frames(12);f.Suspend();f.W.Remote.Awake=false;f.frames(50);f.W.Remote.Awake=true;f.frames(12);
        assert(!f.book.writes && !visit.Compared());f.frames(5);
        assert(visit.Compared() && !visit.Right() && f.book.writes==1 && f.room.AtBench);
        f.aim(48.57,-11.78,1.94,FProofBench::Button());f.frames(6);assert(f.CopyBench.Begin(visit,true));
        f.frames(7);assert(f.CopyBench.Reach()==1. && !f.CopyBench.Moving());
        if(struck)f.frames(1);
        f.Suspend();f.W.Remote.Awake=false;f.frames(40);
        assert(!f.CopyBench.Busy() && !f.CopyBench.Moving() && kit.angle==(struck?180.:0.));
        assert((f.room.LatchGap==.015)==struck && !visit.Right() && f.book.writes==1);
        if(!struck)continue;
        f.aim(48.57,-11.78,1.94,FProofBench::Middle(true));f.frames(30);assert(!visit.Right());
        f.W.Remote.Awake=true;f.frames(16);assert(visit.Right() && f.book.writes==2);
        f.aim(97.74,-14.15,1.94,{98.70,-14.,1.58});f.mark=true;f.W.Remote.Awake=false;f.frames(16);
        assert(!visit.Seen() && !f.room.AtBench);f.W.Remote.Awake=true;f.frames(9);
        assert(visit.Seen() && f.book.writes==3);f.mark=false;f.face=true;
        assert(state.Shift.Oven.Ask());f.CopyWindow.Ask(visit);f.room.Workers.listening=true;f.frames(3);
        f.Suspend();f.frames(10);assert(!visit.KnowsDuty() && f.book.writes==3);
        f.frames(240);assert(state.Shift.Oven.Ask());f.CopyWindow.Ask(visit);f.frames(5);
        assert(visit.KnowsDuty() && f.book.writes==4);f.frames(240);
        assert(state.Shift.Oven.Ask());f.CopyWindow.Ask(visit);f.frames(20);f.face=false;
        assert(visit.Confided() && f.book.writes==5);
        f.aim(97.74,-14.92,1.94,{98.342,-14.80,1.385});f.frames(12);
        assert(f.room.AtWindow && f.CopyWindow.Selected()==2 && f.CopyWindow.Begin(visit,true));
        f.frames(7);f.Suspend();f.frames(20);assert(!visit.Sent() && f.book.writes==5);
        assert(f.CopyWindow.Begin(visit,true));f.frames(8);f.Suspend();f.frames(16);
        assert(visit.Sent()==2 && f.room.PrintGap==.015 && f.book.writes==6 && kit.paper.Held(11));
    }
    if(!failures)std::puts("Idle camera, native witness, fresh study, releases, presses, copying and continuing work passed.");
    return failures!=0;
}
'''

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as temp:
        exe = Path(temp) / 'attention'
        subprocess.run([os.environ.get('CXX', 'clang++'), '-std=c++17', '-Wall', '-Wextra',
                        '-Wshadow', '-Werror', '-O2', '-I', src, '-x', 'c++', '-', '-o', exe],
                       input=probe(), text=True, check=True)
        raise SystemExit(subprocess.run([exe]).returncode)
