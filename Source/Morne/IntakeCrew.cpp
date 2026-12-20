#include "IntakeCrew.h"
#include "BeachWalker.h"
#include "NeriTask.h"
#include "SennTask.h"
#include "Animation/Skeleton.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#if WITH_EDITOR
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#endif

namespace
{
    using Lemuria::FWorkerPose;
    using Lemuria::FGlance;

    FVector Metres(FWorkerPose::V P){return FVector(P.X,P.Y,P.Z)*100.;}
    FQuat LocalTurn(FWorkerPose::V V)
    {
        // The fit uses rotation vectors, not three consecutive Euler turns.
        return FQuat::MakeFromRotationVector(FVector(V.X,V.Y,V.Z)*(UE_DOUBLE_PI/180.));
    }

    struct FKitNames
    {
        const TCHAR *Skin,*Rig,*Cloth,*Stand,*Parts[3];
    };
    const FKitNames Wardrobe[]={
        {TEXT("SK_Senn"),TEXT("Rig_Senn"),TEXT("M_Senn"),nullptr,
            {TEXT("SM_SampleCup"),nullptr,nullptr}},
        {TEXT("SK_Neri"),TEXT("Rig_Neri"),TEXT("M_Neri"),TEXT("SM_SlingDock"),
            {TEXT("SM_FilterSling"),TEXT("SM_ClayDisc"),TEXT("SM_ClayDisc")}}
    };

    bool Fitted(UPoseableMeshComponent& Figure,const USkeletalMesh& Mesh,const FKitNames& Kit)
    {
        const auto& Ref=Mesh.GetRefSkeleton();
        if(Figure.GetSkinnedAsset()!=&Mesh || !Mesh.GetSkeleton() || Mesh.GetSkeleton()->GetName()!=Kit.Rig ||
           !Figure.GetMaterial(0) || Figure.GetMaterial(0)->GetName()!=Kit.Cloth ||
           Ref.GetNum()!=FWorkerPose::Count || Figure.BoneSpaceTransforms.Num()!=FWorkerPose::Count ||
           Figure.GetComponentSpaceTransforms().Num()!=FWorkerPose::Count)return false;
        for(int32 I=0;I<FWorkerPose::Count;++I)
        {
            const FName Label(UTF8_TO_TCHAR(FWorkerPose::Bone[I]));
            const auto& Bind=Ref.GetRefBonePose()[I];
            if(Figure.GetBoneIndex(Label)!=I || Ref.GetParentIndex(I)!=FWorkerPose::Parent[I] ||
               Bind.ContainsNaN() || !Bind.GetRotation().IsIdentity() ||
               !Bind.GetScale3D().Equals(FVector::OneVector))return false;
        }
        return true;
    }

    FVector AtBone(const UPoseableMeshComponent& Figure,int32 Joint)
    {
        const auto& Pivot=Figure.GetComponentSpaceTransforms()[Joint];
        return Figure.GetComponentTransform().TransformPosition(Pivot.GetTranslation());
    }
}

bool FIntakeCrew::Mount(ABeachWalker& Walker,TFunctionRef<UStaticMeshComponent*(const TCHAR*)> Piece)
{
    // The owner releases the entire room if a single fitting is missing.
    const auto MountPart=[&](UStaticMeshComponent*& Part,const TCHAR* Name,const TCHAR* Finish)
    {
        Part=Piece(Name);
        return Part && Part->GetMaterial(0) && Part->GetMaterial(0)->GetName()==Finish;
    };
    for(int32 Id=0;Id<2;++Id)
    {
        const auto& Kit=Wardrobe[Id];
        auto& Worker=People[Id];
        const auto Path=FString::Printf(TEXT("/Game/LeMorne/Figures/%s.%s"),Kit.Skin,Kit.Skin);
        auto* Mesh=LoadObject<USkeletalMesh>(nullptr,*Path);
        if(!Mesh)return false;
        auto* Figure=NewObject<UPoseableMeshComponent>(&Walker);
        Worker.Figure=Figure;
        Figure->SetupAttachment(Walker.GetRootComponent());
        Figure->SetAbsolute(true,true,true);
        Figure->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Figure->SetCanEverAffectNavigation(false);Figure->SetHiddenInGame(true);
        Figure->SetSkinnedAssetAndUpdate(Mesh);
        Walker.AddInstanceComponent(Figure);Figure->RegisterComponent();
        Figure->SetComponentTickEnabled(false);
        if(!Fitted(*Figure,*Mesh,Kit))return false;
        for(int32 I=0;I<FWorkerPose::Count;++I)
        {
            const auto Shift=Mesh->GetRefSkeleton().GetRefBonePose()[I].GetTranslation()*.01;
            Worker.Bind[I]={Shift.X,Shift.Y,Shift.Z};
        }
        Worker.Cloth=Figure->CreateDynamicMaterialInstance(0);
        float Initial=0.f;
        if(!Worker.Cloth || !Worker.Cloth->GetScalarParameterValue(TEXT("Wet"),Initial))return false;
        const TCHAR* Finish=Id?TEXT("M_SurveyMetal"):TEXT("M_Spillway");
        if(Kit.Stand && !MountPart(Worker.Stand,Kit.Stand,Finish))return false;
        for(int32 Part=0;Part<3;++Part)
            if(Kit.Parts[Part] && !MountPart(Worker.Tools[Part],Kit.Parts[Part],Finish))return false;
    }
#if WITH_EDITOR
    Study=FParse::Param(FCommandLine::Get(),TEXT("MorneTraceShift"));
#endif
    return true;
}

void FIntakeCrew::Release()
{
    for(auto& Worker:People)
    {
        for(auto* Part:Worker.Tools)if(Part)Part->DestroyComponent();
        if(Worker.Stand)Worker.Stand->DestroyComponent();
        if(Worker.Figure)Worker.Figure->DestroyComponent();
        Worker={};
    }
}

void FIntakeCrew::Hide()
{
    OnBrake=false;
    for(auto& Worker:People)
    {
        for(auto* Part:Worker.Tools)if(Part)Part->SetHiddenInGame(true);
        if(Worker.Stand)Worker.Stand->SetHiddenInGame(true);
        Worker.Figure->SetHiddenInGame(true);
    }
    Look[0]=FGlance();Look[1]=FGlance(true);
}

void FIntakeCrew::Draw(const Lemuria::FFilterRun& Run,const FTransform& Frame,const FVector& Visitor,
                       bool Nearby,const Lemuria::FKnock::FEvent& Event,double Dt,const Lemuria::FBrakeRig* Brake)
{
    const auto& Water=Run.Ledger.Meter;
    for(int32 Id=0;Id<2;++Id)
    {
        auto& Worker=People[Id];
        auto& Figure=*Worker.Figure;
        FWorkerPose P{};
        if(Id)Lemuria::FNeriTask::Sample(Run,Run.Clock(),P);
        else Lemuria::FSennTask::Sample(Water,Run.Clock(),P);
        const auto Body=FTransform(FRotator(0.,P.Yaw,0.),Metres(P.Root))*Frame;
        Figure.SetWorldTransform(Body);
        auto& Bones=Figure.BoneSpaceTransforms;
        const auto Guest=Frame.InverseTransformPosition(Visitor)*.01;
        auto Cues=Id?FGlance::Carrier(Run):FGlance::Measure(Run.Ledger);
        Cues.Near=Nearby;Cues.Tap=Event.Bell==Id;
        Lemuria::FWorkSight::Fit(Cues,Run,P,Worker.Bind,Id!=0,{Guest.X,Guest.Y,Guest.Z});
        Look[Id].Tick(Dt,Cues);Look[Id].Pose(P);
        for(int32 I=1;I<FWorkerPose::Count;++I)Bones[I].SetRotation(LocalTurn(P.Turn[I]));
        // Retain every rig's own parent-local translations. Refresh once,
        // with both the task and the response in the same bone buffer.
        Figure.RefreshBoneTransforms();
        const double Wet=Id?Water.Stir(Lemuria::EShare::Beds):Water.Bowl();
        Worker.Cloth->SetScalarParameterValue(TEXT("Wet"),float(.17+.51*Wet));
        Figure.SetHiddenInGame(false);
        if(Worker.Stand)
        {
            Worker.Stand->SetWorldTransform(Frame);
            Worker.Stand->SetHiddenInGame(false);
        }
        // After the wrists have released, the same pieces follow the fork.
        // Do this after gaze fitting: the carrier has already turned away.
        if(Id)OnBrake=Brake && Brake->Take(P);
        for(int32 J=0;J<3;++J)if(auto* Tool=Worker.Tools[J])
        {
            const auto& Piece=P.Prop[J];
            if(Piece.Show)Tool->SetWorldTransform(FTransform(LocalTurn(Piece.Turn),Metres(Piece.At))*Frame);
            Tool->SetHiddenInGame(!Piece.Show);
        }
    }
#if WITH_EDITOR
    if(Study && Nearby && Dt>0.)RecordFit(Run,Frame,Visitor,Event.Bell);
#endif
}

#if WITH_EDITOR
void FIntakeCrew::RecordFit(const Lemuria::FFilterRun& Run,const FTransform& Frame,const FVector& Visitor,int32 Bell)
{
    if(Samples>=16384 || (Bell<0 && Run.Clock()-LastSample<.032))return;
    if(!Fit)
    {
        const auto Path=FPaths::ProjectSavedDir()/TEXT("Intake.fit");
        Fit.Reset(IFileManager::Get().CreateFileWriter(*Path,FILEWRITE_NoReplaceExisting));
        if(!Fit)
        {
            Study=false;
            UE_LOG(LogTemp,Warning,TEXT("LEMURIA cannot open a new fit study"));
            return;
        }
        uint8 Header[]={'F','I','T','1',2,FWorkerPose::Count,3,14};
        Fit->Serialize(Header,sizeof(Header));
    }
    // Linux FIT1: survey metres and XYZW. A hidden tool has a zero
    // quaternion. Measure the installed components, not the pose request.
    const FVector Guest=Frame.InverseTransformPosition(Visitor)*.01;
    double State[]={Run.Clock(),Run.Ledger.Meter.Elapsed(),double(Run.Work()),Run.Age(),Run.Progress(),
                    double(Run.Manifest()),double(Bell),double(Attending(0)),double(Attending(1)),
                    double(Run.Ledger.Averts()),Guest.X,Guest.Y,Guest.Z,double(Run.Sent())};
    Fit->Serialize(State,sizeof(State));
    for(const auto& Worker:People)
    {
        double Poses[FWorkerPose::Count+3][7]={};
        const auto Store=[&](int32 I,const FTransform& World)
        {
            const auto Pose=World.GetRelativeTransform(Frame);
            const auto V=Pose.GetTranslation()*.01;
            const auto Q=Pose.GetRotation();
            auto& A=Poses[I];A[0]=V.X;A[1]=V.Y;A[2]=V.Z;A[3]=Q.X;A[4]=Q.Y;A[5]=Q.Z;A[6]=Q.W;
        };
        const auto& Figure=*Worker.Figure;
        const auto& Bones=Figure.GetComponentSpaceTransforms();
        if(!Figure.bHiddenInGame && Bones.Num()==FWorkerPose::Count)
            for(int32 I=0;I<FWorkerPose::Count;++I)Store(I,Bones[I]*Figure.GetComponentTransform());
        // FIT1 records the tools in each worker's custody. The carrier's
        // released sling is read back with its carriage, not in her hands.
        if(&Worker!=&People[1] || !OnBrake)
            for(int32 J=0;J<3;++J)
                if(auto* Part=Worker.Tools[J];Part && !Part->bHiddenInGame)Store(FWorkerPose::Count+J,Part->GetComponentTransform());
        Fit->Serialize(Poses,sizeof(Poses));
    }
    LastSample=Run.Clock();++Samples;
    if(Samples%64==0 || Bell>=0)Fit->Flush();
    if(Fit->IsError())
    {
        Study=false;Fit.Reset();
        UE_LOG(LogTemp,Warning,TEXT("LEMURIA incomplete fit study"));
    }
}
#endif

FVector FIntakeCrew::Eyes(int32 Id) const
{
    const auto& Figure=*People[Id].Figure;
    return (AtBone(Figure,59)+AtBone(Figure,60))*.5;
}

FVector FIntakeCrew::Position(int32 Id) const {return AtBone(*People[Id].Figure,4);}

int32 FIntakeCrew::Discs() const
{
    const auto& Carrier=People[1];
    return int32(!Carrier.Tools[1]->bHiddenInGame)+int32(!Carrier.Tools[2]->bHiddenInGame);
}
