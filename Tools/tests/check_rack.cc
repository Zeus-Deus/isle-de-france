#include <cassert>
#include <cstdio>
#include <fstream>
#include <vector>
#include "Crew.h"
#if __has_include("Outfit.h")
#include "Outfit.h"
#endif

// No player can dress while steering, climb ashore wearing the bottle, or
// mysteriously start with a fresh supply on returning to the same ladder.
int main(int argc,char** argv)
{
#if !__has_include("Outfit.h")
    (void)argc;(void)argv;std::fputs("no transferable cylinder on the passenger\n",stderr);return 1;
#else
    using namespace Lemuria;using E=FCrew::EState;
    assert(argc==4);
    std::ifstream Bed(argv[1],std::ios::binary),Sea(argv[2],std::ios::binary),Rock(argv[3],std::ios::binary);
    std::vector<unsigned char> bed((std::istreambuf_iterator<char>(Bed)),{}),cap((std::istreambuf_iterator<char>(Sea)),{}),stone((std::istreambuf_iterator<char>(Rock)),{});
    FPilotChart C;FFetch Waves;assert(C.Bind(bed.data(),bed.size())&&Waves.Bind(cap.data(),cap.size())&&C.BindRocks(stone.data(),stone.size()));
    for(int Rate:{15,24,28,60,120})
    {
        double T=0.,D=1./Rate;FCrew P;auto& K=P.Kit;
        auto Run=[&](double Seconds,bool Here=true)
        {
            for(int I=0;I<std::round(Seconds*Rate);++I)
            {
                auto Before=P;P.Tick(C,Waves,T,D,0.,0.,Here);T+=D;
                if(!Here)assert(K.Time==Before.Kit.Time && Before.X==P.X && Before.Y==P.Y);
                if(P.State==E::Deck)assert(FBoarding::Inside(P.X,P.Y));
                assert(K.Time>=0. && K.Time<=FOutfit::Length && std::abs(K.Time-Before.Kit.Time)<=D*1.25);
                assert(std::hypot(P.X-Before.X,P.Y-Before.Y)<=D*106.);
                if(K.Busy())assert(!P.Dress()&&!P.Stop()&&!P.Start()&&!P.ReadCase(2)&&!P.Seek(FCrew::EStop::Rail)&&!P.Ashore(C));
            }
        };
        assert(!P.Dress());P.State=E::Deck;P.Hull.Rider=1.;P.X=-8.5;P.Y=29.2;P.Z=16.5;
        assert(!P.Dress());assert(P.Seek(FCrew::EStop::Bottle));Run(4.);
        assert(!P.Walking()&&P.Range(-80.2,-11.5)<.2 && !K.Worn());
        assert(P.Dress());Run(3.12);assert(K.Busy());Run(1.3,false);assert(K.Busy());Run(11.);
        assert(K.Worn() && !K.Busy() && P.Range(-73.5,6.8)<.2);
        assert(!P.Seek(FCrew::EStop::Wheel) && !P.Seek(FCrew::EStop::Case));
        assert(P.Seek(FCrew::EStop::Rail));Run(2.);assert(!P.Walking() && !P.Ashore(C));
        assert(!P.Dress() && P.Seek(FCrew::EStop::Bottle));Run(2.1);
        assert(P.Range(-73.5,6.8)<.1 && P.Dress());Run(1.);Run(.55,false);Run(12.);
        assert(!K.Busy() && !K.Worn() && K.Time==0. && P.Range(-80.2,-11.5)<.1);
        assert(P.Seek(FCrew::EStop::Wheel));Run(3.);assert(P.Start());Run(3.1);assert(P.Running() && !P.Dress());
        std::printf("%d Hz, %0.2fs: reversible rack transfer, handback holds and helm restored\n",Rate,T);
    }
#endif
}
