// The carrier can be wrong. Neither a photograph nor a loaf identifies Ada.
#include "ExpeditionState.h"
#include <cassert>
#include <cstdio>
#include <cstring>

int main()
{
#ifndef LEMURIA_PROOF_VISIT
    assert(false && "Iri has no way to dispute a backwards print");
#else
    using namespace Lemuria;
    using Card=FProofVisit::ECard;
    int Trials=0;
    for(bool BreadFirst:{false,true})for(bool Mistake:{false,true})for(bool Mended:{false,true})
    for(bool Spoken:{false,true})for(int Report:{0,1,2})
    {
        FExpeditionState A;assert(!A.RestoreProof(1));A.RestoreSaved(2,true,EDryGardenState::Closed);
        assert(!A.RestoreProof(1));assert(A.Shift.Ledger.Enter());
        if(Mended)assert(A.Ward.Mend() && A.Ward.Ask());
        const auto Ward=A.WardBits(),City=A.CityBits();
        auto& V=A.Proof;
        assert(!V.Bits() && !V.Ask() && !V.Send(1));
        assert(V.Card(Mended)==(Mended?Card::Socks:Card::Window));
        if(BreadFirst)
        {
            assert(V.Loaf() && !V.Loaf() && V.Card(Mended)==Card::Table);
            assert(!V.Ask() && V.Glass(!Mistake));
        }
        else
        {
            assert(V.Glass(!Mistake) && !V.Glass(!Mistake));
            assert(!V.Ask() && V.Card(Mended)==Card::Under);
            assert(V.Loaf());
        }
        assert(!V.KnowsDuty() && !V.Send(2));
        if(Mistake)
        {
            assert(V.Card(Mended)==Card::Apart && V.Ask() && !V.Ask());
            assert(V.Card(Mended)==Card::Backwards && !V.KnowsDuty());
            FExpeditionState B=A;B.Proof={};assert(B.RestoreProof(V.Bits()));
            assert(B.Proof.Mistaken() && !B.Proof.Right() && B.Proof.Glass(true));
            V=B.Proof;
        }
        assert(V.Card(Mended)==Card::Match && V.Right() && !V.Send(1));
        assert(V.Glass(false) && !V.Right() && V.Glass(true));
        assert(V.Ask() && V.KnowsDuty() && !V.Confided() && !V.Send(2));
        assert(V.Card(Mended)==(Mistake?Card::SecondLook:Card::Duty));
        assert(!V.Glass(false) && V.Right());
        if(Spoken)
        {
            assert(V.Ask() && !V.Ask() && V.Confided());
            assert(V.Card(Mended)==Card::Bed && !V.Send(0) && !V.Send(3));
            if(Report)
            {
                assert(V.Send(Report) && !V.Send(Report) && !V.Send(3-Report));
                assert(V.Card(Mended)==(Report==1?Card::Blank:Card::Copy));
            }
        }
        assert(V.Mistaken()==Mistake && V.Sent()==(Spoken?Report:0));
        assert(A.CityBits()==City && A.WardBits()==Ward && !A.Told());
        FExpeditionState Cold;Cold.RestoreSaved(2,true,EDryGardenState::Closed);
        assert(Cold.RestoreCity(City) && (!Ward || Cold.RestoreWard(Ward)));
        assert(Cold.RestoreProof(A.ProofBits()) && Cold.ProofBits()==V.Bits());
        assert(Cold.Proof.Card(Mended)==V.Card(Mended));
        const auto Bits=V.Bits();
        for(unsigned I=0;I<1024;++I)
        {
            const bool Seen=I&1u,Sheet=I&2u,Right=I&4u,Wrong=I&8u,Watch=I&16u,Bed=I&32u;
            const unsigned Sent=I>>6;
            const bool Legal=I && (!Right || Sheet) && (!Wrong || (Sheet && Seen)) &&
                (!Watch || (Right && Seen)) && (!Bed || Watch) && (!Sent || (Sent<=2 && Bed));
            auto T=Cold;assert(T.RestoreProof(I)==Legal && T.ProofBits()==(Legal?I:Bits));
        }
        Cold.RestoreObservations(2);assert(!Cold.ProofBits());++Trials;
    }
    assert(std::strstr(ProofLines[int(Card::Socks)].Words,"Oren"));
    assert(std::strstr(ProofLines[int(Card::Backwards)].Words,"brass"));
    assert(std::strstr(ProofLines[int(Card::Bed)].Words,"mother"));
    assert(std::strcmp(ProofLines[int(Card::Duty)].Words,ProofLines[int(Card::SecondLook)].Words));
    std::printf("%d ways to hear the night watch. A backwards reading is recoverable.\n",Trials);
#endif
}
