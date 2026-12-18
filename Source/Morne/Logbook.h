#pragma once
#include <algorithm>
#include <cmath>

namespace Lemuria
{
// Only the sequence of accepted observations survives a reload. A hand pose,
// an in-flight shutter or a transient gap in the silt never does.
class FLogbook
{
public:
    bool Open=false;
    int Spread() const { return Page; }
    int Count() const { return Observations; }
    bool Exposed(int Id) const { return Id>=0 && Id<Observations; }
    int Station() const { return Mounted; }
    bool AtCamera() const { return Mounted>=0; }
    bool Stable() const { return AtCamera() && StillTime>=.315; }
    int LastPage() const { return Observations+1; }
    void ResetHands() { Mounted=-1; StillTime=0; Open=false; }
    bool Restore(int Count)
    {
        if(Count<0 || Count>2) return false;
        Observations=Count;Page=Count>0?Count+1:0;ResetHands();return true;
    }
    void Read()
    {
        if(AtCamera()) ResetHands();
        else Open=!Open;
    }
    void Next(int Dir=1)
    {
        if(Open) Page=(Page+(Dir<0?LastPage():1))%(LastPage()+1);
    }
    bool Mount(int Id,bool InReach)
    {
        if(!InReach || Open || AtCamera() || Id<0 || Id>1 || Id>Observations)return false;
        Mounted=Id;StillTime=0;return true;
    }
    bool Settle(double Seconds,double YawError,double PitchError,double Shake)
    {
        const bool Clean=AtCamera() && std::abs(YawError)<(Mounted==0?6.2:3.3) &&
            std::abs(PitchError)<(Mounted==0?3.4:2.1) && std::abs(Shake)<6.0;
        StillTime=Clean?std::min(.6,StillTime+std::clamp(Seconds,0.,.07)):0.;
        return Stable();
    }
    bool Shutter(int Id,double Gap=0)
    {
        if(!Stable() || Id!=Mounted || (Id==1 && !(Gap>.54)))return false;
        Observations=std::max(Observations,Id+1);
        Page=LastPage();ResetHands();return true;
    }
private:
    int Observations=0, Page=0, Mounted=-1;
    double StillTime=0;
};
}
