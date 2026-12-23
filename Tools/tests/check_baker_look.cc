// Pass SK_Iri.bin. Test eye contact at the window, not a fictional frontal guest.
#include "OvenSight.h"
#include "GlassRow.h"
#include <cassert>
#include <cstdio>
#include <cstring>
using namespace Lemuria;
using S=FWorkSight;
using V=S::V;
using O=FOvenSight;
using Posed=FWorkerPose;

static V Bind[Posed::Count];
static void Read(const char* File)
{
    auto* Input=std::fopen(File,"rb");assert(Input);
    uint32_t H[4];assert(std::fread(H,4,4,Input)==4 && !std::memcmp(H,"WRK1",4) && H[3]==Posed::Count);
    V Rest[Posed::Count];
    for(int I=0;I<Posed::Count;++I)
    {
        char Name[32];int32_t Parent;float Point[3];
        assert(std::fread(Name,1,32,Input)==32 && !std::strncmp(Name,Posed::Bone[I],32));
        assert(std::fread(&Parent,4,1,Input)==1 && Parent==Posed::Parent[I]);
        assert(std::fread(Point,4,3,Input)==3);
        Rest[I]={Point[0],Point[1],Point[2]};
        Bind[I]=Parent<0?Rest[I]:S::Minus(Rest[I],Rest[Parent]);
    }
    std::fclose(Input);
}
static V Apply(const Posed& P,int Bone,V A={})
{
    for(int I=Bone;I>=0;I=Posed::Parent[I])A=S::Add(Bind[I],S::Rotate(P.Turn[I],A));
    return S::Add(P.Root,S::Rotate({0.,0.,P.Yaw},A));
}
static double Miss(const Posed& P,V Target)
{
    double Error=0.;
    for(int I:{59,60})
    {
        const auto Eye=Apply(P,I);
        const V Ray=S::Minus(Apply(P,I,{.1,0.,0.}),Eye),D=S::Minus(Target,Eye);
        const double Cos=O::Dot(Ray,D)/(O::Length(Ray)*O::Length(D));
        assert(std::isfinite(Cos));
        Error=std::max(Error,std::acos(std::clamp(Cos,-1.,1.))*57.29577951308232);
    }
    return Error;
}
static int Trials=0,Invites=0,Lost=0,Short=0;
static double Minimum=99.,Biggest=0.,WorstJob=0.;
static void Window(V Guest,int Rate,bool Leave=false)
{
    assert(FGlassRow::Free(Guest.X,Guest.Y,Guest.Z));
    const double Dt=1./Rate;
    FOvenTurn Cook;FBakerLook G;Posed Before;
    int Best=0,Run=0,Turns=0;
    for(int I=-3*Rate;I<=7*Rate;++I)
    {
        // The visible face is the one from the last draw, possibly turned aside.
        if(I==0)
        {
            ++Trials;
            const V Eyes=S::Scale(S::Add(Apply(Before,59),Apply(Before,60)),.5);
            if(!O::Address(Guest,S::Minus(Eyes,Guest),Eyes))return;
            assert(!O::Address(Guest,S::Minus(Before.Prop[0].At,Guest),Eyes));
            assert(Cook.Ask());++Invites;
        }
        const double T=Cook.Phase()*FIriTask::Duration;
        Posed P;FIriTask::Sample(Cook.Phase(),I*Dt+3.,P);const auto Raw=P;
        const V Focus=FBakerLook::Focus(Cook.Phase(),P);
        S::FCues C;C.Near=O::Near(Guest) && !(Leave && I*Dt>.32);
        S::Guest(C,P,Bind,Guest);C.Track=true;C.Job=S::Relative(P,Bind,Focus);
        G.Tick(Cook,Dt,C,P);
        assert(!G.Attending() || (C.Near && !FIriTask::Occupied(Cook.Phase())));
        for(int J=0;J<53;++J)if(J!=13 && J!=18)assert(O::Length(S::Minus(P.Turn[J],Raw.Turn[J]))==0.);
        for(int J:{13,18,59,60})if(I>-3*Rate)
        {
            const double Speed=O::Length(S::Minus(P.Turn[J],Before.Turn[J]))/Dt;
            assert(Speed<(J<59?134.:358.));
        }
        const double Twist=std::abs(P.Turn[13].Z+P.Turn[18].Z);
        Biggest=std::max(Biggest,Twist);
        assert(Twist<65. && std::abs(P.Turn[59].Z)<23. && std::abs(P.Turn[60].Z)<23.);
        if(I>=0 && I*Dt<FOvenTurn::Greeting && G.Attending())
        {
            ++Turns;
            Run=Miss(P,Guest)<7.?Run+1:0;Best=std::max(Best,Run);
        }
        else Run=0;
        if(T>=FIriTask::ReadStart && T<=FIriTask::ReadEnd)WorstJob=std::max(WorstJob,Miss(P,Focus));
        Before=P;Cook.Advance(Dt);
    }
    if(Leave)return;
    if(!Turns)++Lost;
    if(Best*Dt<.24)++Short;
    Minimum=std::min(Minimum,Best*Dt);
}
int main(int argc,char** argv)
{
    assert(argc==2);Read(argv[1]);
    for(int Rate:{15,37,60,101})
    {
        for(double X:{97.24,97.42,97.62,97.74,97.92,98.,98.04,98.06})
        for(double Y:{-14.86,-14.55,-14.40,-14.35,-14.25,-14.20,-14.15,-14.,-13.93,-13.85,-13.8,-13.75,-13.68,-13.36})
        for(double Z:{1.87,1.94,2.01})Window({X,Y,Z},Rate);
        Window({97.74,-14.,1.94},Rate,true);
    }
    std::printf("%d poses, %d invitations, %d unanswered, %d short. Shortest %.3f s; neck %.3f, work miss %.3f deg\n",
                Trials,Invites,Lost,Short,Minimum,Biggest,WorstJob);std::fflush(stdout);
    assert(Invites>=1156 && !Lost && !Short && WorstJob<1.);
}
