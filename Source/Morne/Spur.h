#pragma once
#include "CoreMinimal.h"
#include "Clamber.h"
#include "WarmRail.h"
#include "FieldMargin.h"
#include "SandWatch.h"
#include "TropicFlight.h"
#include "PicPic.h"

class ABeachWalker;
class FJsonObject;
class FJsonValue;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;

// Physical additions to the same level. Coordinates in the cooked field are
// world centimetres. The authored centre line is for guidance, never footing.
class FSpur
{
public:
    explicit FSpur(ABeachWalker& Walker):W(Walker){}
    bool Plant();
    void Reset();
    void Cancel();
    FString Follow(const FString& Way);
    bool Allows(const FVector& P) const;
    bool Scrambling() const { return OnLine>=0; }
    FString Grasp();
    bool Climb(float Dt,double Push);
    void Pose();
    void Prewarm(int32 Index);
    void Record(FString& Rows,int32 Frame) const;
    bool Guiding() const { return Direction!=0; }
    bool Brisk() const { return Guiding() && !Scrambling(); }
    FString Goal() const;
    void Describe(FJsonObject& Out) const;
    void AddRailSight(TArray<TSharedPtr<FJsonValue>>& Entities) const;
    void TickRail(double Dt,bool Rehearsal);
    void PreviewRail(int32 At);
    bool Watching() const {return RailVisible && RailWatch.Ready();}
    bool SawMeal() const {return RailWatch.Strike();}
    void AddStrandSight(TArray<TSharedPtr<FJsonValue>>& Entities) const;
    void TickStrand(double Dt,bool Rehearsal);
    void PreviewStrand(int32 At);
    void TickSky(double Dt,bool Rehearsal);
    void AddSkySight(TArray<TSharedPtr<FJsonValue>>& Entities) const;
    void TickCanopy(double Dt,bool Rehearsal);
    void AddCanopySight(TArray<TSharedPtr<FJsonValue>>& Entities) const;
    bool StudyingStrand() const {return StrandVisible && SandWatch.Ready();}
    bool SawSift() const {return SandWatch.Sifted();}
    bool Walk(float Dt,FVector& Intent);
    FVector Brow() const { return Path.Last(); }
    int32 Nearest(const FVector& Pos) const;
    bool Reaches(const FVector& Pos) const {return FVector::Dist2D(Pos,Path[Nearest(Pos)])<=850.;}
    FVector AtDistance(double Metres) const;
    FRotator Heading(double Metres,bool Reverse) const;
private:
    friend class FDownwind;
    friend class FSkiff;
    ABeachWalker& W;
    TArray<FVector> Path;
    TArray<double> Arc;
    TArray<FIntPoint> Faces;
    TArray<FVector> Stems;
    int32 Direction=0,OnLine=-1;
    int32 Target=-1;
    double Stuck=0.,Best=0.;
    bool Bend=false;
    int32 Station(double Distance) const;
    void ClearPassage();
    void MountRail(const FTransform& Gate);
    UStaticMeshComponent *RailWood=nullptr,*Gecko=nullptr,*Ant=nullptr;
    UMaterialInstanceDynamic* Pigment=nullptr;
    FTransform RailFrame=FTransform::Identity;
    Lemuria::FWarmRail RailAnimal;
    Lemuria::FRailWatch RailWatch;
    bool NearRail=false,RailVisible=false;
    void MountStrand();
    UStaticMeshComponent *Curl=nullptr,*Shell=nullptr;
    UMaterialInstanceDynamic* Carapace=nullptr;
    Lemuria::FSandRunner Runner;
    Lemuria::FSandWatch SandWatch;
    bool NearStrand=false,StrandVisible=false;

    void MountSky();
    struct FPlumage
    {
        UStaticMeshComponent* Bird=nullptr;
        UMaterialInstanceDynamic* Quills=nullptr;
    } Plumage[Lemuria::FTropicFlight::Count];
    Lemuria::FTropicFlight SkyFlight;
    bool SkyMounted=false,SkyLive=false;

    void MountCanopy();
    void HearCanopy() const;
    struct FCrown
    {
        explicit FCrown(int32 Site):Flock(Site){}
        PicPic::Flock Flock;
        UStaticMeshComponent* Spray=nullptr;
        FPlumage Group[6];
        bool Draw=false;
    } Canopy[2]={FCrown(0),FCrown(1)};
    bool CanopyLive=false;

    struct FFace
    {
        FVector Root=FVector::ZeroVector;
        FQuat UpHill=FQuat::Identity;
        double Height=0,Grade=0;
        TArray<Lemuria::FNotch> Chips;
    };
    TArray<FFace> Rock;
    struct FLimb
    {
        UStaticMeshComponent *Palm=nullptr,*Forearm=nullptr,*Sleeve=nullptr;
        UMaterialInstanceDynamic* Skin=nullptr;
        double Span=0,Curl=0;
    } Arms[2];
    UStaticMeshComponent *Waist=nullptr,*Keeper=nullptr,*Lead[3]={};
    bool Belt=false,Upper=false,SteppedOff=false;
    int32 Transfer=0;
    double Hold=0,Set=0,Duration=0;
    FVector Rest=FVector::ZeroVector;
    UStaticMeshComponent* Piece(const FString& Name);
    bool SurveyRocks();
    void Stow();
    void ChangeOver(bool AtTop,bool Entering);
    void HoldPose();
};
