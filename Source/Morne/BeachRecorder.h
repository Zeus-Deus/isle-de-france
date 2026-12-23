#pragma once
#include "CoreMinimal.h"

class ABeachWalker;
class APlayerController;
class UGameViewportClient;
class FShoreLinear;

/** Opt-in fixed frame review. Normal play never pays viewport readback cost. */
class FBeachRecorder
{
public:
    explicit FBeachRecorder(ABeachWalker* Player);
    ~FBeachRecorder();
    void Prepare();
    bool Camera(float Dt, APlayerController& Controller);
    void AfterDraw();
    void Close();
    bool Capturing() const {return bRecord;}
    bool CanStudy() const {return bRecord && !bBench && !bFinished;}
    int32 CurrentFrame() const {return Frame;}
    const FString& TakePath() const {return Output;}
private:
    void Pose(const FString& Name);
    void Drive(APlayerController& PC);
    void VisitCity(APlayerController& PC,double T);
    void Finish();
    void Fail(const FString& Why);
    ABeachWalker* Walker;
    TWeakObjectPtr<UGameViewportClient> Client;
    TSharedPtr<FShoreLinear,ESPMode::ThreadSafe> Linear;
    FDelegateHandle DrawHandle;
    int32 Frame=0, Warm=0, Steady=0, Length=1, Rate=30, WarmTarget=96, NumMeshes=0;
    FIntPoint Size=FIntPoint::ZeroValue;
    FString Output, Route, Rows, Key=TEXT("Idle");
    bool bRecord=false,bFinished=false,bRaw=false,bInput=false,bBench=false;
    TArray<int16> Mix;
    FString Footing;
    FString Scramble;
    FString Sighting;
    FString Flight;
    FString Passage;
    FString Outfit;
    FString Dive;
    FString Gauge;
    FString Tide;
    int32 TideStage=0;
    double TideAt=0.,TideReadEnd=0.;
    // Closed loop on what the visitor can see; it only ever sends input.
    bool bCity=false,CityHeld=false;
    int32 CityStop=0;
    double CityAt=0.,CityLeg=0.,CityTurn=0.,CityTip=0.;
    bool SoundingTools=false;
    FString Life;
    double LastTime=0, LastWarmTime=-1, BenchStart=0;
};
