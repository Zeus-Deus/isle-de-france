// The trail key goes where the packet points, and a slow frame loses no time.
#include "FirstLead.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <initializer_list>
using namespace Lemuria;

int main()
{
    using L=FFirstLead;using W=L::EWay;
    // Arriving on the beach, deep in the grove, and once the print exists.
    assert(L::Choose(0,false,530.)==W::Straight);
    assert(L::Choose(0,false,5200.)==W::Back);
    assert(L::Choose(1,false,530.)==W::Trail && L::Choose(2,false,40000.)==W::Trail);
    // Asking for the way back is always the way back.
    assert(L::Choose(0,true,5200.)==W::Trail);
    assert(L::Finish(true,false,78.) && !L::Finish(true,true,78.) && !L::Finish(false,false,78.));
    assert(!L::Finish(true,false,4000.) && !L::Finish(true,false,8.));
    // A trip by J alone, for every order in which the photographs and the dial
    // can be missed. It must reach the second bearing and never press in vain.
    using B=FLaunchLead;using N=B::ENext;
    for(int Start=0;Start<=2;++Start)for(bool Skip:{false,true})
    {
        B S;S.Prints=Start;S.AtBerth=true;
        bool Aboard=true,AtHelm=false;int Presses=0;
        if(Skip)AtHelm=true;
        while(!(S.Charted && AtHelm && S.AtCut))
        {
            assert(++Presses<24);
            const auto To=AtHelm?S.Helm():S.Deck();
            if(AtHelm)
            {
                assert(To==N::Out || To==N::Home || To==N::Stop);
                if(To==N::Stop)AtHelm=false;
                else if(To==N::Out){assert(!S.AtCut);S.AtCut=true;S.AtBerth=false;}
                else {assert(!S.AtBerth && S.Prints<2);S.Sent=true;S.AtCut=false;S.AtBerth=true;}
            }
            else if(To==N::Case){S.DialSeen=true;S.Charted|=S.Prints==2;}
            else if(To==N::Wheel)AtHelm=true;
            else {assert(S.AtBerth && S.Short());S.Prints=2;}
            assert(Aboard);
        }
        std::printf("%d photographs, case %s: %d presses\n",Start,Skip?"passed by":"opened",Presses);
    }
    // Stopped halfway home, the key still leads home and not back to the cut.
    B Half;Half.Sent=true;Half.DialSeen=true;
    assert(Half.Helm()==N::Home && Half.Deck()==N::Wheel);
    Half.Prints=2;assert(Half.Helm()==N::Out && Half.Deck()==N::Case);
    // From the cut to the dive by J and E alone, wherever she was stopped on the
    // way and whether the kit was put on there, or forgotten at the mark.
    for(bool Early:{false,true})for(bool Wet:{false,true})for(bool Bare:{false,true})
    {
        B D;D.Prints=2;D.Charted=D.DialSeen=true;D.Worn=Early;
        bool Deck=true,Swim=false;int Steps=0;
        if(Wet){Deck=false;Swim=true;}
        bool Forgot=Bare;
        while(!(Swim && D.Dive()))
        {
            assert(++Steps<14);
            if(Swim){Swim=false;Deck=true;continue;}
            if(!Deck)
            {
                const auto To=D.Helm();assert(To==N::Out || To==N::Stop);
                if(To==N::Out){assert(!D.AtDive);D.AtDive=D.InReach=true;}
                else {Deck=true;if(Forgot){Forgot=false;Deck=false;Swim=true;}}
                continue;
            }
            const auto To=D.Deck();
            if(To==N::Kit)D.Worn=!D.Worn;
            else if(To==N::Wheel){assert(!D.Worn);Deck=false;}
            else {assert(To==N::Rail && D.InReach);Deck=false;Swim=true;}
        }
        assert(D.AtDive);
        std::printf("kit %s, %s, %s: %d steps to the dive\n",Early?"early":"late",Wet?"in the water":"aboard",Bare?"forgotten":"kept",Steps);
    }
    // At the moored boat, or at the reef she cleans, nothing has changed.
    B Moor;Moor.AtBerth=true;assert(Moor.Deck()==N::Case);Moor.DialSeen=true;assert(Moor.Deck()==N::Wheel);
    B Reef;Reef.Worn=Reef.InReach=true;assert(Reef.Deck()==N::Rail && Reef.Dive());
    // Up from the ladder, along the berm, and to the tripod, from wherever the
    // walk was picked up. It never heads along the shore while still in the sea.
    for(double X:{4256.,4090.,3530.,1500.,300.,-900.})for(double Y:{-1060.,-778.,-200.,286.,500.})
    {
        double A=X,B=Y;const FStrandWalk::FTo T{-454.6,636.5};int N=0;
        for(;std::hypot(T.X-A,T.Y-B)>13.;++N)
        {
            assert(N<4000);
            const auto To=FStrandWalk::Next(A,B,4256.,T);
            const double D=std::hypot(To.X-A,To.Y-B),V=std::min(3.,D);assert(D>0.);
            const double DX=(To.X-A)*V/D,DY=(To.Y-B)*V/D;
            if(B<0. && std::abs(T.X-A)>255.)assert(DY>std::abs(DX)*.9);
            A+=DX;B+=DY;
            if(X>300.)assert(std::hypot(A+437.,B-575.)>50.);
        }
    }
    // Down to ten frames a second an hour is an hour.
    for(float Rate:{60.f,28.f,15.f,12.f,10.1f})
    {
        double Clock=0.,Real=0.;
        for(int I=0;I<2000;++I){Clock+=FFrameTime::Of(1.f/Rate);Real+=1.f/Rate;}
        std::printf("%4.1f frames a second: %.3f of real time\n",Rate,Clock/Real);
        assert(Clock/Real>.995);
    }
    // Anything longer is held under the limit at which a lifted screen is dropped.
    assert(double(FFrameTime::Of(.4f))<.10 && FFrameTime::Of(.4f)>.099f);
}
