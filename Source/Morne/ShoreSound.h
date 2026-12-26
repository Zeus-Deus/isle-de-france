#pragma once
#include "CoreMinimal.h"
#include "Rill.h"
#include "IntakeAudio.h"
#include "BrakeAudio.h"
#include "WindAudio.h"
#include "CanopyAudio.h"

class UAudioComponent;
class USoundWaveProcedural;

/** Render the same stereo PCM in play and fixed-step review, without an external DAW. */
class FShoreSound
{
public:
    bool Start(UAudioComponent* Component,bool Offline,bool Expedition,float Gain);
    void Update(float Ground,float Pace,double Yaw,int32 Steps,float Gain,double Inland,bool Climbing,float Airspeed);
    void Ocean(float Distance,float Board,float Throttle,float Revs,float Speed,float Slam,float Side,float Under,bool Regulator);
    void Refuge(float Fall, float Pipes, float Inside, float Air, float Bias);
    Lemuria::FRill Rill;
    Lemuria::FIntakeAudio Intake;
    Lemuria::FBrakeAudio BrakeSound;
    Lemuria::FWindAudio WindSound;
    Lemuria::FCanopyAudio CanopySound;
    void Skiff(int32 Slot);
    void Seal(int32 Slot);
    void BeginResponse();
    void EndResponse(){ResponseAt=-1;}
    int32 ResponseSample() const {return ResponseAt;}
    void Paint(int32 Frames, TArray<int16>& Out);
    void Handle(int Action);
    void Rig(int32 Slot);
    static bool WriteWave(const FString& Path,const TArray<int16>& Samples);
private:
    enum { IdleTrack=9,DriveTrack,HullTrack,UnderTrack,GasTrack,KitTrack,
        FallTrack,SiphonTrack,CourtTrack,SealTrack,ReplyTrack,TrackCount };
    int32 ResponseAt=-1;
    TArray<uint8> Samples[TrackCount];
    bool Upland=false;
    // Independent contact and gear voices let hardware continue ringing
    // after a boot lands; no looping or retrigger at a zone boundary.
    struct FCue
    {
        int32 Track=-1,Start=0,Length=0,At=0;
        float Gain=0,Bias=0;
    } Foley[4],Kit[6],Hardware[8];
    int32 KitTail=0,SealTail=0;
    struct FFade
    {
        float Value=0,Aim=0,Delta=0;
        int32 Left=0;
        void To(float Target,int32 Frames);
        void Advance();
        bool Audible() const { return Value!=0.f || Aim!=0.f; }
    } Wet,Gas,IdleGain,DriveGain,Wash,Draft,Cover,Bearing;
    FFade Debris,Draw,Roof,ClearAir,BankPan;
    struct FLoop
    {
        double Frame=0;
        FFade Pitch;
        void Tune(float Rate,bool Silent);
        void Advance(int32 Length);
    } Neutral,Loaded;
    float Loop(int32 Track,double Frame,int32 Channel) const;
    void AdvanceBoat();
    bool Boat=false;
    int32 Starter=0;
    float Strike=0,Slap=0;
    int32 BreathFrame=0;
    bool Afloat=false;
    float Shade[2]={},Deep[2]={};
    float OuterShade[2]={},OuterDeep[2]={};
    int32 Voice=0,HandIndex=0;
    void Cue(int32 Track,int32 Slot,float Level,float Bias=0.f);
    float Wood=0,Wind=0,AimWood=0,AimWind=0,Range=0,AimRange=0;
    float Sail=0,AimSail=0;
    TWeakObjectPtr<USoundWaveProcedural> Wave;
    TWeakObjectPtr<UAudioComponent> Bus;
    int64 Cursor=0;
    int32 Gesture=0, GestureSample=0;
    float Fibre=0;
    uint32 Salt=0x94ec9f3u;
    float Detail();
    int32 StepIndex=0,Foot=0,Contact=-1,Sample=0;
    float Pan=0, Distance=.4f, Gust=.2f, Mix=1.f, Impact=0;
    float AimPan=0,AimDistance=.4f,AimGust=.2f,AimMix=1.f;
    float Read(int32 Track,int64 Index,int32 Channel) const;
};
