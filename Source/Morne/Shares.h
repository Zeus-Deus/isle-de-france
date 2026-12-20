#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#define LEMURIA_LIVE_VESSELS 1

namespace Lemuria
{
// In order on the glazed register. The fourth inlet is painted for repairs.
// A second cut, just below the rim, can discharge to the ward instead.
enum class EShare : std::uint8_t { Kitchen, Ward, Beds, Menders };
enum class EReceipt : std::uint8_t { None, NameBoth, KeepQuiet };

class FShares
{
public:
    static constexpr int Hz=120,Period=12*Hz,Drop=9*Hz;
    int Index() const {return Slot;}
    double Elapsed() const {return Beat/double(Hz);}
    // Work on the far side must not use a delivery before it has landed,
    // even if an off-screen update spans several whole turns of the cam.
    double UntilDrop() const {return (Drop+(Beat>=Drop?Period:0)-Beat-Fraction)/Hz;}
    EShare Promised() const {return EShare(Slot);}
    EShare Destination() const {return Feed;}
    std::uint64_t Count(EShare To) const {return Totals[unsigned(To)];}
    std::uint64_t Completed() const {return Totals[0]+Totals[1]+Totals[2]+Totals[3];}
    std::uint64_t Abandoned() const {return Lost;}
    bool Flowing() const {return !Interrupted && Beat>=Hz && Beat<Drop;}
    bool Landed() const {return !Interrupted && Beat>=Drop;}
    bool Diverting() const {return Slot==3 && Feed==EShare::Ward;}
    double Fluid(EShare To) const {return Level[unsigned(To)];}
    double Flux() const
    {
        return Flowing()?Smooth((Elapsed()-1.)/.19)*(1.-Smooth((Elapsed()-8.89)/.11)):0.;
    }
    double Stir(EShare To) const
    {
        if(Feed!=To || Interrupted)return 0.;
        return Smooth((Elapsed()-1.28)/.31)*(1.-Smooth((Elapsed()-9.)/2.42));
    }
    // Close the inclined spoon on the first beat, before opening the
    // header. Lift it during the dry interval, never across a falling jet.
    double Fork() const
    {
        if(!Diverting())return 79.;
        return 79.*(1.-Smooth(Elapsed()/.78)*(1.-Smooth((Elapsed()-10.73)/.86)));
    }
    bool Debt() const {return (Record&1u)!=0;}
    bool Seen() const {return (Record&2u)!=0;}
    bool Signed() const {return (Record&12u)!=0;}
    bool Pending() const {return (Record&16u)!=0;}
    EReceipt LastReceipt() const {return EReceipt((Record>>2)&3u);}
    std::uint32_t Bits() const {return Record;}
    // The floating vessel descends as the pinhole takes on water. It drops
    // the final distance abruptly, then a bailer pulls it free at the lip.
    double Bowl() const
    {
        if(Interrupted)return StopAt*(1.-Smooth((Elapsed()-Stopped)/.88));
        const double T=Elapsed();
        const double Fill=std::clamp((T-1.)/8.,0.,1.);
        return (.70*Fill+.30*Smooth((T-8.72)/.28))*(1.-Smooth((T-10.4)/1.31));
    }
    bool Restore(std::uint32_t Value)
    {
        // The signed choice and whether it has yet been honoured are
        // durable. Never replay a hand pose, or credit a half-filled cup.
        if(Value>31 || (Value && !(Value&1u)) || ((Value&12u) && !(Value&2u)) ||
           (Value&12u)==12u || ((Value&16u) && !(Value&12u)))return false;
        *this=FShares();Record=Value;return true;
    }
    bool Endorse(EReceipt Choice)
    {
        if(!Seen() || Signed() || (Choice!=EReceipt::NameBoth && Choice!=EReceipt::KeepQuiet))return false;
        Record|=16u|(unsigned(Choice)<<2);
        return true;
    }
    // Only the player can testify. Watching a label in isolation or walking
    // in after the branch has closed cannot retroactively reveal the cut.
    bool Watch(double Seconds,bool ReadRim,bool ReadOutfall)
    {
        if(!std::isfinite(Seconds) || !(Seconds>0.) || !ReadRim || !ReadOutfall ||
           Slot!=3 || Interrupted || Feed!=EShare::Ward || Beat<7*Hz)
        {
            FirstLook=LastLook=-1;return false;
        }
        // Time belongs to the works. Repeated queries do not advance it,
        // and a glimpse after the chime is not evidence of the diversion.
        const int Gap=int(std::ceil(std::min(Seconds,.10)*Hz));
        if(LastLook<0 || Beat-LastLook>Gap)FirstLook=Flowing()?Beat:-1;
        LastLook=Beat;
        // The quiet interval after the impact never counts as watching
        // flowing water, even if the player caught its very last instant.
        if(!Seen() && FirstLook>=0 && Landed() && Drop-FirstLook>=19*Hz/20)
        {
            Record|=2u;return true;
        }
        return false;
    }
    void Tick(double Seconds,bool Supply)
    {
        if(!std::isfinite(Seconds) || !(Seconds>0.))return;
        // Advance in runs between physical events; no per-person or
        // per-frame cost for shifts out of view. Never count interrupted
        // deliveries, even if the supply returns in the same round.
        Fraction+=std::min(Seconds,86400.)*Hz;
        int Run=int(Fraction+1.e-8);Fraction-=Run;
        while(Run>0)
        {
            const int Edge=Beat<Hz?Hz:Beat<Drop?Drop:Period;
            const int Steps=std::min(Edge-Beat,Run);
            if(!Supply && Flowing())
            {
                StopAt=Bowl();Stopped=Elapsed();Interrupted=true;
            }
            // Each basin bleeds to a different customer even while it
            // fills. Stopping a delivery doesn't take back water already
            // through the lip. Integrate exactly to each change of rate.
            constexpr double Take[]={.0031,.0038,.0034,.0029};
            for(int J=0;J<4;++J)
            {
                const double SupplyRate=Flowing() && J==int(Feed)?.019:0.;
                Level[J]=std::clamp(Level[J]+(SupplyRate-Take[J])*Steps/Hz,.753,.909);
            }
            Beat+=Steps;Run-=Steps;
            if(Beat!=Edge || Edge==Hz)continue;
            if(Beat==Drop)
            {
                if(Interrupted)++Lost;
                else
                {
                    ++Totals[unsigned(Feed)];
                    if(Slot==3 && Feed==EShare::Ward)Record|=1u;
                    if(Carry)Record&=~16u;
                }
                continue;
            }
            Slot=(Slot+1)%4;Beat=0;Interrupted=false;FirstLook=LastLook=-1;
            // Latch the fork before admitting any water. Endorsing during
            // a cycle cannot change that cup's load or turn the same one twice.
            Carry=Slot==3 && Pending();
            Feed=Slot==3 && LastReceipt()!=EReceipt::NameBoth?EShare::Ward:Promised();
        }
    }
private:
    static double Smooth(double T){T=std::clamp(T,0.,1.);return T*T*(3.-2.*T);}
    int Beat=0,Slot=0;
    int FirstLook=-1,LastLook=-1;
    double Fraction=0.;
    double Level[4]={.788,.779,.802,.777};
    double StopAt=0.,Stopped=0.;
    std::uint32_t Record=0;
    std::uint64_t Totals[4]={},Lost=0;
    EShare Feed=EShare::Kitchen;
    bool Carry=false,Interrupted=false;
};
}
