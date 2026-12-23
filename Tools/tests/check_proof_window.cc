// Watch the same mounted bread. A courier's choice belongs on the roll.
#include "ExpeditionState.h"
#include "GlassRow.h"
#include <cassert>
#include <cstdio>
#if __has_include("ProofWindow.h")
#include "ProofWindow.h"
#endif
using namespace Lemuria;
#ifndef LEMURIA_PROOF_WINDOW
int main(){assert(false && "no connection from the visible turn to the counterfoil");}
#else
using W=FProofWindow;
using P=W::FPoint;
static W::FView paper(P Eye,double U,double V)
{
    const P Mark{W::X-.016*.9271838545667873+.37460659341591224*V,W::Y+U,
                  W::Z+.016*.37460659341591224+.9271838545667873*V};
    W::FView View;View.Eye=Eye;View.Aim={Mark.X-Eye.X,Mark.Y-Eye.Y,Mark.Z-Eye.Z};
    View.Paper=true;View.Still=true;return View;
}
int main()
{
    int Cases=0;
    for(int Rate:{15,24,37,60,101})for(bool First:{false,true})for(bool Mistake:{false,true})
    for(int Choice:{1,2})for(double X:{97.79,97.94,98.01})
    {
        P Eye={X,-14.92,1.94};assert(FGlassRow::Free(Eye.X,Eye.Y,Eye.Z));
        const double Dt=1./Rate;FProofVisit V;W Window;int Writes=0,Hits=0;
        W::FView Face,Mark;Face.Face=Face.Listening=Face.Still=Face.Greeting=true;Mark.Mark=Mark.Still=true;
        auto run=[&](W::FView view,int n,bool here=true,double gap=.13)
        {
            for(int i=0;i<n;++i){auto e=Window.Tick(V,Dt,view,here,true,Window.Reach()==1.?gap:-1.);
                Writes+=e.Changed;Hits+=e.Hit;}
        };
        if(First)assert(V.Glass(!Mistake));
        run(Mark,Rate,false);assert(!V.Seen());run(Mark,Rate/5);Window.Cancel();run(Mark,Rate/5);assert(!V.Seen());
        Window.Tick(V,.21,Mark,true,true,-1.);run(Mark,Rate/5);assert(!V.Seen());
        auto moving=Mark;moving.Still=false;run(moving,Rate);assert(!V.Seen());
        run(Mark,Rate/2);run(Mark,Rate);assert(V.Seen() && Writes==1);
        if(!First)assert(V.Glass(!Mistake));
        run(Face,Rate);assert(Writes==1 && !V.KnowsDuty());
        for(int i=0;i<5;++i){
            auto m=Face;Window.Ask(V);
            if(i==0)m.Face=false;
            if(i==1)m.Listening=false;
            if(i==2)m.Greeting=false;
            if(i==3)Window.Cancel();
            run(m,Rate,i!=4);Window.Cancel();
            assert(Writes==1);
        }
        if(Mistake){Window.Ask(V);run(Face,Rate);assert(V.Mistaken() && !V.KnowsDuty());assert(V.Glass(true));}
        run(Face,Rate);Window.Ask(V);run(Face,Rate*2);assert(V.KnowsDuty() && !V.Confided());
        Window.Ask(V);run(Face,Rate*2);assert(V.Confided() && !V.Sent());
        const auto Left=paper(Eye,-.12,-.115),Right=paper(Eye,.12,-.115);
        auto Pick=Choice==1?Left:Right,Other=Choice==1?Right:Left;
        for(auto q:{paper(Eye,0.,-.115),paper(Eye,.12,0.),paper(Eye,-.12,-.151),paper({98.01,-14.92,-1.90},.12,-.115),paper({98.53,-14.92,1.94},.12,-.115)})
        {run(q,Rate);assert(!Window.Begin(V,true));}
        for(int i=0;i<6;++i){
            run(Pick,Rate);assert(Window.Selected()==Choice && Window.Ready(V) && !Window.Begin(V,false) && Window.Begin(V,true));
            for(int j=0;j<Rate && Window.Reach()<1.;++j)run(Pick,1);
            assert(Window.Reach()==1.);
            auto m=Pick;
            if(i==0)m=Other;
            if(i==1)m.Still=false;
            if(i==2)m.Paper=false;
            if(i==3)Window.Cancel();
            run(m,1,i!=4,i==5?.251:.11);run(Pick,Rate);
            assert(!Hits && !V.Sent() && !Window.Busy());
        }
        assert(Window.Begin(V,true));
        for(int j=0;j<Rate && !Hits;++j)run(Pick,1);
        Window.Cancel();run(Other,2*Rate,false);
        assert(!Window.Busy() && V.Sent()==Choice && Hits==1 && Writes==4+int(Mistake));
        run(Other,Rate);assert(!Window.Ready(V) && Window.Roll.Held(int(V.Card(true))));++Cases;
    }
    std::printf("%d oven visits: gaze, two-way interpretation, contact, reversal and handback\n",Cases);
}
#endif
