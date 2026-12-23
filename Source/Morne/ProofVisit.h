#pragma once
#include <cstdint>
#define LEMURIA_PROOF_VISIT 1

namespace Lemuria
{
// Remember an interpretation, not the pose of a public instrument. A later
// visitor can find the glass the other way round. Nobody needs to sign for it.
class FProofVisit
{
public:
    enum class ECard : std::uint8_t
    {
        Window,Socks,Table,Under,Apart,Backwards,Match,Duty,SecondLook,Bed,Blank,Copy
    };
    bool Seen() const {return Record&1u;}
    bool Compared() const {return Record&2u;}
    bool Right() const {return Record&4u;}
    bool Mistaken() const {return Record&8u;}
    bool KnowsDuty() const {return Record&16u;}
    bool Confided() const {return Record&32u;}
    int Sent() const {return int(Record>>6);}
    std::uint32_t Bits() const {return Record;}
    bool Restore(std::uint32_t Word)
    {
        FProofVisit V;V.Record=Word;
        if(!Word || (V.Right() && !V.Compared()) || (V.Mistaken() && !(V.Seen() && V.Compared())) ||
           (V.KnowsDuty() && !(V.Right() && V.Seen())) || (V.Confided() && !V.KnowsDuty()) ||
           V.Sent()>2 || (V.Sent() && !V.Confided()))return false;
        Record=Word;return true;
    }
    bool Loaf()
    {
        if(Seen())return false;
        Record|=1u;return true;
    }
    bool Glass(bool NumberOut)
    {
        if(KnowsDuty() || (Compared() && Right()==NumberOut))return false;
        Record=(Record&~4u)|(NumberOut?6u:2u);return true;
    }
    bool Ask()
    {
        if(!Seen() || !Compared() || Confided())return false;
        if(KnowsDuty())Record|=32u;
        else if(Right())Record|=16u;
        else if(!Mistaken())Record|=8u;
        else return false;
        return true;
    }
    bool Send(int Choice)
    {
        if(!Confided() || Sent() || (Choice!=1 && Choice!=2))return false;
        Record|=std::uint32_t(Choice)<<6;return true;
    }
    ECard Card(bool MetOren) const
    {
        if(Sent())return Sent()==1?ECard::Blank:ECard::Copy;
        if(Confided())return ECard::Bed;
        if(KnowsDuty())return Mistaken()?ECard::SecondLook:ECard::Duty;
        if(!Seen())return Compared()?ECard::Under:MetOren?ECard::Socks:ECard::Window;
        if(!Compared())return ECard::Table;
        if(Right())return ECard::Match;
        return Mistaken()?ECard::Backwards:ECard::Apart;
    }
private:
    std::uint32_t Record=0;
};

// The bakery's small roll is separate from the water register. The last two
// leaves are the visitor's counterfoils, not words Iri heard through a wall.
struct FProofLine {const char *Name,*Words,*Foot;};
inline constexpr FProofLine ProofLines[]={
    {"IRI","Mind the peel. I turn them over to see who gets the heel. Want a look?","FACE IRI   /   E TO ASK"},
    {"IRI","Oren sent you? He's had those socks on his feet for a week. Look under this one before it goes up.","FACE IRI   /   E TO ASK"},
    {"IRI","Two dents and a little tear. Your sister left a picture at the copy bench. Past the drying room, under the blue glass.","E   /   ANOTHER LOOK"},
    {"IRI","You've seen the copy. Now look underneath. See how the small tooth drags when I lift it?","E   /   TURN THE LOAF"},
    {"MY NOTE","The deep dent is on the other side. Is this even the same stamp?","E   /   ASK IRI"},
    {"IRI","I did that too. Turn the glass on the brass pin. Can you read the number without a mirror?","COPY BENCH   /   WEST"},
    {"MY NOTE","Both dents fit. The tear beside the little one isn't in the old picture.","E   /   WHOSE MARK IS IT?"},
    {"IRI","The stamp goes to whoever sits up with the ward. I bent that tooth the first night I took it. Your picture's older.","E   /   WHO DID ADA SIT WITH?"},
    {"IRI","There. Now you can see where I bent the tooth. It's not a name. The stamp goes to whoever takes the night watch.","E   /   WHO DID ADA SIT WITH?"},
    {"IRI","Ada sat with my mother. Mum talked to her all night in the dark, thinking it was me. Should I send Mum the print?","TWO COPIES   /   ONE FOR THE WARD?"},
    {"MY COUNTERFOIL","Left the second sheet blank. Iri can tell her mother in her own time.","HELD   /   NO NAME"},
    {"MY COUNTERFOIL","One print for the bed by the window. No name on the outside. A corner folded over, the way Ada did it.","WARD   /   BY HAND"}
};
static_assert(sizeof(ProofLines)/sizeof(FProofLine)==int(FProofVisit::ECard::Copy)+1);
}
