#pragma once
#include "FilterRun.h"
#include "RunSight.h"
#define LEMURIA_TOWPATH 1
#define LEMURIA_KNOCK_SIDE 1

namespace Lemuria
{
// One physical button beside each roll. Read a line, then keep looking at
// the same paper until a finger actually touches the nickel head. A receipt
// is not written by the input handler, nor is a moving word a valid choice.
class FKnock
{
public:
    using FPoint=FRunSight::FPoint;
    using EPlate=FLedger::EPlate;
    // The wrist comes up from the counter, not square to the leaning
    // plate. Support point of the middle pad in the unmirrored skin (cm).
    static constexpr double PadPitch=32.;
    static constexpr FPoint Tip{2.04608534,-.79058670,19.65985596};
    static constexpr FPoint Pin{-1.266,-26.3,0.};
    struct FView
    {
        bool Visit=false,See=false,Still=false,Lit=false;
        bool Rim=false,Cut=false,Heel=false;
        EPlate Face=EPlate::None;
    };
    struct FEvent
    {
        bool Hit=false,Changed=false,Print[2]={};
        int Bell=-1; // A roller can change leaf even when nobody touched a pin.
    };
    FPressRoll Roll[2];
    static constexpr double Seat=.34,Withdraw=.49,End=.83;
    bool Busy() const {return Press!=EPlate::None;}
    bool Filter() const {return Press==EPlate::Filter;}
    EPlate Reading() const {return Focus;}
    unsigned Hits() const {return Count;}
    double Reach() const
    {
        if(!Busy())return 0.;
        const double T=std::min({1.,Age/Seat,(End-Age)/(End-Withdraw)});
        return T*T*(3.-2.*T);
    }
    bool Ready(const FLedger& L) const {return !Busy() && L.Ready(Focus);}
    bool Begin(const FLedger& L,bool WithinReach)
    {
        if(!WithinReach || !Ready(L))return false;
        Press=Focus;Age=0.;Returning=Struck=false;return true;
    }
    void Cancel(FLedger& L)
    {
        Focus=EPlate::None;L.BreakContact();
        // A handoff can replace the observer between two live frames.
        L.Meter.Watch(0.,false,false);
        // Disarm a stroke immediately, but retrace the distance already
        // travelled. Repeated movement samples cannot restart recovery.
        if(Busy() && !Returning && Age<=Withdraw)
        {
            Returning=true;Age=std::min(Age,Seat);
        }
    }
    FEvent Tick(FFilterRun& Run,EDryGardenState Garden,double Dt,const FView& View,double GapMm,bool Attended=true)
    {
        FEvent E;
        if(!std::isfinite(Dt) || !(Dt>0.))return E;
        auto& L=Run.Ledger;
        const auto Before=L.Bits();
        Run.Tick(Dt,Garden,true);
        if(View.Visit)L.Enter();
        const bool Live=View.Visit && View.See && View.Still && Dt<=.10;
        const bool Watching=Live && Attended;
        L.Meter.Watch(Dt,Watching && View.Rim && View.Cut,Watching && View.Heel);
        const bool Salt=Garden==EDryGardenState::Salted,Road=Garden==EDryGardenState::Drained;
        const auto Card=[&](int I){return L.Card(I!=0,Salt,Road,Run.Present());};
        const auto Face=View.Face;
        const int Side=Face==EPlate::Filter?1:0;
        Focus=Live && WasHere && Roll[Side].Held(Card(Side))?Face:EPlate::None;
        // The visible face and selection survive an idle stream, not consent.
        L.Attend(Dt,Attended?Focus:EPlate::None,View.Visit && View.Lit,Run.Present());
        if(Busy())
        {
            if(!Returning && (!View.Visit || (!Struck && (Press!=Focus || !L.Ready(Press)))))Cancel(L);
            if(!Returning && !Struck && Age>=Seat)
            {
                // Gap came from the previously installed pose, not the pose
                // about to be drawn. Give even a slow frame a whole contact.
                if(GapMm>=0. && GapMm<=.25 && L.Say(Press))
                {
                    Struck=E.Hit=true;E.Bell=Filter()?1:0;++Count;
                }
                else Cancel(L);
            }
            Age+=Returning?-Dt:Dt;
            if(Age<=0. || Age>=End)Press=EPlate::None;
        }
        for(int I=0;I<2;++I)
        {
            const int Leaf=Card(I);
            if(!WasHere || !View.Visit)Roll[I].Set(Leaf);
            else E.Print[I]=Roll[I].Tick(Dt,Leaf,Focus);
        }
        WasHere=View.Visit;
        E.Changed=Before!=L.Bits();return E;
    }
private:
    EPlate Focus=EPlate::None,Press=EPlate::None;
    bool Struck=false,Returning=false,WasHere=false;
    unsigned Count=0;
    double Age=0.;
};
}
