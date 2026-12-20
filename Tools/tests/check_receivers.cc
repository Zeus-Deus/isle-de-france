#include "Shares.h"
#include <cassert>
#include <cstdio>

// Four independent pools, not a bespoke sequence fired on the player's arrival.
int main()
{
    using namespace Lemuria;
    FShares S;
    S.Tick(43.2,true);
    assert(S.Index()==3 && S.Flowing() && S.Destination()==EShare::Ward);
#ifndef LEMURIA_LIVE_VESSELS
    assert(false && "the bypass can pay the ward without a single drop reaching its receiver");
#else
    const auto Ward=EShare::Ward,Repair=EShare::Menders;
    auto sample=[](FShares& Meter,int Rate,double Duration,bool Feed=true){
        for(int I=0;I<int(std::llround(Duration*Rate));++I)Meter.Tick(1./Rate,Feed);
    };
    for(int Rate:{15,24,30,40,60,90,120,165})
    {
        FShares A;
        assert(A.Fluid(Ward)<.85 && A.Fluid(Repair)<.85);
        assert(A.Fork()==79. && A.Flux()==0.);
        double Peak=0.,Jar=0.,F=79.;
        for(int I=0;I<Rate*46;++I)
        {
            const double T=1./Rate;
            A.Tick(T,true);A.Watch(T,true,true);
            for(int J=0;J<4;++J)
            {
                assert(A.Fluid(EShare(J))>=.741 && A.Fluid(EShare(J))<=.914);
                assert(A.Stir(EShare(J))>=0. && A.Stir(EShare(J))<=1.);
            }
            assert(A.Flux()>=0. && A.Flux()<=1. && A.Fork()>=0. && A.Fork()<=79.);
            assert(std::abs(A.Bowl()-Jar)<2.1*T+.02 && std::abs(A.Fork()-F)<205.*T+2.);
            Jar=A.Bowl();F=A.Fork();
            if(A.Flux()>0. && A.Index()==3)
            {
                assert(A.Diverting() && F==0.);
                assert(A.Stir(Repair)<.001);
                Peak=std::max(Peak,A.Stir(Ward));
            }
            if(I<Rate*44)assert(!A.Seen());
        }
        assert(A.Landed() && A.Seen() && Peak>.98 && A.Stir(Ward)>0.);
        assert(A.Fluid(Ward)>A.Fluid(Repair)+.09 && A.Count(Ward)==2 && !A.Count(Repair));
        FShares Quiet=A,Corrected=A;
        assert(Corrected.Endorse(EReceipt::NameBoth));
        assert(Quiet.Endorse(EReceipt::KeepQuiet));
        assert(Corrected.Diverting() && Quiet.Diverting());
        sample(Corrected,Rate,41.);sample(Quiet,Rate,41.);
        assert(Corrected.Index()==3 && Corrected.Flowing() && !Corrected.Diverting() && Corrected.Fork()==79.);
        assert(Quiet.Diverting() && Quiet.Fork()==0.);
        assert(Corrected.Stir(Repair)>.99 && Corrected.Stir(Ward)<.001);
        auto Lost=Corrected;
        sample(Lost,Rate,8.,false);assert(Lost.Pending() && !Lost.Count(Repair) && Lost.Abandoned()==1);
        sample(Corrected,Rate,8.);sample(Quiet,Rate,8.);
        assert(Corrected.Count(Repair)==1 && !Corrected.Pending());
        assert(Corrected.Fluid(Repair)>Quiet.Fluid(Repair)+.05 && Corrected.Fluid(Ward)<Quiet.Fluid(Ward));
        assert(!Quiet.Pending() && Quiet.Count(Ward)==4);
        FShares Bulk;Bulk.Tick(46.,true);
        for(int I=0;I<4;++I)assert(std::abs(Bulk.Fluid(EShare(I))-A.Fluid(EShare(I)))<1.e-6);
        sample(A,Rate,96.);Bulk.Tick(96.,true);
        for(int I=0;I<4;++I)assert(std::abs(Bulk.Fluid(EShare(I))-A.Fluid(EShare(I)))<1.e-6);
    }
    std::puts("Full physical fork before flow, isolated impacts, diverging levels and interruption verified.");
#endif
}
