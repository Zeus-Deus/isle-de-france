// The last step toward a ladder is frequently a half-turn, not a forward stride.
#include "Footing.h"
#include <cassert>
#include <cstdio>
#include <type_traits>
template<class T,class=void>struct FExercise
{
    static int Run(){std::puts("no supported turn from the fitted stance");return 1;}
};
template<class F>struct FExercise<F,std::void_t<decltype(&F::TurnToRail)>>
{
static int Run()
{
    for(int Rate:{15,24,28,30,60,120})
    {
        double Gap=100.,Speed=0.,Slip=0.;int Samples=0;
        for(int Trial=-180;Trial<=180;Trial+=5)
        {
            F Deck;Deck.Place(-52.,-30.,Trial);
            if(Trial==-135)
            {
                Deck.Soles[0]={-57.8,-21.7,16.5,-145.3};
                Deck.Soles[1]={-44.7,-36.9,16.5,-133.3};
            }
            auto L=Deck.Soles[0],R=Deck.Soles[1];
            for(int I=1;I<=int(.74*Rate)+2;++I)
            {
                auto A=Deck.TurnToRail(0,I/(Rate*.74)),B=Deck.TurnToRail(1,I/(Rate*.74));
                assert(!A.Moving || !B.Moving);
                auto Track=[&](typename F::FToe P,typename F::FToe Q)
                {
                    const double D=std::hypot(P.X-Q.X,P.Y-Q.Y,P.Z-Q.Z);
                    Speed=std::max(Speed,D*Rate);if(!P.Moving && !Q.Moving)Slip=std::max(Slip,D);
                    assert(Q.Z>=16.49 && Q.Z<=24.01 && std::abs(Q.X+52.)<28. && std::abs(Q.Y+30.)<28.);
                };
                Track(L,A);Track(R,B);++Samples;
                Gap=std::min(Gap,std::hypot(A.X-B.X,A.Y-B.Y));L=A;R=B;
            }
            assert(std::abs(L.X+41.9)<1.e-5 && std::abs(R.X+62.1)<1.e-5 && L.Y==-30. && R.Y==-30.);
        }
        std::printf("%dHz %d poses spacing %.2f speed %.2f slip %.4f\n",Rate,Samples,Gap,Speed,Slip);
        assert(Gap>14.9 && Speed<410. && Slip<.001);
    }
    return 0;
}
};
int main(){return FExercise<Lemuria::FFooting>::Run();}
