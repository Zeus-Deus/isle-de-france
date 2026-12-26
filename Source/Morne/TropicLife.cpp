#include "Spur.h"
#include "BeachWalker.h"
#include "Skiff.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"

void FSpur::MountSky()
{
    if(SkyMounted)return;
    for(auto& Part:Plumage)
    {
        auto* Bird=Part.Bird=Piece(TEXT("SM_Tropicbird"));
        if(Bird && Bird->IsRegistered() && Bird->GetMaterial(0) && Bird->GetMaterial(0)->GetName()==TEXT("M_Tropicbird"))
            Part.Quills=Bird->CreateDynamicMaterialInstance(0);
        FLinearColor Value;
        if(!Part.Quills || !Part.Quills->GetVectorParameterValue(TEXT("Stroke"),Value) ||
           !Part.Quills->GetVectorParameterValue(TEXT("Bearing"),Value) ||
           !Part.Quills->GetVectorParameterValue(TEXT("Wake"),Value))
        {
            for(auto& Other:Plumage)
            {
                if(Other.Bird)Other.Bird->DestroyComponent();
                Other=FPlumage{};
            }
            UE_LOG(LogTemp,Warning,TEXT("LEMURIA tropicbirds unavailable; coast remains open"));
            return;
        }
        // The saved local box includes the full stroke. Keep only a
        // small edge margin when the feather tips cross the frustum.
        Bird->SetBoundsScale(1.02f);
        Bird->SetEvaluateWorldPositionOffsetInRayTracing(true);
    }
    SkyMounted=true;
    UE_LOG(LogTemp,Display,TEXT("LEMURIA %d tropicbirds on the wind"),SkyFlight.Count);
}

void FSpur::TickSky(double Dt,bool Rehearsal)
{
    if(!SkyMounted)return;
    SkyLive=!Rehearsal;
    if(SkyLive)SkyFlight.Tick(Dt);
    // Cull the rig, never the bird. A bank away from the visitor still
    // changes the return track even if the visitor spends hours below.
    for(int32 I=0;I<SkyFlight.Count;++I)
    {
        auto& Part=Plumage[I];
        const auto B=SkyFlight.Sample(I);
        const auto Fold=B.Pose();
        const FVector Point=FVector(B.X,B.Y,B.Z+Fold.Bob)*100.;
        if(FVector::DistSquared(W.Eye,Point)>FMath::Square(40500.))
        {
            if(!Part.Bird->bHiddenInGame)Part.Bird->SetHiddenInGame(true);
            continue;
        }
        const FRotator Rotation(FMath::RadiansToDegrees(FMath::Atan2(B.Vz,B.Speed)),
                                FMath::RadiansToDegrees(B.Yaw),FMath::RadiansToDegrees(B.Roll));
        Part.Bird->SetWorldTransform(FTransform(Rotation,Point,FVector(B.Size)));
        Part.Quills->SetVectorParameterValue(TEXT("Stroke"),FLinearColor(float(Fold.Arm),float(Fold.Wrist),float(Fold.Twist),1.f));
        Part.Quills->SetVectorParameterValue(TEXT("Bearing"),FLinearColor(float(B.Roll),float(B.Scan),float(B.Display),1.f));
        Part.Quills->SetVectorParameterValue(TEXT("Wake"),FLinearColor(float(B.Flutter),float(B.Drive),float(2.*UE_DOUBLE_PI*B.Phase),1.f));
        if(Part.Bird->bHiddenInGame)Part.Bird->SetHiddenInGame(false);
    }
}

void FSpur::AddSkySight(TArray<TSharedPtr<FJsonValue>>& Entities) const
{
    if(!SkyMounted || !SkyLive || (W.Launch && W.Launch->InCourt()))return;
    // The sea has no visibility collision. Sample the wave under the
    // actual mask, not the swimmer's centre or the mean waterline.
    const FVector Eye=W.Eye*.01;
    if(Eye.Z<=(W.Launch?W.Launch->SurfaceAt(Eye.X,Eye.Y,W.GetWorld()->GetTimeSeconds()):0.))return;
    for(int32 I=0;I<SkyFlight.Count;++I)
    {
        const auto* Bird=Plumage[I].Bird;
        if(Bird->bHiddenInGame || !Bird->IsVisible())continue;
        const FVector Point=Bird->GetComponentLocation();
        const double Distance=FVector::Distance(W.Eye,Point);
        if(Distance>8000. || !W.InFrame(Point) || W.GetWorld()->LineTraceTestByChannel(W.Eye,Point,ECC_Visibility,
           FCollisionQueryParams(SCENE_QUERY_STAT(TropicLife),true,&W)))continue;
        const auto B=SkyFlight.Sample(I);
        auto Item=MakeShared<FJsonObject>();
        Item->SetStringField(TEXT("id"),FString::Printf(TEXT("longtail_%d"),I));
        Item->SetStringField(TEXT("kind"),TEXT("white_tailed_tropicbird"));
        Item->SetStringField(TEXT("activity"),B.Display>.65?TEXT("following"):B.Drive>.5?TEXT("beating"):TEXT("gliding"));
        Item->SetNumberField(TEXT("x"),Point.X);Item->SetNumberField(TEXT("y"),Point.Y);
        Item->SetNumberField(TEXT("z"),Point.Z);Item->SetNumberField(TEXT("distance"),Distance);
        Item->SetBoolField(TEXT("in_range"),false);
        Entities.Add(MakeShared<FJsonValueObject>(Item));
    }
}
