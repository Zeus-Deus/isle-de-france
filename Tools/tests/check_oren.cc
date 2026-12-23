// Standalone C++17. Optional argument: absent pose trace file for check_oren.py.
#include "BrakeRun.h"
#include "FilterRun.h"
#include "WorkRig.h"
#if __has_include("OrenTask.h")
#include "OrenTask.h"
#endif
#include <cassert>
#include <fstream>
#include <iomanip>
#include <iostream>

namespace
{
using Run=Lemuria::FBrakeRun;
using Beat=Run::EBeat;
using Pose=Lemuria::FWorkerPose;
using V=Pose::V;

double Distance(V A,V B)
{
    return std::hypot(A.X-B.X,A.Y-B.Y,A.Z-B.Z);
}

double Delta(const Pose& A,const Pose& B)
{
    double D=0.;
    for(int I=0;I<Pose::Count;++I)D=std::max(D,Distance(A.Turn[I],B.Turn[I]));
    return D;
}

Pose Sample(const Run& R,double Clock)
{
    Pose P;
#if __has_include("OrenTask.h")
    // A previous component occupant must not leak its root, tools or joints.
    P.Yaw=-90.;P.Root={7.,9.,8.};
    for(auto& T:P.Turn)T={35.,-50.,22.};
    for(auto& Part:P.Prop)Part={{1.,2.,3.},{4.,5.,6.},true};
    Lemuria::FOrenTask::Sample(R,Clock,P);
#else
    (void)R;(void)Clock; // uninstalled: default WorkRig pose
#endif
    assert(Distance(P.Root,{106.69,2.36,-3.52150})<1.e-9 && P.Yaw==180.);
    for(const auto& Part:P.Prop)assert(!Part.Show && Distance(Part.At,{})==0. && Distance(Part.Turn,{})==0.);
    assert(Distance(P.Turn[0],{})==0.);
    for(const auto& T:P.Turn)assert(Distance(T,{})<80.);
    return P;
}

void Write(std::ofstream& Out,const Pose& P,int Load,double Clock,double T,const Run& R)
{
    if(!Out.is_open())return;
    Out<<Load<<' '<<Clock<<' '<<T<<' '<<int(R.Beat())<<' '<<R.Age()<<' '<<R.Vent();
    auto Put=[&](V A){Out<<' '<<A.X<<' '<<A.Y<<' '<<A.Z;};
    Put(P.Root);Out<<' '<<P.Yaw;
    for(const auto& J:P.Turn)Put(J);
    Out<<'\n';
}

// Exercise the real feeder as well. A dry shift still advances the idle
// clock. A cutoff must not abort an already dispatched load or pose.
void Shift()
{
    Lemuria::FFilterRun ShiftRun;
    auto& Water=ShiftRun.Ledger.Meter;
    const auto& R=ShiftRun.Brake;
    using Garden=Lemuria::EDryGardenState;
    ShiftRun.Tick(48.,Garden::Closed,false);
    assert(R.Free() && ShiftRun.Clock()==48. && !ShiftRun.Made());
    int Stops[3]={};
    bool Supply=true;
    double Cut=0.;
    Pose Last=Sample(R,ShiftRun.Clock());
    for(int I=0;I<120*320;++I)
    {
        const Beat Previous=R.Beat();
        ShiftRun.Tick(1./120.,Garden::Trickle,Supply);
        if(Water.Watch(1./120.,true,true))assert(Water.Endorse(Lemuria::EReceipt::NameBoth));
        Pose P=Sample(R,ShiftRun.Clock());
        assert(Delta(Last,P)<3.4);
        Last=P;
        if(!Cut && R.Beat()==Beat::Lower && R.Down()>.92 && R.Cargo()==2)
        {
            Supply=false;Cut=ShiftRun.Clock();
        }
        if(Previous==Beat::Lower && R.Beat()==Beat::Set)
        {
            assert(R.Cargo()==1 || R.Cargo()==2);
            ++Stops[R.Cargo()];
            assert(P.Turn[53].Y==22. && Distance(P.Turn[18],{2.,10.03,14.88})<1.e-5);
        }
    }
    assert(Cut>0. && Stops[1] && Stops[2] && R.Free() && R.Received()==ShiftRun.Sent());
    std::cout<<"feeder stops single "<<Stops[1]<<" paired "<<Stops[2]<<" cutoff at "<<Cut<<'\n';
}

void Arrival(Run& R,int Load,double& Clock,std::ofstream& Out)
{
    const double Lower=Load==1?6.2:6.85;
    const double Stop=(Load==1?1.88:2.36)+Lower;
    const Pose Rest=Sample(R,Clock);
    assert(R.Free());
    assert(R.Send(Load));
    assert(Delta(Rest,Sample(R,Clock))==0.);
    const Run Launch=R;
    auto At=[&](double T){Run A=Launch;A.Tick(Stop+T);return Sample(A,Clock+Stop+T);};
    const Pose Impact=At(0.),Check=At(3.);
#if __has_include("OrenTask.h")
    for(double T:{-3.,-1.,0.,3.,4.1,5.,12.})
    {
        Run A=Launch;A.Tick(T+Stop);
        assert(Lemuria::FOrenTask::Occupied(A)==(T>=-1. && T<=4.1));
    }
#endif
    assert(Distance(Impact.Turn[18],{2.,10.03,14.88})<1.e-5);
    assert(Distance(Check.Turn[18],{2.,8.85,-17.98})<1.e-5);
    assert(Impact.Turn[53].Y==22. && Impact.Turn[56].Y==22.);
    assert(At(-.15).Turn[53].Y<6. && At(.45).Turn[56].Y<6.);
    for(double T:{-.15,.0,.1,.25})
    {
        Pose P=At(T);
        for(int I=0;I<=52;++I)assert(Distance(P.Turn[I],Impact.Turn[I])<1.e-8);
    }
    for(double T:{2.80,3.,3.23})assert(Delta(At(T),Check)<1.e-8);
    assert(At(4.09).Turn[5].Y< -20.);
    for(double T:{-Lower,0.,.91,3.55,11.82,13.30})assert(Delta(At(T-1.e-6),At(T+1.e-6))<.001);
    double Peak=0.;
    Pose Last=Rest;
    for(int I=0;I<=23000;++I)
    {
        const double Elapsed=I*.001,T=Elapsed-Stop;
        if(I)R.Tick(.001);
        Pose P=Sample(R,Clock+Elapsed);
        Peak=std::max(Peak,Delta(Last,P));
        if(I%100==0)assert(Delta(At(T),P)<1.e-6); // same evaluation after skipping every intervening frame
        if(std::abs(T)<.001)assert(R.Down()>.99999);
        if(T>2.95 && T<3.12)assert(R.Beat()==Beat::Pass && R.Vent()>0. && R.Vent()<1.);
        if((T>=-2.5 && T<=5.2 && I%20==0) || I%500==0)Write(Out,P,Load,Clock+Elapsed,T,R);
        Last=P;
    }
    assert(R.Free() && Peak<.4);
    std::cout<<"load "<<Load<<" received "<<R.Received()<<" max degrees/ms "<<Peak<<'\n';
    Clock+=23.;
}
}

int main(int Argc,char** Argv)
{
    assert(Argc==1 || Argc==2);
    std::ofstream Out;
    if(Argc==2)
    {
        assert(!std::ifstream(Argv[1]).good());Out.open(Argv[1]);assert(Out.good());
        Out<<std::setprecision(16);
        for(int I=0;I<Pose::Count;++I)Out<<Pose::Bone[I]<<' '<<Pose::Parent[I]<<' ';
        Out<<'\n';
    }
    Run R;
    double Clock=0.;
    const Pose Start=Sample(R,Clock);
    for(int I=0;I<128;++I)
    {
        R.Tick(.25);Clock+=.25;
        Pose P=Sample(R,Clock);
        assert(P.Turn[1].Z==Start.Turn[1].Z && Distance(P.Turn[20],Start.Turn[20])<1.);
        Write(Out,P,0,Clock,0.,R);
    }
    assert(Delta(Start,Sample(R,Clock))>.05);
    Arrival(R,1,Clock,Out);Arrival(R,2,Clock,Out);Arrival(R,1,Clock,Out);
    assert(R.Received()==4);
    Shift();
    if(Out.is_open()){Out.close();assert(Out.good());}
    std::cout<<"park, engagement, holds, recovery, persistence PASS\n";
}
