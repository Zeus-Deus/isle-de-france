#pragma once
#include "CoreMinimal.h"
#include "Knock.h"
#include "Glance.h"
#include "BrakeRig.h"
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
    bool Mount(ABeachWalker& Walker,TFunctionRef<UStaticMeshComponent*(const TCHAR*)> Piece);
    void Release();
    void Hide();
    void Draw(const Lemuria::FFilterRun& Run,const FTransform& Frame,const FVector& Visitor,
              bool Nearby,const Lemuria::FKnock::FEvent& Event,double Dt,const Lemuria::FBrakeRig* Brake);
    FVector Eyes(int32 Id) const;
    FVector Position(int32 Id) const;
    int32 Freight() const {return OnBrake?0:Discs();}
    int32 OnTray() const {return OnBrake?Discs():0;}
    const UStaticMeshComponent* LoadPart(int32 Index) const {return People[1].Tools[Index];}
    bool Attending(int32 Id) const {return Look[Id].Attending();}
private:
    struct FWorker
    {
        UPoseableMeshComponent* Figure=nullptr;
        UStaticMeshComponent* Stand=nullptr;
        UStaticMeshComponent* Tools[3]={};
        UMaterialInstanceDynamic* Cloth=nullptr;
        Lemuria::FWorkerPose::V Bind[Lemuria::FWorkerPose::Count]={};
    } People[2];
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
#endif
};
