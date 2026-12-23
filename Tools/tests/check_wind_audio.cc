// Standalone stereo at the mix boundary; no audio device or Unreal headers.
#include "FilterRun.h"
#include "WindRig.h"
#include <cassert>
#include <cstdio>
#include <limits>

#if !__has_include("WindAudio.h")
int main(){assert(false && "Glass Row: the peel drawer and patched sail are silent");}
#else
#include "WindAudio.h"
using namespace Lemuria;
using S=FWindShift::EStop;
constexpr int Hz=48000;

struct FMeter
{
    double L=0.,R=0.,Peak=0.,Edge=0.;
    int N=0;
    float Last=0.f;
    void Read(FWindAudio& Sound,int Count)
    {
        for(int I=0;I<Count;++I)
        {
            const auto P=Sound.Next();
            for(float V:{P.L,P.R})assert(V==0.f || (std::isnormal(V) && std::abs(V)<.19f));
            Peak=std::max({Peak,std::abs(double(P.L)),std::abs(double(P.R))});
            Edge=std::max(Edge,std::abs(double(P.L)-Last));Last=P.L;
            L+=P.L*P.L;R+=P.R*P.R;++N;
        }
    }
    double Rms() const {assert(N>0);return std::sqrt((L+R)/double(2*N));}
};

static void Tick(FFilterRun& Run,double Dt){Run.Tick(Dt,EDryGardenState::Closed,true);}
static void Seek(FFilterRun& Run,S Stop,double Age)
{
    for(int I=0;I<32000;++I)
    {
        if(Run.Rind.Basket.Stop()==Stop && Run.Rind.Basket.Age()>=Age)return;
        Tick(Run,.02);
    }
    assert(false && "unreachable part of shift");
}

// Move the load across a stationary listener facing south. At the second
// race the wheels stop; it is the peel in moving air that should be left.
static FFilterRun Trip(FFilterRun Run,bool Damp)
{
    Seek(Run,S::Pull,0.);
    const auto& B=Run.Rind.Basket;
    assert(B.Around()==Damp);
    FWindAudio Sound;
    FMeter Pull,Raise,West,East,Still,Back,Table,Return,Lower,Push,Seat,Quiet;
    for(int I=0;I<60*60;++I)
    {
        Tick(Run,1./60.);
        const auto Tray=FWindRig::Pose(Run.Rind).Tray;
        const double X=Tray.X-78.6;
        const double D=std::hypot(X,.93);
        Sound.Track(Run.Rind,1./60.,25.f,0.f,float(D),float(X/D));
        FMeter* M=&Quiet;
        switch(B.Stop())
        {
        case S::Pull:M=&Pull;break;
        case S::Raise:M=&Raise;break;
        case S::Out:M=X>1.?&East:&West;break;
        case S::Draught:if(B.Age()>.4)M=&Still;break;
        case S::Back:M=&Back;break;
        case S::Table:if(B.Age()>.4)M=&Table;break;
        case S::Homeward:M=&Return;break;
        case S::Lower:M=&Lower;break;
        case S::Push:M=&Push;break;
        case S::Change:M=B.Age()<.25?&Seat:&Quiet;break;
        default:break;
        }
        M->Read(Sound,800);
        if(B.Stop()==S::Change && B.Age()>.65)break;
    }
    assert(B.Stop()==S::Change && B.Pose().X==FWindShift::Home);
    assert(Table.N>Hz && !Table.Peak && Seat.Peak>.004);
    for(const auto* M:{&Pull,&Raise,&West,&Return,&Lower,&Push})assert(M->Rms()>.0004);
    assert(West.L>West.R*1.35 && Return.L>Return.R*2.);
    if(Damp)
    {
        assert(East.R>East.L*2. && Back.Rms()>.001 && Still.Rms()>.0003);
        assert(Still.Rms()<East.Rms() && Still.N>5*Hz);
    }
    else assert(!East.N && !Back.N && !Still.N);
    std::printf("trip %llu: %s, out L:R %.2f; east %.6f cold %.6f back %.6f; seat %.5f\n",
        (unsigned long long)B.Started(),Damp?"wet":"dry",West.L/West.R,East.N?East.Rms():0.,
        Still.N?Still.Rms():0.,Back.N?Back.Rms():0.,Seat.Peak);
    return Run;
}

static FMeter Listen(FFilterRun Run,int Rate,float Metres,float Side,bool Fan)
{
    FWindAudio Sound;
    FMeter M;
    for(int I=0;I<Rate*2;++I)
    {
        Tick(Run,1./Rate);
        Sound.Track(Run.Rind,1./Rate,Fan?Metres:30.f,Side,Fan?30.f:Metres,Side);
        M.Read(Sound,(I+1)*Hz/Rate-I*Hz/Rate);
    }
    return M;
}

int main()
{
    FFilterRun Pair,Rota;
    assert(Pair.Ledger.Meter.Restore(7));
    assert(!Trip(Pair,false).Rind.Basket.LongWay());
    auto Next=Trip(Rota,true);
    assert(Next.Rind.Basket.LongWay()==1);
    // First direct return on the shared rota, not a second named fixture.
    for(int I=0;I<48000 && !(Next.Rind.Basket.Stop()==S::Pull && !Next.Rind.Basket.Around());++I)Tick(Next,.02);
    assert(Next.Rind.Basket.Stop()==S::Pull && !Next.Rind.Basket.Around());
    assert(Trip(Next,false).Rind.Basket.LongWay()>=1);

    Seek(Pair,S::Season,7.);Seek(Rota,S::Out,2.);
    for(bool Fan:{true,false})
    {
        const auto& Run=Fan?Pair:Rota;
        const auto Near=Listen(Run,60,1.f,-.87f,Fan);
        const auto Other=Listen(Run,60,1.f,.87f,Fan);
        assert(Near.L>Near.R*3. && Near.L==Other.R && Other.L==Near.R);
        assert(Near.Rms()>.001 && Near.Rms()<.025 && Near.Edge<.06);
        assert(Listen(Run,60,9.f,0.f,Fan).Rms()<Near.Rms()*.4);
        assert(!Listen(Run,60,23.f,0.f,Fan).Peak);
        for(int Rate:{15,30,73,120,240})
        {
            const auto M=Listen(Run,Rate,1.f,-.87f,Fan);
            assert(std::abs(M.Rms()/Near.Rms()-1.)<.22);
            std::printf("%s %d Hz, rms %.6f peak %.5f max edge %.5f\n",Fan?"sail":"rail",Rate,M.Rms(),M.Peak,M.Edge);
        }
    }
    // Compare the long tip near the top of the bell to six neighbours.
    FWindAudio Wind;
    FMeter Patch,Ordinary;
    for(int I=0;I<120*8;++I)
    {
        Tick(Pair,1./120.);Wind.Track(Pair.Rind,1./120.,1.f,0.f,30.f,0.f);
        const double Angle=Pair.Rind.Wheel()-.83;
        FMeter Other;
        auto& M=std::abs(Angle)<.18?Patch:std::cos(Angle*7)>.35?Ordinary:Other;
        M.Read(Wind,400);
    }
    std::printf("patch %.6f, other tips %.6f\n",Patch.Rms(),Ordinary.Rms());
    assert(Patch.Rms()>Ordinary.Rms()*1.14);

    FWindAudio Audio;
    FFilterRun Cold;Cold.Tick(600.,EDryGardenState::Closed,false);
    auto Silent=[&](int Count){FMeter M;M.Read(Audio,Count);assert(!M.Peak);};
    for(int I=0;I<100;++I){Audio.Track(Cold.Rind,.01,0.f,0.f,0.f,0.f);Silent(480);}
    auto Wake=[&]()
    {
        FMeter M;
        for(int I=0;I<15;++I)
        {
            Tick(Rota,.01);Audio.Track(Rota.Rind,.01,1.f,-.98f,0.f,.97f);
            if(!I)Silent(1);
            M.Read(Audio,480-(I==0));
        }
        assert(M.Rms()>.001 && M.R>M.L*2.);
    };
    Wake();Audio.Leave();
    FMeter Tail;Tail.Read(Audio,2400);assert(Tail.Peak>0.);Silent(Hz);
    const float Bad=std::numeric_limits<float>::quiet_NaN(),Inf=std::numeric_limits<float>::infinity();
    for(double Dt:{0.,-1.,1.,2000.,double(Bad),double(Inf)})
    {
        Audio.Track(Rota.Rind,Dt,0.f,1.f,0.f,1.f);Silent(800);
    }
    for(float D:{-1.f,Inf,Bad}){Audio.Track(Pair.Rind,.01,D,0.f,D,0.f);Silent(800);}
    Audio.Track(Pair.Rind,.01,1.f,Inf,1.f,Bad);Silent(800);
    Wake();
    // A hitch spanning a whole leg cannot deposit a stop in the next room.
    Seek(Rota,S::Table,1.);Audio.Track(Rota.Rind,10.,0.f,0.f,0.f,0.f);
    Tail.Read(Audio,2400);Silent(16000);
    Audio.Track(Rota.Rind,.01,30.f,0.f,0.f,0.f);Silent(800);
    for(int I=0;I<50;++I){Tick(Rota,.01);Audio.Track(Rota.Rind,.01,30.f,0.f,0.f,0.f);Silent(480);}
    Seek(Rota,S::Homeward,.65);
    Audio.Leave();Audio.Track(Rota.Rind,.01,30.f,0.f,0.f,0.f);Silent(480);
    Wake();Audio.Leave();Audio.Leave();Tail.Read(Audio,2400);Silent(Hz);
    std::printf("wind: %zu bytes; idle, pan, rates, departure and re-entry OK\n",sizeof(Audio));
}
#endif
