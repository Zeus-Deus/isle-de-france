#pragma once
#include "BrakeRun.h"
#include "CarrierStep.h"
#include "DryGarden.h"
#include "Ledger.h"
#define LEMURIA_LATCHED_LOAD 1
#define LEMURIA_HOUSE_CLOCK 1

namespace Lemuria
{
// Only the beds' rinse releases clay from the drying rack. The freight
// brake takes a separate wash from the menders. Crossing the street,
// turning the camera or speaking to the carrier does neither.
class FFilterRun
{
public:
    enum class EWork : std::uint8_t { Sort, Bind, Lift, Carry, Unload, Release, Return };
    FLedger Ledger;
    FBrakeRun Brake;
    EWork Work() const {return Job;}
    bool Present() const {return Job==EWork::Sort;}
    int Stock() const {return Rack;}
    int Load() const {return Basket;}
    int Manifest() const {return Job==EWork::Bind?Reserved:Basket;}
    std::uint64_t Sent() const {return Freight;}
    std::uint64_t Made() const {return Rinsed;}
    bool Washed() const
    {
        return Ledger.Meter.LastReceipt()==EReceipt::NameBoth && !Ledger.Meter.Pending();
    }
    double Progress() const {return Span>0.?std::min(1.,Travel/Span):0.;}
    double Age() const {return Travel;}
    // Breathing and small shifts of weight don't start again at a doorway.
    double Clock() const {return ShiftTime;}
    FCarrierStep Step() const
    {
        if(Job==EWork::Carry || Job==EWork::Return)return FCarrierStep::Sample(Travel,Job==EWork::Return);
        return FCarrierStep::Sample(0.,Job==EWork::Unload || Job==EWork::Release);
    }
    void Tick(double Seconds,EDryGardenState Garden,bool Supply)
    {
        if(!std::isfinite(Seconds) || !(Seconds>0.))return;
        auto& Water=Ledger.Meter;
        Seconds=std::min(Seconds,86400.);
        ShiftTime+=Seconds;
        while(Seconds>0.)
        {
            const double Dt=std::min(Seconds,Water.UntilDrop());
            const auto Beds=Water.Count(EShare::Beds);
            Advance(Dt,Garden);
            Water.Tick(Dt,Supply);
            if(Water.Count(EShare::Beds)!=Beds)
            {
                // Leave excess blanks unwashed on the rack. Don't mint a
                // token for a filter nobody has space to set down.
                const int Ready=std::min(4-Rack,2);
                if(!Rack && Present())Span=std::max(Span,Travel+3.24);
                Rinsed+=Ready;Rack+=Ready;
            }
            Seconds-=Dt;
        }
    }
private:
    EWork Job=EWork::Sort;
    double Travel=0.,Span=0.,ShiftTime=0.;
    std::uint64_t Freight=0,Rinsed=0;
    int Basket=0,Rack=0,Reserved=0;
    void Start(EWork Next,double Duration){Job=Next;Travel=0.;Span=Duration;}
    void Advance(double Seconds,EDryGardenState Garden)
    {
        while(Seconds>0.)
        {
            if(Present() && !Rack){Brake.Tick(Seconds);Travel+=Seconds;break;}
            const double Left=std::max(0.,Span-Travel);
            Brake.Tick(std::min(Seconds,Left));
            if(Seconds+1.e-9<Left){Travel+=Seconds;break;}
            Seconds-=Left;
            switch(Job)
            {
            case EWork::Sort:
                // The gate changes the inspection: brine means rewrapping
                // the pad; the dry shortcut needs no protective second fold.
                Reserved=std::min(Rack,Washed()?2:1);
                Start(EWork::Bind,Garden==EDryGardenState::Salted?2.95:
                    Garden==EDryGardenState::Drained?.96:1.87);
                break;
            case EWork::Bind:
                Basket=Reserved;Rack-=Reserved;Reserved=0;
                // Take the load over two planted soles before the turn.
                Start(EWork::Lift,.36);break;
            case EWork::Lift:Start(EWork::Carry,FCarrierStep::Journey);break;
            case EWork::Carry:Start(EWork::Unload,Basket==2?2.86:2.24);break;
            case EWork::Unload:
                // Never credit a second load to a busy carriage. Keep the
                // same stack at the stop and try again after a short hold.
                if(!Brake.Send(Basket)){Span+=.25;break;}
                Freight+=Basket;Basket=0;Start(EWork::Release,1.08);break;
            case EWork::Release:Start(EWork::Return,FCarrierStep::Journey);break;
            case EWork::Return:Start(EWork::Sort,7.90);break;
            }
        }
    }
};
}
