#pragma once
#include <algorithm>

namespace Shore
{
// Device preferences are independent of logbook progress and survey input.
class FPreferences
{
public:
    int Volume() const { return Muted ? 0 : Level; }
    int Audible() const { return Level; }
    int Sensitivity() const { return Speed; }
    float Gain() const { return Volume()/100.f; }
    float Look() const { return Speed/100.f; }
    void Mute() { Muted=!Muted; }
    void SetVolume(int Percent)
    {
        Muted=Percent<=0;
        if(!Muted)Level=std::min(Percent,100);
    }
    void SetSensitivity(int Percent) { Speed=std::clamp(Percent,25,300); }
    void Restore(int SavedVolume,int LastAudible,int SavedSpeed)
    {
        Level=LastAudible>=1 && LastAudible<=100 ? LastAudible:100;
        SetVolume(SavedVolume>=0 && SavedVolume<=100 ? SavedVolume:100);
        SetSensitivity(SavedSpeed%5==0 && SavedSpeed>=25 && SavedSpeed<=300 ? SavedSpeed:100);
    }
private:
    int Level=100,Speed=100;
    bool Muted=false;
};
}
