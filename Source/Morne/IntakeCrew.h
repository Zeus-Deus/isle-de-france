#pragma once
#include "CoreMinimal.h"
#include "Knock.h"
#include "Glance.h"
#include "BrakeRig.h"
#include "KeeperLook.h"
#include "OvenSight.h"
#include "SuriTask.h"
#include "PorterTask.h"
#if WITH_EDITOR
#include "Serialization/Archive.h"
#endif

class ABeachWalker;
class UPoseableMeshComponent;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;

// The shift lives with the journal. Only its local representation lives in
// this room. Hands, figures and tools all use the same metre-to-cm frame.
struct FIntakeCrew
{
    bool Mount(ABeachWalker& Walker,TFunctionRef<UStaticMeshComponent*(const TCHAR*)> Piece,bool Lower=false);
    bool MountBaker(ABeachWalker& Walker);
    void DrawBaker(const Lemuria::FFilterRun& Run,const FTransform& Frame,const FVector& Visitor,
                   UStaticMeshComponent& Bread,bool Nearby,double Dt);
    void HideBaker();
    // The fruit counter keeps the same clock as the rest of the works.
    bool MountStall(ABeachWalker& Walker);
    void DrawStall(double Clock,const FTransform& Frame,const FVector& Visitor,
                   UStaticMeshComponent* Fruit,bool Nearby,double Dt);
    void HideStall();
    // The water carrier, with the frame and jar he never lets out of sight.
    bool MountPorter(ABeachWalker& Walker,TFunctionRef<UStaticMeshComponent*(const TCHAR*)> Piece);
    void DrawPorter(const Lemuria::FPorterRun& Run,double Clock,const FTransform& Frame,const FVector& Visitor,bool Nearby,double Dt);
    void HidePorter();
    bool OnRound() const {return Porter.Figure && PorterShown;}
    bool AtStall() const {return Stall.Figure && StallShown;}
    bool AtOven() const {return BakerShown;}
    bool Listening() const {return BakerShown && AtBoard.Attending();}
    FVector BakerEyes() const;
    void ReleaseKeeper();
    void Release();
    void Hide();
    void Draw(const Lemuria::FFilterRun& Run,const FTransform& Frame,const FVector& Visitor,
              bool Nearby,const Lemuria::FKnock::FEvent& Event,double Dt,const Lemuria::FBrakeRig* Brake,
              bool Downstairs=false,bool KnockBelow=false);
    FVector Eyes(int32 Id) const;
    FVector Position(int32 Id) const;
    int32 Freight() const {return OnBrake?0:Discs();}
    int32 OnTray() const {return OnBrake?Discs():0;}
    const UStaticMeshComponent* LoadPart(int32 Index) const {return People[1].Tools[Index];}
    bool Attending(int32 Id) const {return Id==2?Keeper.Attending():Look[Id].Attending();}
private:
    struct FWorker
    {
        UPoseableMeshComponent* Figure=nullptr;
        UStaticMeshComponent* Stand=nullptr;
        UStaticMeshComponent* Tools[3]={};
        UMaterialInstanceDynamic* Cloth=nullptr;
        Lemuria::FWorkerPose::V Bind[Lemuria::FWorkerPose::Count]={};
        bool Dress(ABeachWalker& Walker,int32 Id);
        void Apply(const Lemuria::FWorkerPose& P,const FTransform& Frame,float Wet);
        void Clear();
    } People[3],Baker,Stall,Porter;
    Lemuria::FGlance Ahead=Lemuria::FGlance(true);
    bool PorterShown=false;
    Lemuria::FGlance AtFruit;
    bool StallShown=false;
    // The intake is culled before the visitor reaches the oven.
    Lemuria::FBakerLook AtBoard;
    bool BakerShown=false;
    Lemuria::FKeeperLook Keeper;
    int32 Discs() const;
    bool OnBrake=false;
    Lemuria::FGlance Look[2]={Lemuria::FGlance(),Lemuria::FGlance(true)};
#if WITH_EDITOR
    // Optional, bounded readback for comparing a rehearsal against real
    // mounted transforms. Not a source of player observations or movement.
    TUniquePtr<FArchive> Fit;
    double LastSample=-1.;
    int32 Samples=0;
    bool Study=false;
    void RecordFit(const Lemuria::FFilterRun& Run,const FTransform& Frame,const FVector& Visitor,int32 Bell);
    TUniquePtr<FArchive> Window;
    int32 WindowSamples=0;
    bool TraceWindow=false;
    void RecordWindow(const Lemuria::FFilterRun& Run,const FTransform& Frame,const FVector& Guest,
                      const UStaticMeshComponent& Bread,bool Nearby);
#endif
};
