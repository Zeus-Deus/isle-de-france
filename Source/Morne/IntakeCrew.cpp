#include "IntakeCrew.h"
#include "BeachWalker.h"
#include "NeriTask.h"
#include "OrenTask.h"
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
            {TEXT("SM_FilterSling"),TEXT("SM_ClayDisc"),TEXT("SM_ClayDisc")}},
        {TEXT("SK_Oren"),TEXT("Rig_Oren"),TEXT("M_Oren"),TEXT("SM_FreightPost"),
            {nullptr,nullptr,nullptr}},
        {TEXT("SK_Iri"),TEXT("Rig_Iri"),TEXT("M_Iri"),nullptr,
            {nullptr,nullptr,nullptr}},
        {TEXT("SK_Suri"),TEXT("Rig_Suri"),TEXT("M_Suri"),nullptr,
            {nullptr,nullptr,nullptr}},
        {TEXT("SK_Tavi"),TEXT("Rig_Tavi"),TEXT("M_Tavi"),nullptr,
            {TEXT("SM_FilterSling"),TEXT("SM_WaterJar"),nullptr}}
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

bool FIntakeCrew::FWorker::Dress(ABeachWalker& Walker,int32 Id)
{
    const auto& Kit=Wardrobe[Id];
    const auto Path=FString::Printf(TEXT("/Game/LeMorne/Figures/%s.%s"),Kit.Skin,Kit.Skin);
    auto* Mesh=LoadObject<USkeletalMesh>(nullptr,*Path);
    if(!Mesh || Mesh->GetName()!=Kit.Skin)return false;
    Figure=NewObject<UPoseableMeshComponent>(&Walker);
    Figure->SetupAttachment(Walker.GetRootComponent());
    Figure->SetAbsolute(true,true,true);
    Figure->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Figure->SetCanEverAffectNavigation(false);Figure->SetHiddenInGame(true);
    Figure->SetSkinnedAssetAndUpdate(Mesh);
    Walker.AddInstanceComponent(Figure);Figure->RegisterComponent();
    Figure->SetComponentTickEnabled(false);
    if(!Figure->IsRegistered() || !Fitted(*Figure,*Mesh,Kit))return false;
    for(int32 I=0;I<FWorkerPose::Count;++I)
    {
        const auto Shift=Mesh->GetRefSkeleton().GetRefBonePose()[I].GetTranslation()*.01;
        Bind[I]={Shift.X,Shift.Y,Shift.Z};
    }
    Cloth=Figure->CreateDynamicMaterialInstance(0);
    float Initial=0.f;
    return Cloth && Cloth->GetScalarParameterValue(TEXT("Wet"),Initial);
}

void FIntakeCrew::FWorker::Apply(const FWorkerPose& P,const FTransform& Frame,float Wet)
{
    Figure->SetWorldTransform(FTransform(FRotator(0.,P.Yaw,0.),Metres(P.Root))*Frame);
    // Keep parent-local translations. Refresh once, with the work and the
    // response to a visitor in the same bone buffer.
    auto& Bones=Figure->BoneSpaceTransforms;
    for(int32 I=1;I<FWorkerPose::Count;++I)Bones[I].SetRotation(LocalTurn(P.Turn[I]));
    Figure->RefreshBoneTransforms();
    Cloth->SetScalarParameterValue(TEXT("Wet"),Wet);
    Figure->SetHiddenInGame(false);
}

bool FIntakeCrew::Mount(ABeachWalker& Walker,TFunctionRef<UStaticMeshComponent*(const TCHAR*)> Piece,bool Lower)
{
    // The owner releases the entire room if a single fitting is missing.
    const auto MountPart=[&](UStaticMeshComponent*& Part,const TCHAR* Name,const TCHAR* Finish)
    {
        Part=Piece(Name);
        return Part && Part->GetMaterial(0) && Part->GetMaterial(0)->GetName()==Finish;
    };
    for(int32 Id=Lower?2:0;Id<(Lower?3:2);++Id)
    {
        const auto& Kit=Wardrobe[Id];
        auto& Worker=People[Id];
        if(!Worker.Dress(Walker,Id))return false;
        const TCHAR* Finish=Id?TEXT("M_SurveyMetal"):TEXT("M_Spillway");
        if(Kit.Stand && !MountPart(Worker.Stand,Kit.Stand,Finish))return false;
        for(int32 Part=0;Part<3;++Part)
            if(Kit.Parts[Part] && !MountPart(Worker.Tools[Part],Kit.Parts[Part],Finish))return false;
    }
#if WITH_EDITOR
    Study=FParse::Param(FCommandLine::Get(),TEXT("MorneTraceShift"));
    TraceWindow=FParse::Param(FCommandLine::Get(),TEXT("MorneTraceWindow"));
#endif
    return true;
}

void FIntakeCrew::FWorker::Clear()
{
    for(auto* Part:Tools)if(Part)Part->DestroyComponent();
    if(Stand)Stand->DestroyComponent();
    if(Figure)Figure->DestroyComponent();
    *this={};
}

void FIntakeCrew::ReleaseKeeper(){People[2].Clear();Keeper={};}

void FIntakeCrew::Release()
{
    for(auto& Worker:People)Worker.Clear();
    HideBaker();Baker.Clear();
    HideStall();Stall.Clear();
    HidePorter();Porter.Clear();
}

bool FIntakeCrew::MountStall(ABeachWalker& Walker)
{
    if(Stall.Figure)return false;
    if(Stall.Dress(Walker,4))return true;
    Stall.Clear();return false;
}

void FIntakeCrew::HideStall()
{
    if(Stall.Figure)Stall.Figure->SetHiddenInGame(true);
    AtFruit=FGlance();StallShown=false;
}

void FIntakeCrew::DrawStall(double Clock,const FTransform& Frame,const FVector& Visitor,
                            UStaticMeshComponent* Fruit,bool Nearby,double Dt)
{
    using FTask=Lemuria::FSuriTask;
    if(!Fruit || !Fruit->IsRegistered())
    {
        if(StallShown)HideStall();
        return;
    }
    FWorkerPose P;
    // With nobody to move it the last piece simply waits in its basket.
    FTask::Sample(Stall.Figure?Clock:0.,P);
    const auto& Loose=P.Prop[0];
    Fruit->SetWorldTransform(FTransform(LocalTurn(Loose.Turn),Metres(Loose.At))*Frame);
    if(!Stall.Figure || !Stall.Figure->IsRegistered())return;
    const auto Guest=Frame.InverseTransformPosition(Visitor)*.01;
    FGlance::FCues Cues;Cues.Near=Nearby;
    Lemuria::FWorkSight::Guest(Cues,P,Stall.Bind,{Guest.X,Guest.Y,Guest.Z});
    // Finish the piece in hand first. Then look up at whoever is waiting.
    Cues.Occupied=FTask::Occupied(Clock);Cues.Track=true;
    Cues.Job=Lemuria::FWorkSight::Relative(P,Stall.Bind,FTask::Focus(Clock,P));
    AtFruit.Tick(Dt,Cues);AtFruit.Pose(P);
    Stall.Apply(P,Frame,.17f);
    StallShown=true;
}

bool FIntakeCrew::MountPorter(ABeachWalker& Walker,TFunctionRef<UStaticMeshComponent*(const TCHAR*)> Piece)
{
    if(Porter.Figure)return false;
    bool Whole=Porter.Dress(Walker,5);
    for(int32 I=0;I<2 && Whole;++I)
    {
        auto* Part=Piece(Wardrobe[5].Parts[I]);Porter.Tools[I]=Part;
        Whole=Part && Part->GetMaterial(0) && Part->GetMaterial(0)->GetName()==TEXT("M_SurveyMetal");
    }
    // Never a jar gliding along on its own, nor a man carrying nothing.
    if(!Whole)Porter.Clear();
    return Whole;
}

void FIntakeCrew::HidePorter()
{
    if(Porter.Figure)Porter.Figure->SetHiddenInGame(true);
    for(auto* Part:Porter.Tools)if(Part)Part->SetHiddenInGame(true);
    Ahead=FGlance(true);PorterShown=false;
}

void FIntakeCrew::DrawPorter(const Lemuria::FPorterRun& Run,double Clock,const FTransform& Frame,
                             const FVector& Visitor,bool Nearby,double Dt)
{
    using FTask=Lemuria::FPorterTask;
    if(!Porter.Figure || !Porter.Figure->IsRegistered())return;
    FWorkerPose P;FTask::Sample(Run,Clock,P);
    const auto Guest=Frame.InverseTransformPosition(Visitor)*.01;
    FGlance::FCues Cues;Cues.Near=Nearby;
    Lemuria::FWorkSight::Guest(Cues,P,Porter.Bind,{Guest.X,Guest.Y,Guest.Z});
    // Hands first. While waiting for the way to clear he may look at who is in it.
    Cues.Occupied=Run.Work()!=Lemuria::FPorterRun::EWork::Rest && !Run.Waiting();
    FWorkerPose::V Mark;
    if(FTask::Focus(Run,P,Mark)){Cues.Job=Lemuria::FWorkSight::Relative(P,Porter.Bind,Mark);Cues.Track=true;}
    else if(FTask::Asking(Run,Clock) && Cues.Guest.X>.12){Cues.Job=Cues.Guest;Cues.Track=true;}
    else Cues.Job={1.6,.05*std::sin(.83*Clock),-.24};
    Ahead.Tick(Dt,Cues);Ahead.Pose(P);
    Porter.Apply(P,Frame,.20f);
    for(int32 I=0;I<2;++I)
    {
        Porter.Tools[I]->SetWorldTransform(FTransform(LocalTurn(P.Prop[I].Turn),Metres(P.Prop[I].At))*Frame);
        Porter.Tools[I]->SetHiddenInGame(false);
    }
    PorterShown=true;
}

bool FIntakeCrew::MountBaker(ABeachWalker& Walker)
{
    if(Baker.Figure)return false;
    if(Baker.Dress(Walker,3))return true;
    Baker.Clear();return false;
}

void FIntakeCrew::HideBaker()
{
    if(Baker.Figure)Baker.Figure->SetHiddenInGame(true);
    AtBoard={};BakerShown=false;
}

FVector FIntakeCrew::BakerEyes() const
{
    return (AtBone(*Baker.Figure,59)+AtBone(*Baker.Figure,60))*.5;
}

void FIntakeCrew::DrawBaker(const Lemuria::FFilterRun& Run,const FTransform& Frame,const FVector& Visitor,
                            UStaticMeshComponent& Bread,bool Nearby,double Dt)
{
    if(!Baker.Figure)return;
    if(!Baker.Figure->IsRegistered() || !Bread.IsRegistered() || Bread.bHiddenInGame)
    {
        HideBaker();return;
    }
    FWorkerPose P;
    const double Phase=Run.Oven.Phase();
    Lemuria::FIriTask::Sample(Phase,Run.Clock(),P);
    const auto Guest=Frame.InverseTransformPosition(Visitor)*.01;
    FGlance::FCues Cues;Cues.Near=Nearby;
    Lemuria::FWorkSight::Guest(Cues,P,Baker.Bind,{Guest.X,Guest.Y,Guest.Z});
    const auto Mark=Lemuria::FBakerLook::Focus(Phase,P);
    Cues.Job=Lemuria::FWorkSight::Relative(P,Baker.Bind,Mark);Cues.Track=true;
    AtBoard.Tick(Run.Oven,Dt,Cues,P);
    Baker.Apply(P,Frame,.17f);
    // The room owns this round. There is no second loaf in her hand.
    const auto& Loose=P.Prop[0];
    const auto Seat=FTransform(LocalTurn(Loose.Turn),Metres(Loose.At))*Frame;
    Bread.SetWorldTransform(Seat);
    BakerShown=!Baker.Figure->bHiddenInGame && Bread.GetComponentTransform().Equals(Seat,.001);
#if WITH_EDITOR
    // Warmup fits a sample too. Only record real, local player visits.
    if(TraceWindow && BakerShown && Dt>0. && Guest.X>95.8 && Guest.X<100. && Guest.Y< -11.)
        RecordWindow(Run,Frame,Guest,Bread,Nearby);
#endif
}

void FIntakeCrew::Hide()
{
    OnBrake=false;
    for(auto& Worker:People)
    {
        for(auto* Part:Worker.Tools)if(Part)Part->SetHiddenInGame(true);
        if(Worker.Stand)Worker.Stand->SetHiddenInGame(true);
        if(Worker.Figure)Worker.Figure->SetHiddenInGame(true);
    }
    Look[0]=FGlance();Look[1]=FGlance(true);Keeper={};
}

void FIntakeCrew::Draw(const Lemuria::FFilterRun& Run,const FTransform& Frame,const FVector& Visitor,
                       bool Nearby,const Lemuria::FKnock::FEvent& Event,double Dt,const Lemuria::FBrakeRig* Brake,
                       bool Downstairs,bool KnockBelow)
{
    const auto& Water=Run.Ledger.Meter;
    for(int32 Id=0;Id<(People[2].Figure?3:2);++Id)
    {
        auto& Worker=People[Id];
        FWorkerPose P{};
        if(Id==2)Lemuria::FOrenTask::Sample(Run.Brake,Run.Clock(),P);
        else if(Id==1)Lemuria::FNeriTask::Sample(Run,Run.Clock(),P);
        else Lemuria::FSennTask::Sample(Water,Run.Clock(),P);
        const auto Guest=Frame.InverseTransformPosition(Visitor)*.01;
        if(Id==2)
        {
            FGlance::FCues Cues;Cues.Near=Downstairs;Cues.Tap=KnockBelow;
            Lemuria::FWorkSight::Guest(Cues,P,Worker.Bind,{Guest.X,Guest.Y,Guest.Z});
            Keeper.Tick(Run.Brake,Dt,Cues,P);
        }
        else
        {
            auto Cues=Id?FGlance::Carrier(Run):FGlance::Measure(Run.Ledger);
            Cues.Near=Nearby;Cues.Tap=Event.Bell==Id;
            Lemuria::FWorkSight::Fit(Cues,Run,P,Worker.Bind,Id!=0,{Guest.X,Guest.Y,Guest.Z});
            Look[Id].Tick(Dt,Cues);Look[Id].Pose(P);
        }
        const double Wet=Id==2?.22:Id?Water.Stir(Lemuria::EShare::Beds):Water.Bowl();
        Worker.Apply(P,Frame,float(.17+.51*Wet));
        if(Worker.Stand)
        {
            Worker.Stand->SetWorldTransform(Frame);
            Worker.Stand->SetHiddenInGame(false);
        }
        // After the wrists have released, the same pieces follow the fork.
        // Do this after gaze fitting: the carrier has already turned away.
        if(Id==1)OnBrake=Brake && Brake->Take(P);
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
void FIntakeCrew::RecordWindow(const Lemuria::FFilterRun& Run,const FTransform& Frame,const FVector& Guest,
                               const UStaticMeshComponent& Bread,bool Nearby)
{
    if(WindowSamples>=8192)return;
    const auto& Figure=*Baker.Figure;
    const auto& Bones=Figure.GetComponentSpaceTransforms();
    if(Bones.Num()!=FWorkerPose::Count)return;
    if(!Window)
    {
        const auto Path=FPaths::ProjectSavedDir()/TEXT("Window.fit");
        Window.Reset(IFileManager::Get().CreateFileWriter(*Path,FILEWRITE_NoReplaceExisting));
        if(!Window)
        {
            TraceWindow=false;
            UE_LOG(LogTemp,Warning,TEXT("LEMURIA cannot open a new window study"));
            return;
        }
        uint8 Header[]={'F','I','T','2',1,FWorkerPose::Count,1,10};
        Window->Serialize(Header,sizeof(Header));
    }
    // Linux FIT2: the installed pivots and the *room's* round in hall metres.
    // Guest is the actual player eye, not the desired angle of the turn.
    double State[]={Run.Clock(),Run.Oven.Phase(),double(Run.Oven.Invited()),double(Run.Oven.Checks()),
                    double(Nearby),double(Listening()),Guest.X,Guest.Y,Guest.Z,double(Run.Rind.Basket.Delivered())};
    Window->Serialize(State,sizeof(State));
    double Poses[FWorkerPose::Count+1][7];
    for(int32 I=0;I<=FWorkerPose::Count;++I)
    {
        const FTransform World=I==FWorkerPose::Count?Bread.GetComponentTransform():Bones[I]*Figure.GetComponentTransform();
        const auto Pose=World.GetRelativeTransform(Frame);
        const auto V=Pose.GetTranslation()*.01;
        const auto Q=Pose.GetRotation();
        auto& A=Poses[I];A[0]=V.X;A[1]=V.Y;A[2]=V.Z;A[3]=Q.X;A[4]=Q.Y;A[5]=Q.Z;A[6]=Q.W;
    }
    Window->Serialize(Poses,sizeof(Poses));
    if(++WindowSamples%64==0)Window->Flush();
    if(Window->IsError())
    {
        TraceWindow=false;Window.Reset();
        UE_LOG(LogTemp,Warning,TEXT("LEMURIA incomplete window study"));
    }
}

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
    // Keep the two-worker FIT1 record fixed, including after a visit below.
    for(int32 Id=0;Id<2;++Id)
    {
        const auto& Worker=People[Id];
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
