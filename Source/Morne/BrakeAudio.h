#pragma once
#include "BrakeRun.h"

namespace Lemuria
{
// One close source on the moving bed. The line rasps through the upper
// bearing, then the dogs run across the wood while the carriage is still.
// Track takes real positions on the labour clock. No loop or quest sample.
class FBrakeAudio
{
    using E=FBrakeRun::EBeat;
    struct FVoice
    {
        double A=0.,B=0.,X=0.,Y=0.;
        int Tail=0;
        void Strike(double Hz,double Decay,double Strength)
        {
            const double R=std::exp(-1./(48000.*Decay)),W=Hz*.0001308996938995747;
            A=R*std::cos(W);B=R*std::sin(W);Y+=Strength;Tail=int(480000.*Decay);
        }
        float Ring()
        {
            if(!Tail)return 0.f;
            const double Sample=A*X+B*Y;Y=A*Y-B*X;X=Sample;
            if(!--Tail)X=Y=0.;
            return float(Sample);
        }
    } Oak,Pin,Cup,Plate,Tooth;
    E Last=E::Park;
    bool Heard=false;
    int Notch=0;
    double Height=0.,Dogs=0.,Door=0.;
    float Pan=0.f,Aim=0.f,Line=0.f,Scrape=0.f,Wind=0.f,Drag=0.f,Paper=0.f,Soft=0.f;
    std::uint32_t Seed=2572031;
public:
    struct FPair {float L,R;};
    void Leave(){Heard=false;Wind=Drag=0.f;}
    void Track(const FBrakeRun& Run,double Dt,float Metres,float Side)
    {
        if(!std::isfinite(Metres+Side) || !(Metres>=0.f && Metres<14.f) || !(Dt>0. && Dt<=.125))
        {Leave();return;}
        const float Reach=std::min(1.f,(14.f-Metres)*.36f)/std::sqrt(1.f+.29f*Metres*Metres);
        Aim=std::clamp(Side,-1.f,1.f);
        const double Z=Run.Deck(),X=Run.Transfer(),H=Run.Vent();
        const int Pawl=int(Run.Down()*19.99);
        if(Heard)
        {
            const float Weight=Run.Cargo()==2?1.26f:Run.Cargo()?1.f:.74f;
            Wind=Reach*Weight*float(std::min(1.05,std::abs(Z-Height)/Dt));
            Drag=Reach*float(std::min(1.,(.94*std::abs(X-Dogs)+.23*std::abs(H-Door))/Dt));
            if(Pawl!=Notch)Tooth.Strike(Run.Beat()==E::Lower?539.:682.,.028,.012*Reach*Weight);
            if(Run.Beat()==E::Set && Last==E::Lower)
            {
                Oak.Strike(108.,.097,.064*Reach*Weight);
                Pin.Strike(401.,.044,.027*Reach*Weight);
                Cup.Strike(Run.Cargo()==2?1095.:1282.,.128,.021*Reach*Weight);
            }
            if(Run.Beat()==E::Seat && Last==E::Return)
            {
                Oak.Strike(145.,.071,.041*Reach);Pin.Strike(724.,.095,.019*Reach);
            }
            if(H==0. && Door>0.)Plate.Strike(254.,.067,.033*Reach);
            if(H==1. && Door<1.)Plate.Strike(303.,.052,.014*Reach);
            if(X==0. && Dogs>0.)Oak.Strike(187.,.067,.035*Reach);
        }
        else Pan=Aim;
        Last=Run.Beat();Height=Z;Dogs=X;Door=H;Notch=Pawl;Heard=true;
    }
    FPair Next()
    {
        if(!(Line || Wind || Drag || Scrape || Oak.Tail || Pin.Tail || Cup.Tail || Plate.Tail || Tooth.Tail))return {};
        Line+=.00135f*(Wind-Line);Scrape+=.0024f*(Drag-Scrape);Pan+=.0021f*(Aim-Pan);
        if(!Wind && Line<.00001f)Line=0.f;
        if(!Drag && Scrape<.00001f)Scrape=0.f;
        Seed^=Seed<<13;Seed^=Seed>>17;Seed^=Seed<<5;
        Paper+=.237f*((float(Seed&65535u)/32768.f-1.f)-Paper);
        Soft+=.038f*(Paper-Soft);
        const float V=Oak.Ring()+Pin.Ring()+Cup.Ring()+Plate.Ring()+Tooth.Ring()+
            Line*(.010f*Paper+.034f*Soft)+Scrape*.020f*(Paper-Soft);
        return {V*(1.f-.53f*Pan),V*(1.f+.53f*Pan)};
    }
};
}
