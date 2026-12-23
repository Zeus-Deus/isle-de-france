#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#define LEMURIA_WIND_SHIFT 1

namespace Lemuria
{
// One drawer in the middle bay. The lift takes its weight from below
// before it leaves the runners. Above the footway a single line serves
// the sorting window and, farther east, the cool air from the other race.
class FWindShift
{
public:
    enum class EStop : std::uint8_t { Rack,Season,Pull,Raise,Out,Draught,Back,Table,Homeward,Lower,Push,Change };
    struct FPosition {double X,Z;};
    // Installed hall metres. The new hoist moves the whole cabinet 70 mm
    // towards the back wall so even the withdrawn handle clears the aisle.
    static constexpr double Setback=.07,Home=74.66-Setback,Throat=Home+.44,High=2.612,Low=1.385;
    static constexpr double Lane=-14.73,Window=77.09,East=82.48,Need=9.;
    EStop Stop() const {return Job;}
    std::uint64_t Started() const {return Loads;}
    std::uint64_t Delivered() const {return Served;}
    double SinceBell() const {return BellAge;}
    bool LastLong() const {return LastDetour;}
    std::uint64_t LongWay() const {return Detours;}
    double Dose() const {return Dry;}
    bool Around() const {return Damp;}
    double Age() const {return Time;}
    FPosition Pose() const
    {
        double A=Home,B=Home,C=Low,D=Low;
        switch(Job)
        {
        case EStop::Pull:B=Throat;break;
        case EStop::Raise:A=B=Throat;D=High;break;
        case EStop::Out:A=Throat;B=Damp?East:Window;C=D=High;break;
        case EStop::Draught:A=B=East;C=D=High;break;
        case EStop::Back:A=East;B=Window;C=D=High;break;
        case EStop::Table:A=B=Window;C=D=High;break;
        case EStop::Homeward:A=Window;B=Throat;C=D=High;break;
        case EStop::Lower:A=B=Throat;C=High;break;
        case EStop::Push:A=Throat;break;
        default:return {Home,Low};
        }
        const double U=Time/Span,T=U*U*(3.-2.*U);
        return {A+T*(B-A),C+T*(D-C)};
    }
    void Air(bool Open)
    {
        // A late stronger draught adds to the current load. Don't refill
        // while the basket is out, or reclaim heat that passed it by.
        if(Open && Job==EStop::Rack){++Loads;Damp=false;Dry=0.;Start(EStop::Season,0.);}
        if(!Open && Job==EStop::Season){Damp=Dry<Need;Start(EStop::Pull,1.24);}
    }
    void Advance(double Seconds,double Work)
    {
        if(!(Seconds>0.) || !std::isfinite(Seconds+Work) || Work<0.)return;
        if(Served)BellAge+=Seconds;
        if(Job==EStop::Season){Time+=Seconds;Dry+=Work;return;}
        while(Seconds>0. && Job!=EStop::Rack)
        {
            const double Dt=std::min(Span-Time,Seconds);
            if(Job==EStop::Draught)Dry=std::min(Need,Dry+Wind*Dt);
            Time+=Dt;Seconds-=Dt;
            if(Time+1.e-10<Span)break;
            switch(Job)
            {
            case EStop::Pull:Start(EStop::Raise,1.84);break;
            case EStop::Raise:Start(EStop::Out,Run(Throat,Damp?East:Window));break;
            case EStop::Out:
                if(Damp){Start(EStop::Draught,(Need-Dry)/Wind);break;}
                Serve(Seconds);break;
            case EStop::Draught:Dry=Need;Start(EStop::Back,Run(Window,East));break;
            case EStop::Back:Serve(Seconds);break;
            case EStop::Table:Start(EStop::Homeward,Run(Throat,Window));break;
            case EStop::Homeward:Start(EStop::Lower,1.84);break;
            case EStop::Lower:Start(EStop::Push,1.24);break;
            case EStop::Push:Start(EStop::Change,Damp?36.:2.4);break;
            case EStop::Change:Start(EStop::Rack,0.);break;
            default:return;
            }
        }
    }
private:
    static constexpr double Wind=.52;
    EStop Job=EStop::Rack;
    double Time=0.,Span=0.,Dry=0.;
    double BellAge=0.;
    bool Damp=false,LastDetour=false;
    std::uint64_t Loads=0,Served=0,Detours=0;
    static double Run(double From,double To){return .67+(To-From)*1.03;}
    void Start(EStop To,double Duration){Job=To;Span=Duration;Time=0.;}
    void Serve(double After)
    {
        BellAge=After;LastDetour=Damp;
        ++Served;Detours+=Damp;Start(EStop::Table,4.2);
    }
};
}
