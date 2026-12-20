// Portable check: a draw can be fresh even when the feet haven't moved.
#include "SandWatch.h"
#include <cassert>
#include <cstdio>
#include <initializer_list>

using Crab=Lemuria::FSandRunner;
using Watch=Lemuria::FSandWatch;
constexpr Crab::FPoint Eye{-4.27,3.19,1.33};

static void Look(Watch& W,const Crab& A,double Dt,bool Visible=true)
{
    const auto P=A.Anchor;
    const double Range=std::hypot(P.X-Eye.X,P.Y-Eye.Y,P.Z-Eye.Z);
    W.Tick(Dt,A,Range,1.,0.,Visible && Watch::Clear(Eye,P));
}

static void Feeding(float First,float Second,bool ExpectPauses)
{
    Crab A;
    Watch W;
    int Pauses=0,Contacts=0,Meals=0;
    double Time=0.;
    for(int I=0;Time<9.;++I)
    {
        const double Dt=I%2?Second:First;
        const double Age=A.Age,Rake=A.Rake;
        const bool Was=W.Sifted();
        A.Tick(Dt,Eye.X,Eye.Y);
        Look(W,A,Dt);
        Time+=Dt;
        if(!Watch::Clear(Eye,A.Anchor))
        {
            assert(!W.Ready() && !W.Sifted());
            continue;
        }
        Pauses+=A.Age==Age;
        const bool Contact=Rake>0. && A.Rake==0. && A.Grip==1.;
        Contacts+=Contact;
        if(!Was && W.Sifted())
        {
            assert(A.Age>Age && Contact && W.Ready());
            ++Meals;
        }
    }
    std::fprintf(stderr,"%.1f/%.1f ms: %d pauses, %d contacts, %d observed\n",
                 First*1000.,Second*1000.,Pauses,Contacts,Meals);
    assert(Contacts>0 && (!ExpectPauses || Pauses>0));
    assert(Meals>0 && W.Ready() && W.Sifted() && "continuous sight must survive substep frames");
}

static void Dwell()
{
    Crab A;
    Watch W;
    for(int I=0;I<4*240;++I) A.Tick(Crab::Step,Eye.X,Eye.Y);
    auto Draw=[&](double Dt){ A.Tick(Dt,Eye.X,Eye.Y);Look(W,A,Dt); };
    Draw(.001); // Start partway through the solver interval. No prior credit.
    for(int I=0;I<131;++I) Draw(Crab::Step);
    Draw(.004);
    assert(!W.Ready());
    const double Age=A.Age;
    Draw(.001); // Cross .55 seconds without a new pose.
    assert(A.Age==Age && W.Ready() && !W.Sifted());
    Look(W,A,.001); // Same draw twice.
    assert(!W.Ready() && !W.Sifted());
}

static void Lift()
{
    Crab A;
    Watch Whole;
    for(int I=0;I<9*240;++I)
    {
        A.Tick(Crab::Step,Eye.X,Eye.Y);
        Look(Whole,A,Crab::Step);
        if(A.Grip==1. && A.Rake>.25 && A.Rake<.35) break;
    }
    assert(Whole.Ready() && !Whole.Sifted() && A.Grip==1. && A.Rake>.25 && A.Rake<.35);
    A.Tick(.001,Eye.X,Eye.Y);
    Look(Whole,A,.001); // Same delta and same pose as the draw to be dropped.
    Watch Skip=Whole,Replay=Whole,Hidden=Whole,Paused=Whole,WrongDt=Whole,Changed=Whole;
    const Crab Before=A;
    A.Tick(.001,Eye.X,Eye.Y);
    assert(A.Age==Before.Age);
    Look(Whole,A,.001);
    assert(Whole.Ready() && !Whole.Sifted());
    // Skip misses this draw entirely; Replay substitutes the previous sample.
    Look(Replay,Before,.001);
    Look(Hidden,A,.001,false);
    Look(Paused,Before,.001,false); // Rehearsal: neither solver nor visibility.
    Look(WrongDt,A,.0011);
    Crab Bad=A;
    Bad.Age+=.0001;
    Look(Changed,Bad,.001);
    Watch Stale=Whole;
    Bad=A;
    Bad.Tick(.001,Eye.X,Eye.Y);
    Bad.Rake=0.; // An unchanged solver age cannot supply a mouth stroke.
    Look(Stale,Bad,.001);
    assert(!Stale.Sifted());
    Watch Invalid=Whole;
    Bad=A;
    Bad.Tick(.001,NAN,Eye.Y);
    Look(Invalid,Bad,.001);
    assert(!Invalid.Ready() && !Invalid.Sifted());
    Watch Rewound=Whole;
    Bad=A;
    Bad.Tick(Crab::Step,Eye.X,Eye.Y);
    assert(Bad.Age>A.Age);
    Bad.Age=A.Age;
    Look(Rewound,Bad,Crab::Step);
    assert(!Rewound.Ready() && !Rewound.Sifted());
    for(auto W:{&Replay,&Hidden,&Paused,&WrongDt,&Changed}) assert(!W->Ready() && !W->Sifted());

    for(int I=0;I<120 && !Whole.Sifted();++I)
    {
        A.Tick(.001,Eye.X,Eye.Y);
        if(!I) assert(A.Age==Before.Age);
        Look(Whole,A,.001);
        for(auto W:{&Skip,&Replay,&Hidden,&Paused,&WrongDt,&Changed})
        {
            Look(*W,A,.001);
            assert(!W->Ready() && !W->Sifted());
        }
    }
    assert(Whole.Ready() && Whole.Sifted() && A.Grip==1. && A.Rake==0.);
    const double Age=A.Age;
    A.Tick(.001,Eye.X,Eye.Y);
    assert(A.Age==Age);
    Look(Whole,A,.001,false);
    assert(!Whole.Ready() && !Whole.Sifted());
}

int main()
{
    Feeding(.005f,.005f,false);
    Feeding(.006f,.004f,false);
    Feeding(.004f,.006f,true);
    Feeding(.001f,.001f,true);
    Dwell();
    Lift();
}
