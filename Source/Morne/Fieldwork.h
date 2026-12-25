#pragma once
#include "CoreMinimal.h"
#include "ExpeditionState.h"
#include "Logbook.h"

class ABeachWalker;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class FJsonObject;
class APlayerController;

// Owns only the expedition objects. Beach rendering, body, foot contact and
// locomotion stay on ABeachWalker for native, remote and recorded play.
class FFieldwork
{
public:
    explicit FFieldwork(ABeachWalker& InWalker);
    bool Prepare();
    void Reset();
    void StopSteering();
    void Read();
    FString Signal(const FString& Request);
    FString Use();
    FString Approach(const FString& Target);
    bool CanUseCamera(const FString& Target) const;
    FString Follow(const FString& Target);
    FString Route() const;
    void ReachTideCourt();
    Lemuria::FExpeditionState& StoryState() { return Story; }
    void PersistStory() const;
    bool Allows(const FVector& P) const;
    void Describe(FJsonObject& Out) const;
    void Controls(float Dt,APlayerController& PC);
    bool Travel(float Dt,FVector& Walk);
    void Pose(float Dt);
    void KeepOutside(bool Indoors,bool Deep=false);
    void Prewarm(int32 Index);
    bool AtRest() const { return Notes.Open || Notes.AtCamera() || Lean>0.f; }
    bool AtLens() const { return Notes.AtCamera(); }
    float ZoomScale() const;
    const Lemuria::FLogbook& Log() const { return Notes; }
    // Test map. A visit has its own story; the player's book waits untouched.
    bool Visit(int32 Id);
    bool OnVisit() const { return Visiting; }
    FVector PlaceAt(int32 Id) const;
private:
    friend class FBeachRecorder;
    bool FilmGate=false;
    bool Visiting=false,OwnSave=false;
    Lemuria::FExpeditionState OwnStory;
    int32 OwnPrints=0;
    double Gap=0.;
    ABeachWalker& W;
    Lemuria::FLogbook Notes;
    Lemuria::FExpeditionState Story;
    struct FStation
    {
        FVector Foot=FVector::ZeroVector;
        FRotator Bearing=FRotator::ZeroRotator;
        UStaticMeshComponent *Stand=nullptr,*Sight=nullptr,*Plate=nullptr;
        FVector Finder() const;
        FVector StandHere() const;
    };
    TArray<FStation> Stations;
    UStaticMeshComponent *Paper=nullptr,*Hands[2]={},*Rubber=nullptr;
    UStaticMeshComponent *Leaf=nullptr,*Wire=nullptr,*Stop=nullptr;
    UMaterialInstanceDynamic* Ink=nullptr;
    UStaticMeshComponent* FieldSet=nullptr;
    UStaticMeshComponent* FarBed=nullptr;
    TArray<UStaticMeshComponent*> FarSea;
    bool Sunless=false;
    UMaterialInstanceDynamic* Display=nullptr;
    bool Listening=false,Aside=false;
    float Unfold=0,Transit=0;
    int32 Slip=-1;
    bool SignalReady() const;
    void SetPose(float Dt);
    UStaticMeshComponent* Piece(const TCHAR* Name,bool Visible);
    bool AddStation(FVector Anchor,FRotator Heading);
    bool Visible(int32 Id,bool Reach) const;
    int32 ReadyStation() const;
    int32 Current=-1;
    int32 ToStation=0;
    float Raise=0,Lean=0,Turn=0,Advance=0,Zoom=0;
    int32 Printed=0;
    double LastTurn=0,LastPitch=0;
    bool Seeking=false,Focus=false,AllowSave=false;
    bool Leading=false,Beachward=false;
    bool LeadToCamera(bool Returning);
    // A new print is held up once. Walking on for a moment lowers it again;
    // a book the player opened stays until they put it away.
    bool NewPrint=false,Offered=false;
    float Leaving=0;
    double TimeLeft=0;
    FString File;
    void OpenFile();
    void StoreFile() const;
    void Spread(int32 Id,bool Moving);
    void Viewfinder(float Dt,float Set,float& FOV);
};
