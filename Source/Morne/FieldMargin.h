#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#define LEMURIA_STRAND_LETTER 1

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

// Two loose notes, not additional photographs. In each, a second sighting
// can change the question. Keep the answer or silence that preceded it.
// The open page, unlike the ink, doesn't survive a restart.
class FFieldMargin
{
    std::uint32_t Gate=0,Wrack=0;
    bool AtStrand=false;
    std::uint32_t Current() const {return AtStrand?Wrack:Gate;}
    static bool Load(std::uint32_t& Page,std::uint32_t Value)
    {
        if(Value>63 || (Value && !(Value&1u)) || ((Value>>2)&3u)==3 ||
           (Value>>4)==3 || ((Value>>4) && !(Value&2u)))return false;
        Page=Value;return true;
    }
public:
    std::uint32_t Bits() const {return Gate;}
    std::uint32_t StrandBits() const {return Wrack;}
    bool Any() const {return Gate || Wrack;}
    bool Open() const {return Current()!=0;}
    bool Restore(std::uint32_t Value){return Load(Gate,Value);}
    bool RestoreStrand(std::uint32_t Value){return Load(Wrack,Value);}
    void Note(bool Feeding){AtStrand=false;Gate|=Feeding?3u:1u;}
    void Strand(bool Sifting){AtStrand=true;Wrack|=Sifting?3u:1u;}
    int Card() const
    {
        const auto Data=Current();
        return (AtStrand?17:10)+((Data&2u)?1+int((Data>>2)&3u):0);
    }
    int Sent() const {return int((Current()>>(Current()&2u?4:2))&3u);}
    bool Reply(int Choice)
    {
        auto& Data=AtStrand?Wrack:Gate;
        if(!Data || Sent() || (Choice!=1 && Choice!=2))return false;
        Data|=std::uint32_t(Choice)<<(Data&2u?4:2);return true;
    }
};
}
