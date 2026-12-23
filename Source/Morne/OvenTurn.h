#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#define LEMURIA_OVEN_TURN 1

namespace Lemuria
{
// The window bell calls the next household. Iri checks the loaf before
// letting it go. A second look is a courtesy, never another delivery.
class FOvenTurn
{
public:
    static constexpr double Span=9.18,Notice=1.28,Greeting=1.12;
    bool Busy() const {return Age<Span;}
    bool Invited() const {return Busy() && Showing;}
    bool LongWay() const {return Detour;}
    std::uint64_t Checks() const {return Count;}
    double Phase() const {return Busy() && Age>0.?Age/Span:0.;}
    bool Free() const {return Age>=Rest && Wait<0.;}
    bool Ask()
    {
        if(!Free())return false;
        Showing=true;Age=-Greeting;return true;
    }
    void Ring(bool Around)
    {
        // Finish the present lift and let the bread settle on the board.
        Wait=std::max(Notice,Rest-Age);QueuedLong=Around;
    }
    void Advance(double Seconds)
    {
        if(!(Seconds>0.) || !std::isfinite(Seconds))return;
        if(Wait>=0.)
        {
            if(Wait>Seconds+1.e-10)Wait-=Seconds;
            else
            {
                Seconds=std::max(0.,Seconds-Wait);Wait=-1.;Age=0.;
                Detour=QueuedLong;Showing=false;++Count;
            }
        }
        Age=std::min(Rest,Age+Seconds);
    }
private:
    static constexpr double Rest=Span+1.24;
    std::uint64_t Count=0;
    double Age=Rest,Wait=-1.;
    bool Showing=false,QueuedLong=false,Detour=false;
};
}
