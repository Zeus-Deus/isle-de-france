// A visitor and the water carrier on the same paving: neither passes through
// the other, neither is ever trapped, and the jar still arrives.
#include "Overhang.h"
#include "PorterTask.h"
#include <cassert>
#include <cstdio>
#include <limits>
using namespace Lemuria;
using Run=FPorterRun;
using Task=FPorterTask;
using Job=Run::EWork;

struct FMeeting
{
    Run Round;FOverhang Map;double X,Y;double Nearest=1.e9,Jar=1.e9;int Refused=0;
    FMeeting(double AtX,double AtY):X(AtX),Y(AtY){}
    void Tick(double H,double U,double V)
    {
        // The visitor moves first, against where the carrier was last drawn.
        const double NX=X+U*H,NY=Y+V*H;
        if(!Map.Crowded(X,Y,NX,NY)){X=NX;Y=NY;}
        else ++Refused;
        Round.Tick(H,Task::InWay(Round,X,Y));
        const auto S=Round.Step();const auto At=Task::Hall({S.X,S.Y,S.Z});
        Map.Passer={At.X,At.Y,true,Task::Reach(Round)};
        Nearest=std::min(Nearest,std::hypot(X-At.X,Y-At.Y));
        FWorkerPose P;Task::Sample(Round,0.,P);
        if(Round.Waiting())Jar=std::min(Jar,std::hypot(X-P.Prop[1].At.X,Y-P.Prop[1].At.Y));
    }
};

int main()
{
    const double H=1./60.;
    // Nobody there: nothing is refused. A bad number never opens the way in.
    FOverhang Empty;assert(!Empty.Crowded(48.,-11.67,48.1,-11.67));

    // Stand on the line at many places. He waits, then goes on when we leave.
    int Waits=0;
    for(double Stand=45.4;Stand<51.4;Stand+=.37)
    {
        FMeeting M(Stand,Run::Lane);double Held=0.;
        for(int I=0;I<60*60;++I){M.Tick(H,0.,0.);Held+=M.Round.Waiting()?H:0.;}
        assert(M.Nearest>.50 && "he walked into a visitor");
        assert(Held>30. && "he never waited");++Waits;
        const bool Side=M.Round.Westbound();
        for(int I=0;I<60*4;++I)M.Tick(H,0.,-.6);
        for(int I=0;I<60*25;++I)M.Tick(H,0.,0.);
        assert(M.Round.Westbound()!=Side && "the jar never arrived");
    }

    // Walk straight at him from in front, behind and the side, at a run.
    double Least=1.e9,Jar=1.e9;int Stopped=0;
    for(double At=14.;At<26.;At+=.9)for(int Way=0;Way<4;++Way)
    {
        const double U=Way==0?1.9:Way==1?-1.9:0.,V=Way==2?1.9:0.;
        FMeeting M(48.,Way==2?-13.4:Way==3?-11.9:Run::Lane);
        M.X=Way==0?44.6:Way==1?54.4:48.;
        for(double T=0.;T<At;T+=H)M.Round.Tick(H,false);
        // Meet him, don't materialise inside his next step.
        const auto S=M.Round.Step();const auto B=Task::Hall({S.X,S.Y,S.Z});
        M.Map.Passer={B.X,B.Y,true,Task::Reach(M.Round)};
        if(M.Map.Passer.Distance(M.X,M.Y)<.55)continue;
        for(int I=0;I<60*7;++I)M.Tick(H,U,V);
        Least=std::min(Least,M.Nearest);Jar=std::min(Jar,M.Jar);Stopped+=M.Refused>0;
        // However it ended, one step back is always allowed.
        const double DX=M.X-M.Map.Passer.X,DY=M.Y-M.Map.Passer.Y,L=std::hypot(DX,DY);
        assert(!M.Map.Crowded(M.X,M.Y,M.X+.02*DX/L,M.Y+.02*DY/L) && "trapped against him");
    }
    // Keep walking at him head on: he stays a whole man, not a chest.
    double Close=1.e9;int Met=0;
    for(double At=14.;At<26.;At+=.4)
    {
        FMeeting M(44.6,Run::Lane);
        for(double T=0.;T<At;T+=H)M.Round.Tick(H,false);
        const auto S=M.Round.Step();const auto B=Task::Hall({S.X,S.Y,S.Z});
        M.Map.Passer={B.X,B.Y,true,Task::Reach(M.Round)};
        if(!M.Round.Westbound() || M.Map.Passer.Distance(M.X,M.Y)<.55)continue;
        for(int I=0;I<60*7;++I)M.Tick(H,1.31,0.);
        if(!M.Round.Waiting())continue;
        Close=std::min(Close,std::hypot(M.X-M.Map.Passer.X,M.Y-M.Map.Passer.Y));++Met;
    }
    std::printf("walked at head on %d times, never nearer than %.2f m\n",Met,Close);
    assert(Met>5 && Close>1.15 && "he fills the view");
    std::printf("%d waits; nearest approach %.2f m, to a waiting jar %.2f m, stopped short %d times\n",Waits,Least,Jar,Stopped);
    assert(Least>.45 && Stopped>20);
    assert(Jar>.30 && "the jar is in the visitor's chest");
}
