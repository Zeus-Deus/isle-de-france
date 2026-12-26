#include "Skiff.h"
#include "BeachWalker.h"
#include "BeachRecorder.h"
#include "Fieldwork.h"
#include "Spur.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"

void FSkiff::PrepareLagoon()
{
    // The pair is optional as a unit. A partial art update cannot break
    // boarding, the original shoal, or the cleaner at the offshore crown.
    for(auto& Pool:LagoonViews)for(int32 I=0;I<=Lagoon.School;++I)
    {
        const bool Jack=I==Lagoon.School;
        auto* Part=Pool.Fish[I]=T.Piece(Jack?TEXT("SM_Bluefin"):TEXT("SM_Hardyhead"));
        if(Part && Part->GetMaterial(0) && Part->GetMaterial(0)->GetName()==TEXT("M_LagoonFish"))
            Pool.Skin[I]=Part->CreateDynamicMaterialInstance(0);
        float Initial=0.f;
        if(!Pool.Skin[I] || !Pool.Skin[I]->GetScalarParameterValue(TEXT("Stroke"),Initial) ||
           !Pool.Skin[I]->GetScalarParameterValue(TEXT("Effort"),Initial))
        {
            for(auto& Group:LagoonViews)
            {
                for(auto* Fish:Group.Fish)if(Fish)Fish->DestroyComponent();
                Group=FLagoonView{};
            }
            UE_LOG(LogTemp,Warning,TEXT("LEMURIA lagoon fish unavailable; reef unchanged"));
            return;
        }
        Part->SetBoundsScale(1.34f);
        if(Jack)Part->SetEvaluateWorldPositionOffsetInRayTracing(true);
        else Part->SetVisibleInRayTracing(false);
    }
    UE_LOG(LogTemp,Display,TEXT("LEMURIA lagoon %d banks, %d silversides per bank"),Lagoon.Sites,Lagoon.School);
}

void FSkiff::LagoonPose(double Dt)
{
    if(!LagoonViews[0].Fish[0])return;
    const double Now=W.GetWorld()->GetTimeSeconds();
    const auto Feet=W.GetActorLocation()*.01;
    const bool Wade=!On() && !Court.Inside && Feet.Z<.2 && Feet.Z<Wave(Feet.X,Feet.Y,Now)-.035;
    Lemuria::FLagoonLife::FBather Bather{{Feet.X,Feet.Y},{W.FlatVelocity.X*.01,W.FlatVelocity.Y*.01},Wade};
    if(Swimming())Bather={{Swimmer.X,Swimmer.Y},{Swimmer.U,Swimmer.V},!Court.Inside};
    Lagoon.Tick(Chart,Wave,Crew.Hull,Bather,Now,Dt);

    // No three home disks overlap. Keep the same component per resident
    // while in range, even when crossing between two neighbouring banks.
    const auto Eye=W.Eye*.01;
    const auto Close=[&](int32 K)
    {
        const auto Home=Lagoon.Banks[K].Home;
        return FVector::DistSquared(Eye,FVector(Home.X,Home.Y,0.))<FMath::Square(16.);
    };
    for(auto& Pool:LagoonViews)if(Pool.Site>=0 && !Close(Pool.Site))
    {
        for(auto* Fish:Pool.Fish)Fish->SetHiddenInGame(true);
        Pool.Site=-1;
    }
    for(int32 K=0;K<Lagoon.Sites;++K)
    {
        if(!Close(K) || LagoonViews[0].Site==K || LagoonViews[1].Site==K)continue;
        for(auto& Pool:LagoonViews)if(Pool.Site<0){Pool.Site=K;break;}
    }
    for(auto& Pool:LagoonViews)if(Pool.Site>=0)
    {
        for(int32 I=0;I<=Lagoon.School;++I)
        {
            const auto F=Lagoon.Pose(Pool.Site,I);
            const FRotator Rotation(FMath::RadiansToDegrees(F.Pitch),FMath::RadiansToDegrees(F.Yaw),
                                     FMath::RadiansToDegrees(F.Roll));
            auto* Part=Pool.Fish[I];
            Part->SetWorldTransform(FTransform(Rotation,FVector(F.P.X,F.P.Y,F.Z)*100.,FVector(F.Scale)));
            Pool.Skin[I]->SetScalarParameterValue(TEXT("Stroke"),float(FMath::Frac(F.Stroke)));
            Pool.Skin[I]->SetScalarParameterValue(TEXT("Effort"),float(F.Effort));
            if(Part->bHiddenInGame)Part->SetHiddenInGame(false);
        }
    }
}

void FSkiff::DescribeLagoon(FJsonObject& Out) const
{
    // Don't report through the reflective surface, a book, or a raised
    // wrist. No target, timer, population count or offscreen alarm source.
    if(!Swimming() || !Swimmer.Wet || Court.Inside || InPreview || W.Rehearsal ||
       (W.Recorder && !W.Recorder->Capturing()) || LiftGauge>.15 || !W.Field || W.Field->AtRest())return;
    const double Now=W.GetWorld()->GetTimeSeconds();
    const auto Craft=FrameAtSea();
    const auto Seen=[&](const UStaticMeshComponent* Fish)
    {
        if(!Fish || Fish->bHiddenInGame || !Fish->IsVisible())return false;
        const FVector Point=Fish->GetComponentLocation();
        const FVector Ray=Point-W.Eye;
        if(Ray.SizeSquared()>FMath::Square(335.) || FVector::DotProduct(Ray.GetSafeNormal(),W.View.Vector())<.935 ||
           !W.InFrame(Point))return false;
        // Unlike the visibility trace, include non-colliding rock inserts
        // and the pawn's own mould, skeg and ladder in the sight test.
        for(int32 I=0;I<=32;++I)
        {
            const auto P=W.Eye+Ray*(I/32.);
            const auto Local=Craft.InverseTransformPosition(P);
            if(Local.X>-275. && Local.X<306. && FMath::Abs(Local.Y)<125. && Local.Z>-71.)return false;
            const auto M=P*.01;
            if(M.Z<.02-Chart.Depth(M.X,M.Y) || M.Z>Wave(M.X,M.Y,Now)-.025)return false;
        }
        return !W.GetWorld()->LineTraceTestByChannel(W.Eye,Point,ECC_Visibility,
            FCollisionQueryParams(SCENE_QUERY_STAT(LagoonWatch),true,&W));
    };
    auto Entities=Out.GetArrayField(TEXT("entities"));
    for(const auto& Pool:LagoonViews)if(Pool.Site>=0)
    {
        // One readable individual of each kind suffices, not 16 telemetry
        // entries for a school. IDs follow the actual fish across turns.
        for(int32 Kind=0;Kind<2;++Kind)
        {
            const bool Jack=Kind!=0;
            for(int32 I=Jack?Lagoon.School:0;I<(Jack?Lagoon.School+1:Lagoon.School);++I)
            {
                const auto* Fish=Pool.Fish[I];
                if(!Seen(Fish))continue;
                const auto Point=Fish->GetComponentLocation();
                const auto F=Lagoon.Pose(Pool.Site,I);
                auto Item=MakeShared<FJsonObject>();
                Item->SetStringField(TEXT("id"),FString::Printf(TEXT("lagoon_%d_%d"),Pool.Site,I));
                Item->SetStringField(TEXT("kind"),Jack?TEXT("bluefin_trevally"):TEXT("hardyhead_silverside"));
                Item->SetNumberField(TEXT("x"),Point.X);Item->SetNumberField(TEXT("y"),Point.Y);
                Item->SetNumberField(TEXT("z"),Point.Z);Item->SetNumberField(TEXT("distance"),FVector::Distance(W.Eye,Point));
                Item->SetBoolField(TEXT("in_range"),false);
                Item->SetStringField(TEXT("activity"),F.Effort>.69?TEXT("darting"):
                    !Jack && F.Pitch>.11?TEXT("rising"):TEXT("swimming"));
                Entities.Add(MakeShared<FJsonValueObject>(Item));
                break;
            }
        }
    }
    Out.SetArrayField(TEXT("entities"),MoveTemp(Entities));
}
