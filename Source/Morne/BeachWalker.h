#pragma once
#include "Running.h"
#include "CoreMinimal.h"
#include "LowView.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/Pawn.h"
#include "ShorePreferences.h"
#include "SurveyRelay.h"
#include "BeachWalker.generated.h"

class UMaterialInstanceDynamic;
class UCameraComponent;
class UStaticMeshComponent;
class UAudioComponent;
class ADirectionalLight;
class APlayerController;
class FBeachRecorder;
class FFieldwork;
class FSpur;
class FDownwind;
class FSkiff;
class FShoreLinear;
class UGameViewportClient;
class FShoreSound;
class SShoreSettings;
class UTexture2D;
class USkyLightComponent;
class UExponentialHeightFogComponent;
namespace Shore {class FStepBath;}

UCLASS()
class MORNE_API AMorneGameMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    AMorneGameMode();
};

UCLASS()
class MORNE_API ABeachWalker : public APawn
{
    GENERATED_BODY()
public:
    ABeachWalker();
    virtual void BeginPlay() override;
    virtual void Tick(float Seconds) override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void CalcCamera(float DeltaTime, FMinimalViewInfo& Out) override;
    virtual FRotator GetViewRotation() const override;

private:
    friend class FBeachRecorder;
    friend class FSurveyRelay;
    friend class FFieldwork;
    friend class FSpur;
    friend class FDownwind;
    friend class FSkiff;
    TSharedPtr<FFieldwork> Field;
    TSharedPtr<FSpur> Spur;
    TSharedPtr<FDownwind> Sail;
    TSharedPtr<FSkiff> Launch;
    int32 StreamWarm=0,StreamClean=0,PendingWork=0;
    void PrepareStream();
    void MonitorStream();
    bool StreamArmed=false;
    // PrepareStream can arm the next tick during this last off-clock pose.
    bool Rehearsal=false;
    TSharedPtr<ISurveyRelay> FieldRelay;
    FSurveyInput Remote;
    bool StreamMix=false;
    UPROPERTY() TObjectPtr<UCameraComponent> Lens;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Body;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Banks;
    UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Garments;
    TArray<uint8> Runup;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> SandSupport;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Sky;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Bank;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Water;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> WetPlate;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Visor;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Beach;
    UPROPERTY() TObjectPtr<UTexture2D> ImpressionPage;
    UPROPERTY() TObjectPtr<UTexture2D> WakePage;
    TSharedPtr<Shore::FStepBath> WakeGrid;
    int32 WakeTicks=0, WakeUploads=0, WakeClamps=0;
    float WakePeak=0.f;
    UPROPERTY() TObjectPtr<USkyLightComponent> Fill;
    UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> Haze;
    UPROPERTY() TObjectPtr<ADirectionalLight> Sun;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> SeaSkin;
    UPROPERTY() TObjectPtr<UAudioComponent> Atmos;
    TSharedPtr<FBeachRecorder> Recorder;
    TSharedPtr<FShoreLinear,ESPMode::ThreadSafe> StudyBuffer;
    TWeakObjectPtr<UGameViewportClient> StudyViewport;
    FDelegateHandle StudyHandle;
    int32 StudyTag=0;
    void RequestLightStudy();
    void FinishLightStudy();
    void CancelLightStudy();
    TSharedPtr<FShoreSound> Sound;
    FVector FlatVelocity = FVector::ZeroVector;
    FVector Eye = FVector::ZeroVector;
    Lemuria::FLowView LowView;
    FRotator Aim = FRotator(-5,-68,0);
    FRotator View = FRotator::ZeroRotator;
    bool InFrame(const FVector& Subject) const;
    float Height=159, Stride=0, Pace=0, DayAngle=11.4f, Sway=0, Clock=0;
    float Ground=0, Lean=0, Amount=1, Crouch=0;
    FVector Shift=FVector::ZeroVector; // body and eyes together, off the root, while getting up from a swim
    float SkyScale=1.13f;
    // A second marine layer separates the lower forest and vertical clefts.
    // Keep the eye-level beach clear; the background sky retains its own light.
    float SeaMist=.01255f;
    int32 Steps=0;
    bool FreezeSun=false;
    bool FocusLight=true;
    bool WetHistory=true, Wakes=true, Shoaling=true, Spectrum=true;
    bool RinseStones=true, BeachFoam=true, PlantSoles=true;
    bool Refract=true, Crossflow=true, RaisedSand=true;
    float ArmLag=0.f;
    Lemuria::FSprint Sprint;
    float Running=0.f,Moved=0.f;
    bool Hurried=false;
    bool Immerse=true, Wicking=true, StepLight=true;
    int32 RippleCount=0;
    bool FirstFrame=true;
    bool BodyLoaded=false;
    bool VisibleArms=true;
    Shore::FPreferences Preferences;
    int32 PictureDetail=100;
    bool Blur=true;
    void ApplyBlur();
    TSharedPtr<SShoreSettings> Options;
    TSharedPtr<class SPlaces> Chooser;
    UPROPERTY() TArray<TObjectPtr<UTexture2D>> MapPages;
    void OpenPlaces(APlayerController& PC);
    bool ChoosePlace(APlayerController& PC);
    void LoadPreferences();
    void SavePreferences() const;
    bool AdjustPreferences(APlayerController& PC);
    void ClosePreferences();
    void UpdateSound();
    bool CompareDirect=false;
    bool TraceFull=false, Study=false;
    int32 SkyUpdates=0, SkyWarm=0;
    bool RetainLaunchSky=false;
    int32 OmitCrown=0;
    void UpdateLightingProfile();
    bool Touring=false;
    double TourSeconds=0;
    void Arrive(bool Guided);
    void FollowShore(float Seconds, double Elapsed);
    void PrepareSand();
    void Stamp(int32 Leg);
    void ClearMarks();
    int32 PrintCount=0;
    TArray<FColor> PageCells;
    struct FFoot
    {
        FVector From=FVector::ZeroVector, To=FVector::ZeroVector, Down=FVector::ZeroVector;
        double Yaw=0, FromYaw=0, ToYaw=0;
        float Swing=0, Lift=0, Span=0, Clearance=0, Duration=.32f, Arc=0;
        float Seated=0, Surface=0, Damp=0;
        FVector Previous=FVector::ZeroVector;
        FVector Press=FVector::ZeroVector;
        bool HasHistory=false;
        bool Moving=false, Placed=false, Soft=false;
    };
    FFoot Feet[2];
    bool GroundAt(const FVector& XY, float& Z, FVector* Normal=nullptr, bool* IsSand=nullptr) const;
    void UpdateSun();
    void Place(double X,double Y,double Yaw,double Pitch);
    void Move(float Seconds, FVector Dir);
    int32 LastLanding=0;
    float Rest=0;
    void Land(int32 Index);
    void ReadControls(float Seconds, APlayerController& PC);
    void UpdateBody(float Seconds);
    bool LoadSwash();
    void UpdateWaterContact(int32 I,float Dt,const FVector& Ankle,const FVector& Knee,const FVector& Hip);
    void PrepareWake();
    void SetWakeOrigin(const FLinearColor& Origin);
    void ResetWake();
    void UpdateWake(float Dt);
    void LoadBody();
};
