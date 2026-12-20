#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace Lemuria
{
// Only the observer knows where the lens is pointing. Never put this
// information into the animal's behaviour or freeze it for a better view.
class FRailWatch
{
    double Still=0.,Memory=0.;
public:
    void Tick(double Seconds,double Range,double Dot,bool Clear,double Speed,bool Catch)
    {
        if(!std::isfinite(Seconds+Range+Dot+Speed) || Seconds<=0.){Still=Memory=0.;return;}
        Memory=std::max(0.,Memory-Seconds);
        if(!Clear || Range<.30 || Range>2.65 || Dot<.99 || Speed<0. || Speed>.18)
        {
            Still=0.;return;
        }
        // Catching one in passing isn't the same as watching the hunt.
        if(Catch && Still>=.22)Memory=6.;
        Still=std::min(1.5,Still+std::min(Seconds,.07));
    }
    bool Ready() const {return Still>=.86;}
    bool Strike() const {return Memory>0.;}
};

// A loose note, not a third photograph. The first pair of answers belongs
// to the repair, the second to the hunt. Preserve the earlier words even
// when the second observation is made before the first exposure.
class FFieldMargin
{
    std::uint32_t Data=0;
public:
    std::uint32_t Bits() const {return Data;}
    bool Restore(std::uint32_t Value)
    {
        if(Value>63 || (Value && !(Value&1u)) || ((Value>>2)&3u)==3 ||
           (Value>>4)==3 || ((Value>>4) && !(Value&2u)))return false;
        Data=Value;return true;
    }
    void Note(bool Feeding){Data|=Feeding?3u:1u;}
    int Card() const {return !(Data&2u)?10:11+int((Data>>2)&3u);}
    int Sent() const {return int((Data>>(Data&2u?4:2))&3u);}
    bool Reply(int Choice)
    {
        if(!Data || Sent() || (Choice!=1 && Choice!=2))return false;
        Data|=std::uint32_t(Choice)<<(Data&2u?4:2);return true;
    }
};
}
