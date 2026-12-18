#include "Swimmer.h"
#include "Channel.h"
#include <cassert>
#include <cstdio>
#include <type_traits>

// A trough below datum is still a free surface. Plunge and the last rung
// need to agree on it even in the middle of a rising wave.
template<class Swimmer,class Channel> int Check()
{
    if constexpr(!std::is_invocable_v<decltype(&Swimmer::Enter),Swimmer&,double,double,double,double,bool,double>)
    {
        std::fputs("entering by height above datum, not the current free surface\n",stderr);
        return 1;
    }
    else
    {
        int Cases=0;
        for(int I=-60;I<=60;++I)
        {
            const double Crest=I*.01;
            const double Sight=Channel::Seat(0.).EyeZ+Channel::Flotation(0.,Crest);
            Swimmer Air,Sea;
            assert(Air.Enter(-500.,-745.,Sight*.01,120.,true,Crest));
            assert(!Air.Wet && Air.Surface==Crest && std::abs(Sight*.01-Crest-.162)<.00001);
            assert(Sea.Enter(-500.,-745.,Crest-.07,120.,true,Crest) && Sea.Wet);
            assert(Channel::Flotation(1.6,Crest)==0.);
            for(int Rate:{15,24,28,40,60,90,120})
            {
                const double Dt=1./Rate;
                double Now=0.,Prev=Sight;
                while(Now<1.6)
                {
                    Now+=Dt;const double T=Now/Lemuria::FBoarding::Period;
                    const double At=Channel::Seat(T).EyeZ+Channel::Flotation(T,Crest+.04*std::sin(3.*Now));
                    assert(std::abs(At-Prev)<310.*Dt);Prev=At;
                }
                ++Cases;
            }
        }
        std::printf("Crest-relative entries and continuous ladder height: %d\n",Cases);
        return 0;
    }
}
int main(){return Check<Lemuria::FSwimmer,Lemuria::FChannel>();}
