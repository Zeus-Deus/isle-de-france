#pragma once
#include "CoreMinimal.h"

class UAudioComponent;
class USoundWaveProcedural;

/** Render the same stereo PCM in play and fixed-step review, without an external DAW. */
class FShoreSound
{
public:
    bool Start(UAudioComponent* Component,bool Offline);
    void Update(float Ground, float Pace, double Yaw, int32 Steps, bool Enabled);
    void Paint(int32 Frames, TArray<int16>& Out);
    static bool WriteWave(const FString& Path,const TArray<int16>& Samples);
private:
    TArray<uint8> Samples[4];
    TWeakObjectPtr<USoundWaveProcedural> Wave;
    TWeakObjectPtr<UAudioComponent> Bus;
    int64 Cursor=0;
    int32 StepIndex=0,Contact=-1,Sample=0;
    float Pan=0, Distance=.4f, Gust=.2f, Mix=1.f, Impact=0;
    float AimPan=0,AimDistance=.4f,AimGust=.2f,AimMix=1.f;
    float Read(int32 Track,int64 Index,int32 Channel) const;
};
