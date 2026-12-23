#pragma once
#include "Shares.h"
#define LEMURIA_LEDGER 1

namespace Lemuria
{
// In-world copy on two pressure printers made from Ada's field kit. The
// plate texture is cut from these lines too. Never caption an empty chair.
struct FLedgerLine {const char *Name,*Words,*Foot;};
inline constexpr FLedgerLine Lines[]={
    {"A. / 26","The little lever still sticks. One knock for the person on the other side.","E   /   KNOCK"},
    {"SENN","She told us there would be two of you. Where is the one who did the printing?","E   /   I DID THE PRINTING"},
    {"SENN","Step back by the white lip. Count from the left. Watch the fourth fall and the second pool together.","WAIT FOR THE BOWL"},
    {"SENN","I sent the menders' water to the ward. The wash was still coming up red. We sign together, or not at all.","AIM AT ONE  /  E TO CONFIRM"},
    {"SENN","Tip your lamp down. I need these eyes to read the water.",""},
    {"SENN","Two names. The next fourth goes to the menders. They can come ask me why the spoon was down.","ENTERED   /   AWAITING WATER"},
    {"SENN","No entry, then. I won't tell them you stood here. Watch the white lip when it comes round again.","SEALED   /   AWAITING WATER"},
    {"SENN","The fourth ran straight. The menders can rinse the brake. I'll take my own water up to the ward.","FOUR   /   MENDERS"},
    {"SENN","Straight into the ward. I used to mend that brake myself. I know what another dry day does to it.","FOUR   /   NO ENTRY"},
    {"FILTER RUN","Knock when the carrier is at this end. She reads the knock through the reed.","E   /   KNOCK"},
    {"NERI","Ada tapped twice. She was always carrying something. Once it was a wet boot full of negatives.","E   /   WHERE DID SHE GO?"},
    {"NERI","Down with the night freight. The brake needs washing. Senn keeps sending its water round the corner.","LOOK UNDER THE FOURTH LIP"},
    {"FILTER RUN","Back when I've stacked the clean ones. Please leave the cracked one. It belonged to my father.","NERI"},
    {"NERI","The brake is wet. I can put a pair of filters on the next lift. She used to stand on the step all the way down.","NIGHT FREIGHT"},
    {"NERI","A double turn for washing sheets. I can't argue with that. I can carry one filter on the stairs. Can you take the other?","THE LONG WALK"},
    {"NERI","I can taste your lower gate on the root cloth. The little stalks go first. Bring fresh water if you find any.","E   /   WHAT ABOUT ADA?"},
    {"NERI","The short road is dry. Take it back while you can. The high arch is always open.","E   /   WHAT ABOUT ADA?"},
    {"SENN","You saw the second pool take it. Even through the glass. Is that why your sister left you the camera?","E   /   WHOSE TURN WAS IT?"},
    {"FILTER RUN","Two filters for the freight lift. First clean run in days. Knock for the carrier.","E   /   KNOCK"},
    {"FILTER RUN","One filter at a time. Use the stairs till the brake is washed. Knock for the carrier.","E   /   KNOCK"},
    {"NIGHT DESK","Let him finish with the rope. A load on the last tooth sounds like a knock.","E   /   KNOCK FOR OREN"},
    {"OREN","Ada rode up. All I got down here was a boot with a note in it. Look for pink thread when the rack slides out.","THIRD BAY   /   WARD WASH"},
    {"MY NOTE","Two rows of pink thread. The second runs up the inside. Ada used to mend my cuffs that way.","E   /   ASK WHO MENDED IT"},
    {"OREN","I did. Ada taught me on Glass Row. She held the cloth while I swore at it. Ask at the ovens if she ever got her socks.","GLASS ROW   /   WIND COURT"}
};

// The meter is continuous; visits, conversations and the decision survive
// departure. A look, a pulse in the face and an unfinished choice do not.
class FLedger
{
public:
    enum class EPlate : std::uint8_t { None, Gauge, Filter, Public, Seal };
    FShares Meter;
    bool Here() const {return (Record&Entered)!=0;}
    bool MetSenn() const {return (Record&Measurer)!=0;}
    bool MetNeri() const {return (Record&Carrier)!=0;}
    bool Averts() const {return Blink>0.;}
    bool Offered() const {return (Record&Question) && !Meter.Signed();}
    bool Enter() {if(Here())return false;Record|=Entered;return true;}
    std::uint32_t Bits() const {return Here()?Record|Meter.Bits():0u;}
    bool Restore(std::uint32_t Value)
    {
        FShares Water;
        if(Value>=(Inland<<1) || (Value && !(Value&Entered)) || !Water.Restore(Value&31u) ||
            ((Value&Question) && (!(Value&Measurer) || !Water.Seen())) ||
            (Water.Signed() && !(Value&Question)) || ((Value&Inland) && !(Value&Carrier)) ||
            ((Value&Count) && !(Value&Measurer)))return false;
        *this=FLedger();Record=Value&~31u;Meter=Water;return true;
    }
    int Card(bool Filter,bool Salt=false,bool Road=false,bool AtBench=true) const
    {
        if(Filter)
        {
            if(!AtBench)return 12;
            const bool Landed=Meter.Signed() && !Meter.Pending();
            const bool Quiet=Meter.LastReceipt()==EReceipt::KeepQuiet;
            if(!MetNeri())return Landed?18+int(Quiet):9;
            if(Record&Inland)return Landed?13+int(Quiet):11;
            return Landed?10:Salt?15:Road?16:10;
        }
        if(Averts())return 4;
        if(!MetSenn())return 0;
        if(Meter.Signed())return (Meter.Pending()?5:7)+(Meter.LastReceipt()==EReceipt::KeepQuiet?1:0);
        if(Offered())return 3;
        if(Meter.Seen() && (Record&Count))return 17;
        return Record&Count?2:1;
    }
    void BreakContact(){Holding=EPlate::None;Still=0.;}
    void Attend(double Dt,EPlate Face,bool LitEyes,bool AtBench)
    {
        if(!std::isfinite(Dt) || Dt<=0. || !Here()){BreakContact();return;}
        Blink=std::max(0.,Blink-Dt);Lock=std::max(0.,Lock-Dt);
        if(LitEyes)Blink=1.48;
        if(Lock>0. || Face==EPlate::None || (Face==EPlate::Filter?!AtBench:Averts()))
        {
            BreakContact();return;
        }
        if(Holding!=Face){Holding=Face;Still=0.;}
        Still=std::min(2.,Still+std::min(Dt,.07));
    }
    bool Ready(EPlate Face) const
    {
        if(!Here() || Face==EPlate::None || Face!=Holding || Lock>0.)return false;
        if(Face==EPlate::Public || Face==EPlate::Seal)return Offered() && Still>=.58 && !Averts();
        if(Still<.34)return false;
        if(Face==EPlate::Filter)return !(Record&Inland);
        return Face==EPlate::Gauge && !Averts() && !Meter.Signed() && !Offered() && (!(Record&Count) || Meter.Seen());
    }
    bool Say(EPlate Face)
    {
        if(!Ready(Face))return false;
        switch(Face)
        {
        case EPlate::Gauge:
            if(!MetSenn())Record|=Measurer;
            else if(Meter.Seen())Record|=Question;
            else Record|=Count;
            break;
        case EPlate::Filter:Record|=MetNeri()?Inland:Carrier;break;
        case EPlate::Public:case EPlate::Seal:
            if(!Meter.Endorse(Face==EPlate::Public?EReceipt::NameBoth:EReceipt::KeepQuiet))return false;
            break;
        default:return false;
        }
        Lock=.52;BreakContact();return true;
    }
private:
    static constexpr std::uint32_t Entered=32u,Measurer=64u,Carrier=128u,Count=256u,Question=512u,Inland=1024u;
    std::uint32_t Record=0;
    EPlate Holding=EPlate::None;
    double Still=0.,Blink=0.,Lock=0.;
};
}
