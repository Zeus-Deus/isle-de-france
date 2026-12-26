#include "Spur.h"
#include "BeachWalker.h"
#include "ShoreStand.h"
#include "Algo/BinarySearch.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"

namespace
{
    // Read and validate the entire field before adding anything to the level.
    // Neither control messages nor the save file can supply package names.
    UStaticMesh* ReadSpecimen(FMemoryReader& In)
    {
        char Id[48]={};In.Serialize(Id,sizeof(Id));
        if(In.IsError() || Id[47])return nullptr;
        FString Name=ANSI_TO_TCHAR(Id);
        if(!Name.StartsWith(TEXT("SM_")))return nullptr;
        for(auto Ch:Name)if(!FChar::IsAlnum(Ch) && Ch!='_')return nullptr;
        return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/LeMorne/Meshes/%s.%s"),*Name,*Name));
    }
    struct FPlanting
    {
        UStaticMesh* Mesh=nullptr;
        int32 Distance=0,Shadow=0,Trace=0,Collision=0;
        TArray<FTransform> Rows;
    };
}

bool FSpur::Plant()
{
    TArray<uint8> Bytes;
    if(!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Field/Spur.trail"))) || Bytes.Num()<24)return false;
    FMemoryReader In(Bytes);
    uint32 Tag=0;int32 Count=0,Pitches=0,Beds=0,Patches=0,Roots=0;
    In<<Tag<<Count<<Pitches<<Beds<<Patches<<Roots;
    if(Tag!=0x32524d4c || Count<1300 || Count>18000 || Pitches!=3 || Beds<3 || Beds>48 ||
       Patches<1 || Patches>1024 || Roots<0 || Roots>120000)return false;
    for(int32 I=0;I<Count;++I)
    {
        FVector3f P;In<<P;
        if(In.IsError() || P.ContainsNaN() || P.GetAbsMax()>200000.f)return false;
        const double Step=I ? FVector::Dist2D(Path.Last(),FVector(P)):0.;
        if(I && (Step<2. || Step>45.))return false;
        Arc.Add(I ? Arc.Last()+Step : 0.);Path.Add(FVector(P));
    }
    for(int32 I=0;I<Pitches;++I)
    {
        int32 A=0,B=0;In<<A<<B;
        if(A<10 || B<=A || B>=Count-10 || (I && A<=Faces.Last().Y))return false;
        Faces.Add(FIntPoint(A,B));
    }
    TArray<UStaticMesh*> Fixed;
    for(int32 I=0;I<Beds;++I)
    {
        UStaticMesh* Bed=ReadSpecimen(In);
        if(!Bed || !Bed->GetBodySetup() || !Bed->GetName().StartsWith(TEXT("SM_SpurBed")))return false;
        Fixed.Add(Bed);
    }
    TArray<FPlanting> Crops;int32 Plants=0;
    for(int32 I=0;I<Patches;++I)
    {
        FPlanting& Patch=Crops.AddDefaulted_GetRef();Patch.Mesh=ReadSpecimen(In);
        int32 N=0;In<<N<<Patch.Distance<<Patch.Shadow<<Patch.Trace<<Patch.Collision;
        if(!Patch.Mesh || N<1 || N>100000 || (Plants+=N)>500000 || Patch.Distance<1000 || Patch.Distance>400000)return false;
        Patch.Rows.Reserve(N);
        for(int32 J=0;J<N;++J)
        {
            FVector3f At,Angles,Scale;In<<At<<Angles<<Scale;
            if(In.IsError() || At.ContainsNaN() || Angles.ContainsNaN() || Scale.ContainsNaN() ||
               Scale.GetMin()<=0.f || Scale.GetAbsMax()>250.f || At.GetAbsMax()>200000.f)return false;
            Patch.Rows.Emplace(FRotator(Angles.Y,Angles.X,Angles.Z),FVector(At),FVector(Scale));
        }
    }
    for(int32 I=0;I<Roots;++I)
    {
        FVector3f Stem;In<<Stem;
        if(In.IsError() || Stem.ContainsNaN() || Stem.Z<=1.f || Stem.Z>900.f)return false;
        Stems.Add(FVector(Stem));
    }
    if(In.IsError() || In.Tell()!=In.TotalSize() || !SurveyRocks())return false;
    UWorld* World=W.GetWorld();ClearPassage();
    for(auto* Mesh:Fixed)
    {
        // Static, collision-bearing, separate from the pawn so that its own
        // heel / toe casts hit the rock. Never write into the original map.
        AActor* Bed=World->SpawnActor<AActor>();if(!Bed)return false;
        auto* Ground=NewObject<UStaticMeshComponent>(Bed);
        Bed->SetRootComponent(Ground);Bed->AddInstanceComponent(Ground);
        Ground->SetMobility(EComponentMobility::Static);
        Ground->SetStaticMesh(Mesh);Ground->SetCanEverAffectNavigation(false);
        Ground->SetCollisionProfileName(TEXT("BlockAll"));
        Ground->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Ground->SetCollisionResponseToChannel(ECC_Pawn,ECR_Ignore);
        Ground->RegisterComponent();
    }
    for(const auto& Patch:Crops)
    {
        auto* Stand=World->SpawnActor<AShoreStand>();
        if(!Stand || Stand->Plant(Patch.Mesh,Patch.Rows,Patch.Distance,Patch.Shadow!=0,Patch.Trace!=0,Patch.Collision!=0)!=Patch.Rows.Num())return false;
        if(Patch.Mesh->GetName()==TEXT("SM_FieldGate") && Patch.Rows.Num()==1)MountRail(Patch.Rows[0]);
    }
    MountStrand();
    MountSky();
    MountCanopy();
    UE_LOG(LogTemp,Display,TEXT("LEMURIA planted %d fixed beds / %d plants / %d stems. Approach %.2f m"),Beds,Plants,Roots,Arc.Last()*.01);
    return true;
}

void FSpur::ClearPassage()
{
    // Thin only the original occluding shrub instances across the opening,
    // in the play world. Keep the leaning filao and both of the gate palms.
    for(TActorIterator<AShoreStand> It(W.GetWorld());It;++It)
    {
        auto* C=It->Plants.Get();if(!C || !C->GetStaticMesh())continue;
        const FString Name=C->GetStaticMesh()->GetName();
        if(!Name.StartsWith(TEXT("SM_Bush")) && !Name.StartsWith(TEXT("SM_Scrub")))continue;
        TArray<int32> Cull;
        for(int32 I=C->GetInstanceCount()-1;I>=0;--I)
        {
            FTransform T;if(!C->GetInstanceTransform(I,T,true))continue;
            const FVector X=T.GetLocation();
            if(X.Y<1200 || X.Y>6500 || FMath::Abs(X.X)>1400)continue;
            const double Width=87.+T.GetScale3D().GetMax()*18.;
            if(FVector::Dist2D(X,Path[Nearest(X)])<Width)Cull.Add(I);
        }
        if(!Cull.IsEmpty())C->RemoveInstances(Cull,true);
    }
}

int32 FSpur::Station(double Distance) const
{
    return FMath::Min(Algo::LowerBound(Arc,Distance),Arc.Num()-1);
}
int32 FSpur::Nearest(const FVector& Pos) const
{
    int32 Pick=0;double Shortest=DBL_MAX;
    for(int32 I=0;I<Path.Num();++I)
    {
        const double Ds=FVector::DistSquared2D(Pos,Path[I]);
        if(Ds<Shortest){Pick=I;Shortest=Ds;}
    }
    return Pick;
}
FVector FSpur::AtDistance(double Metres) const{return Path[Station(Metres*100.)];}
FRotator FSpur::Heading(double Metres,bool Reverse) const
{
    const auto D=AtDistance(Metres+.85)-AtDistance(Metres-.85);
    return (Reverse?-D:D).Rotation();
}

bool FSpur::Allows(const FVector& P) const
{
    if(P.Y<=1990.)return true;
    const int32 I=Nearest(P);
    // Room to circle a tree or survey station, but not to walk around the
    // hard sections onto the low-detail mountainside beyond the spur.
    const double Meander=1450.+420.*FMath::Sin(Arc[I]*.00074);
    const double Entrance=FMath::Lerp(460.,Meander,FMath::SmoothStep(1990.,3610.,P.Y));
    double Width=Entrance;
    for(const auto& Face:Faces)
    {
        const double ToFace=FMath::Max(Arc[Face.X]-Arc[I],Arc[I]-Arc[Face.Y]);
        if(ToFace<=0 && OnLine<0)return false;
        Width=FMath::Min(Width,97.+FMath::Max(0.,ToFace)*1.24);
    }
    if(FVector::DistSquared2D(P,Path[I])>Width*Width)return false;
    for(const auto& Stem:Stems)
        if(FMath::Abs(P.Y-Stem.Y)<Stem.Z+19. && FVector::DistSquared2D(P,Stem)<FMath::Square(Stem.Z+19.))return false;
    return true;
}

void FSpur::Reset()
{
    Cancel();OnLine=-1;Belt=SteppedOff=false;Transfer=0;Set=Hold=0;
    RailWatch={};RailVisible=false;
    SandWatch.Reset();StrandVisible=false;
    SkyLive=false; // invalidate old eye, not the population
    CanopyLive=false;
    Stow();
}
void FSpur::Cancel(){Direction=0;Target=-1;Bend=false;Stuck=0.;}
FString FSpur::Goal() const
{
    if(!Direction)return FString();
    return Direction>0 ? TEXT("inland"):TEXT("shore");
}
FString FSpur::Follow(const FString& Way)
{
    const int32 Sign=Way==TEXT("inland")?1:Way==TEXT("shore")?-1:0;
    if(!Sign || Scrambling())return TEXT("invalid_target");
    const FVector P=W.GetActorLocation();const int32 I=Nearest(P);
    if(FVector::Dist2D(P,Path[I])>850.)return TEXT("too_far");
    const int32 Last=Path.Num()-1;
    int32 Stop=Sign>0?Last-3:0;
    for(const auto& Face:Faces)
    {
        if(Sign>0 && I<Face.X)Stop=FMath::Min(Stop,Face.X-5);
        if(Sign<0 && I>Face.Y)Stop=FMath::Max(Stop,Face.Y+5);
    }
    if((Arc[Stop]-Arc[I])*Sign<20.)return TEXT("at_end");
    Target=Stop;Direction=Sign;Best=FMath::Abs(Arc[Target]-Arc[I])+200.;Stuck=0.;W.Touring=false;
    Bend=Sign>0 && P.Y<1280. && P.X< -365.;return {};
}
void FSpur::Describe(FJsonObject& Out) const
{
    const auto P=W.GetActorLocation();int32 I=Nearest(P);
    Out.SetNumberField(TEXT("progress"),Arc[I]/100.);
    Out.SetNumberField(TEXT("offset"),FVector::Dist2D(P,Path[I])*.01);
    Out.SetStringField(TEXT("stage"),I<75?TEXT("shore"):I<1100?TEXT("copse"):I<2320?TEXT("wash"):I<5900?TEXT("ridge"):TEXT("brow"));
    Out.SetBoolField(TEXT("rope"),Scrambling());
    Out.SetBoolField(TEXT("belt"),Belt);
    if(Scrambling())Out.SetStringField(TEXT("stage"),TEXT("scramble"));
}

bool FSpur::Walk(float Dt,FVector& Intent)
{
    if(!Guiding())return false;
    if(Intent.SizeSquared()>.06){Cancel();return false;}
    const FVector P=W.GetActorLocation();const int32 I=Nearest(P);
    if(Bend && P.X> -305.)Bend=false;
    const double Left=FMath::Abs(Arc[I]-Arc[Target]);
    const double End=FVector::Dist2D(P,Path[Target]);
    if(End<18. || Direction*(Target-I)<0){Cancel();return false;}
    if(Left+3.<Best || Bend){Best=Left;Stuck=0.;}
    else if((Stuck+=Dt)>4.8){UE_LOG(LogTemp,Warning,TEXT("LEMURIA trail blocked %.2f m"),Arc[I]*.01);Cancel();return false;}
    const double LookAhead=FMath::Min(Left,137.);
    FVector Delta=Path[Station(Arc[I]+Direction*LookAhead)]-P;
    if(Bend)Delta=FVector(-249.,1254.,88.)-P;
    const double Angle=Delta.Rotation().Yaw;
    const double Yaw=FMath::FindDeltaAngleDegrees(W.Aim.Yaw,Angle);
    W.Aim.Yaw+=FMath::Clamp(Yaw*Dt*4.6,-112.*Dt,112.*Dt);
    const double Tilt=FMath::Clamp(Delta.Rotation().Pitch*.76-9.,-31.,21.);
    W.Aim.Pitch=FMath::FInterpTo(W.Aim.Pitch,Tilt,Dt,2.1);
    const double Brake=FMath::Clamp(End/85.,.21,1.)*(1.-FMath::SmoothStep(32.,95.,FMath::Abs(Yaw)));
    Intent=Delta.GetSafeNormal2D()*Brake;
    return true;
}
