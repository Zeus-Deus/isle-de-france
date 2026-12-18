// Portable test of native settings. Recorded takes and browser controls use unity.
#include <cassert>
#include <cmath>
#include <cstdio>
#if __has_include("ShorePreferences.h")
#include "ShorePreferences.h"
#endif

int main()
{
#if !__has_include("ShorePreferences.h")
    std::puts("No adjustable native volume or look response");return 1;
#else
    Shore::FPreferences P;
    assert(P.Gain()==1.f && P.Look()==1.f && P.Volume()==100);
    for(int V=1;V<=100;V++)
    {
        P.SetVolume(V);
        assert(std::abs(P.Gain()-V/100.f)<.00001f);
        P.Mute();assert(P.Volume()==0 && P.Gain()==0.f);
        Shore::FPreferences Loaded;
        Loaded.Restore(P.Volume(),P.Audible(),P.Sensitivity());
        assert(Loaded.Gain()==0.f);Loaded.Mute();assert(Loaded.Volume()==V);
    }
    P.SetVolume(37);P.SetVolume(0);P.Mute();assert(P.Volume()==37);
    for(int N=25;N<=300;N+=5)
    {
        P.SetSensitivity(N);
        assert(std::abs(P.Look()-N/100.f)<.00001f && P.Volume()==37);
    }
    P.Restore(-1,500,0);assert(P.Gain()==1 && P.Look()==1);
    P.Restore(0,-2,600);assert(!P.Gain() && P.Look()==1);P.Mute();assert(P.Gain()==1);
    P.Restore(64,28,133);assert(P.Volume()==64 && P.Look()==1);P.Mute();P.Mute();assert(P.Volume()==64);
    P.Restore(0,14,25);assert(!P.Gain() && P.Look()==.25f);P.Mute();assert(P.Volume()==14);
    P={};assert(P.Gain()==1 && P.Look()==1 && P.Audible()==100);
    std::puts("Native preferences: gain, mute, saved values, look range and reset passed");
#endif
}
