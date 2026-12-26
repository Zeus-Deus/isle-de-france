#include "Spur.h"
#include "BeachWalker.h"
#include "ShoreSound.h"
#include "Skiff.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
    FVector Twig(PicPic::Vec P){return FVector(P.x,P.y,P.z);}

    const TCHAR* Foraging(PicPic::Action Act)
    {
        switch(Act)
        {
            case PicPic::Action::Glean: return TEXT("gleaning");
            case PicPic::Action::Hop: return TEXT("hopping");
            case PicPic::Action::Flight: return TEXT("flying");
            case PicPic::Action::Settle: return TEXT("settling");
            case PicPic::Action::Watch: return TEXT("watching");
            default: return TEXT("searching");
        }
    }
}

void FSpur::MountCanopy()
{
    if(Canopy[0].Spray)return;
    auto Abandon=[this]()
    {
        for(auto& Crown:Canopy)
        {
            if(Crown.Spray)Crown.Spray->DestroyComponent();
            Crown.Spray=nullptr;
            for(auto& Part:Crown.Group)
            {
                if(Part.Bird)Part.Bird->DestroyComponent();
                Part=FPlumage{};
            }
        }
        UE_LOG(LogTemp,Warning,TEXT("LEMURIA canopy wildlife unavailable; forest remains open"));
    };
    auto Ready=[](UStaticMeshComponent* Part,const TCHAR* Material)
    {
        if(!Part || !Part->IsRegistered() || !Part->GetMaterial(0) || Part->GetMaterial(0)->GetName()!=Material)return false;
        Part->SetGenerateOverlapEvents(false);
        return true;
    };
    for(int32 Site=0;Site<UE_ARRAY_COUNT(Canopy);++Site)
    {
        auto& Crown=Canopy[Site];
        Crown.Spray=Piece(TEXT("SM_PicPicSpray"));
        if(!Ready(Crown.Spray,TEXT("M_PicPicSpray")))return Abandon();
        const auto& Tree=PicPic::Sites[Site];
        Crown.Spray->SetWorldLocationAndRotation(Twig(Tree.root),FRotator(0,Tree.yaw,0));
        if(Crown.Flock.count()>UE_ARRAY_COUNT(Crown.Group))return Abandon();
        for(int32 I=0;I<Crown.Flock.count();++I)
        {
            auto& Part=Crown.Group[I];
            Part.Bird=Piece(TEXT("SM_PicPic"));
            if(!Ready(Part.Bird,TEXT("M_PicPic")))return Abandon();
            // Avoid a ray-traced ghost of the folded wing. Raster shadows follow WPO.
            Part.Bird->SetVisibleInRayTracing(false);
            Part.Quills=Part.Bird->CreateDynamicMaterialInstance(0);
            FLinearColor Value;
            if(!Part.Quills || !Part.Quills->GetVectorParameterValue(TEXT("Wing"),Value) ||
               !Part.Quills->GetVectorParameterValue(TEXT("Neck"),Value) ||
               !Part.Quills->GetVectorParameterValue(TEXT("Fan"),Value))return Abandon();
        }
    }
    UE_LOG(LogTemp,Display,TEXT("LEMURIA Pic-Pic: %d and %d under the canopy"),Canopy[0].Flock.count(),Canopy[1].Flock.count());
}

void FSpur::HearCanopy() const
{
    if(!W.Sound)return;
    if(CanopyLive && !(W.Launch && W.Launch->InCourt()))
        for(const auto& Crown:Canopy)
            if(Crown.Spray && FVector::DistSquared(W.Eye,Crown.Spray->GetComponentLocation())<FMath::Square(1800.))
            {
                W.Sound->CanopySound.Track(Crown.Flock,{W.Eye.X,W.Eye.Y,W.Eye.Z},W.View.Yaw);
                return;
            }
    W.Sound->CanopySound.Leave();
}

void FSpur::TickCanopy(double Dt,bool Rehearsal)
{
    CanopyLive=!Rehearsal;
    for(auto& Crown:Canopy)
    {
        if(!Crown.Spray)continue;
        Crown.Flock.advance(Dt,{W.Eye.X,W.Eye.Y,W.Eye.Z},W.FlatVelocity.Size2D(),Rehearsal);
        const double Range=FVector::DistSquared(W.Eye,Crown.Spray->GetComponentLocation());
        const bool ShowSpray=Range<FMath::Square(Crown.Spray->bHiddenInGame?3800.:4200.);
        if(Crown.Spray->bHiddenInGame==ShowSpray)Crown.Spray->SetHiddenInGame(!ShowSpray);
        if(Range>FMath::Square(Crown.Draw?2400.:2000.))
        {
            if(Crown.Draw)for(int32 I=0;I<Crown.Flock.count();++I)Crown.Group[I].Bird->SetHiddenInGame(true);
            Crown.Draw=false;
            continue;
        }
        for(int32 I=0;I<Crown.Flock.count();++I)
        {
            const auto Pose=Crown.Flock.pose(I);
            auto& Part=Crown.Group[I];
            Part.Bird->SetWorldLocationAndRotation(Twig(Pose.at),FRotator(Pose.pitch,Pose.yaw,Pose.roll));
            Part.Quills->SetVectorParameterValue(TEXT("Wing"),FLinearColor(Pose.spread,Pose.stroke,Pose.flex));
            Part.Quills->SetVectorParameterValue(TEXT("Neck"),FLinearColor(Pose.look,Pose.dip,Pose.lean));
            Part.Quills->SetVectorParameterValue(TEXT("Fan"),FLinearColor(Pose.tail,Pose.tuck,Pose.feed));
            if(!Crown.Draw)Part.Bird->SetHiddenInGame(false);
        }
        Crown.Draw=true;
    }
    HearCanopy();
}

void FSpur::AddCanopySight(TArray<TSharedPtr<FJsonValue>>& Entities) const
{
    if(!CanopyLive || (W.Launch && W.Launch->InCourt()))return;
    if(!Canopy[0].Draw && !Canopy[1].Draw)return;
    const FVector Eye=W.Eye*.01;
    if(Eye.Z<=(W.Launch?W.Launch->SurfaceAt(Eye.X,Eye.Y,W.GetWorld()->GetTimeSeconds()):0.))return;
    for(int32 Site=0;Site<UE_ARRAY_COUNT(Canopy);++Site)
    {
        const auto& Crown=Canopy[Site];
        if(!Crown.Draw || Crown.Spray->bHiddenInGame)continue;
        for(int32 I=0;I<Crown.Flock.count();++I)
        {
            const auto* Bird=Crown.Group[I].Bird;
            if(Bird->bHiddenInGame || !Bird->IsVisible())continue;
            const FVector Point=Bird->GetComponentLocation()+FVector(0,0,2.5);
            const double Distance=FVector::Distance(W.Eye,Point);
            if(Distance>750. || !W.InFrame(Point) || W.GetWorld()->LineTraceTestByChannel(W.Eye,Point,ECC_Visibility,
               FCollisionQueryParams(SCENE_QUERY_STAT(PicPic),true,&W)))continue;
            const auto Pose=Crown.Flock.pose(I);
            auto Item=MakeShared<FJsonObject>();
            Item->SetStringField(TEXT("id"),FString::Printf(TEXT("picpic_%d_%d"),Site,I));
            Item->SetStringField(TEXT("kind"),TEXT("mauritius_grey_white_eye"));
            Item->SetStringField(TEXT("activity"),Foraging(Pose.action));
            Item->SetNumberField(TEXT("x"),Point.X);Item->SetNumberField(TEXT("y"),Point.Y);
            Item->SetNumberField(TEXT("z"),Point.Z);Item->SetNumberField(TEXT("distance"),Distance);
            Item->SetBoolField(TEXT("in_range"),false);
            Entities.Add(MakeShared<FJsonValueObject>(Item));
        }
    }
}
