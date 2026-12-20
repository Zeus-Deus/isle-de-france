#include "Spur.h"
#include "BeachWalker.h"
#include "Fieldwork.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Math/RotationMatrix.h"

void FSpur::MountRail(const FTransform& Gate)
{
    // One instance in the shipped trail. Keep the floor, root exclusions
    // and hinges; the added face bears on the fixed upper cross member.
    if(RailWood || !Gate.GetScale3D().Equals(FVector::OneVector,.0001))return;
    RailWood=Piece(TEXT("SM_WarmRail"));
    Gecko=Piece(TEXT("SM_Ornata"));
    Ant=Piece(TEXT("SM_RailAnt"));
    const auto Abandon=[this]()
    {
        for(auto** Slot:{&RailWood,&Gecko,&Ant})
        {
            if(*Slot)(*Slot)->DestroyComponent();
            *Slot=nullptr;
        }
        Pigment=nullptr;
        UE_LOG(LogTemp,Warning,TEXT("LEMURIA gate wildlife unavailable; trail remains open"));
    };
    for(auto* Part:{RailWood,Ant})
        if(!Part || !Part->GetMaterial(0) || Part->GetMaterial(0)->GetName()!=TEXT("M_FieldTimber"))return Abandon();
    if(!Gecko || !Gecko->GetMaterial(0) || Gecko->GetMaterial(0)->GetName()!=TEXT("M_Ornata"))return Abandon();
    Pigment=Gecko->CreateDynamicMaterialInstance(0);
    float Initial=0.f;
    if(!Pigment || !Pigment->GetScalarParameterValue(TEXT("Breath"),Initial) ||
       !Pigment->GetScalarParameterValue(TEXT("Lookout"),Initial) ||
       !Pigment->GetScalarParameterValue(TEXT("Cycle"),Initial) ||
       !Pigment->GetScalarParameterValue(TEXT("Stride"),Initial) ||
       !Pigment->GetScalarParameterValue(TEXT("Strike"),Initial))return Abandon();
    const auto Q=Gate.GetRotation();
    RailFrame=FTransform(FRotationMatrix::MakeFromXZ(Q.GetAxisY(),-Q.GetAxisX()).ToQuat(),
                         Gate.TransformPosition(FVector(-15.9,177.,89.5)));
    RailWood->SetWorldTransform(RailFrame);
    RailWood->SetHiddenInGame(false);
    Gecko->SetEvaluateWorldPositionOffsetInRayTracing(true);
    Gecko->SetBoundsScale(1.25f);
}

void FSpur::PreviewRail(int32 At)
{
    // Between the toe and arrival views. No change to wildlife or logbook.
    if(At!=27 || !Pigment)return;
    const auto Seat=RailFrame.TransformPosition(FVector(-37.,0.,92.));
    const auto Aim=(RailFrame.GetLocation()-Seat-FVector(0,0,66.)).Rotation();
    W.Place(Seat.X,Seat.Y,Aim.Yaw,Aim.Pitch);
}

void FSpur::TickRail(double Dt,bool Rehearsal)
{
    if(!Pigment)return;
    const auto& A=RailAnimal;
    const double Range=FVector::Dist2D(W.GetActorLocation(),RailFrame.GetLocation())*.01;
    const double Speed=W.FlatVelocity.Size2D()*.01;
    const int Before=A.Meals;
    if(!Rehearsal)RailAnimal.Tick(Dt,Range,Speed,W.Crouch>.68f);
    const bool Close=Range<16.;
    if(Close!=NearRail)
    {
        NearRail=Close;Gecko->SetHiddenInGame(!Close);Ant->SetHiddenInGame(!Close || !A.Bug);
    }
    RailVisible=false;
    if(!Close){RailWatch={};return;}
    const auto Facing=[this](double Yaw){return RailFrame.GetRotation()*FQuat(FVector::UpVector,Yaw);};
    const FVector Origin=RailFrame.TransformPosition(FVector(A.At,A.Lateral(),0.));
    Gecko->SetWorldLocationAndRotation(Origin,Facing(A.Heading()));
    Pigment->SetScalarParameterValue(TEXT("Breath"),float(A.Breath));
    Pigment->SetScalarParameterValue(TEXT("Lookout"),float(A.Lookout));
    Pigment->SetScalarParameterValue(TEXT("Cycle"),float(A.Cycle));
    Pigment->SetScalarParameterValue(TEXT("Stride"),float(A.Stride));
    Pigment->SetScalarParameterValue(TEXT("Strike"),float(A.Strike));
    if(A.Bug)
    {
        const double AntYaw=FMath::Atan(.2562*FMath::Cos(.42*A.Ant+.28)+.1746*FMath::Cos(.97*A.Ant));
        Ant->SetWorldLocationAndRotation(RailFrame.TransformPosition(FVector(A.Ant,A.AntY(),0.)),
                                        Facing(AntYaw+(A.BugSign>0?PI:0.)));
    }
    if(Ant->bHiddenInGame==A.Bug)Ant->SetHiddenInGame(!A.Bug);

    // Body and shade continue to move while the player reads or turns.
    // Test the actual eye ray against both folded lips before the scene.
    const FVector LocalEye=RailFrame.InverseTransformPosition(W.Eye);
    const FVector Back(A.At,A.Lateral(),.82);
    const FVector Subject=RailFrame.TransformPosition(Back);
    const FVector To=Subject-W.Eye;
    const double Dot=FVector::DotProduct(W.View.Vector(),To.GetSafeNormal());
    // Standing absolutely still is the point. An idle input budget
    // must not erase a sighting. Only explicit Use can write a note.
    const bool Available=!Rehearsal && W.Field && !W.Field->AtRest();
    if(Available && LocalEye.Z>4. && To.SizeSquared()<FMath::Square(405.) && Dot>.912 &&
       FMath::Abs(A.At)<28.4 && FMath::Abs(Back.X+(LocalEye.X-Back.X)*(3.4-Back.Z)/(LocalEye.Z-Back.Z))<28.9 &&
       W.InFrame(Subject))
    {
        RailVisible=!W.GetWorld()->LineTraceTestByChannel(W.Eye,Subject,ECC_Visibility,
            FCollisionQueryParams(SCENE_QUERY_STAT(RailWatch),true,&W));
    }
    if(!Available){RailWatch={};return;}
    RailWatch.Tick(Dt,To.Size()*.01,Dot,RailVisible,Speed,A.Meals>Before);
}

void FSpur::AddRailSight(TArray<TSharedPtr<FJsonValue>>& Entities) const
{
    if(!Pigment || !RailVisible || !NearRail || Gecko->bHiddenInGame)return;
    // Only the visible animal, never a marker for its retreat or the ant.
    auto Item=MakeShared<FJsonObject>();
    Item->SetStringField(TEXT("id"),TEXT("ornata"));
    Item->SetStringField(TEXT("kind"),TEXT("day_gecko"));
    const auto Point=Gecko->GetComponentTransform().TransformPosition(FVector(0,0,.82));
    Item->SetNumberField(TEXT("x"),Point.X);Item->SetNumberField(TEXT("y"),Point.Y);
    Item->SetNumberField(TEXT("z"),Point.Z);
    Item->SetNumberField(TEXT("distance"),FVector::Distance(W.Eye,Point));
    Item->SetBoolField(TEXT("in_range"),RailWatch.Ready());
    Item->SetStringField(TEXT("activity"),RailAnimal.Alarm>0.?TEXT("fleeing"):RailAnimal.Strike>.15?TEXT("striking"):RailAnimal.Hunting()?TEXT("stalking"):
                        RailAnimal.Stride>.01?TEXT("moving"):TEXT("still"));
    if(RailWatch.Strike())Item->SetBoolField(TEXT("caught_ant"),true);
    Entities.Add(MakeShared<FJsonValueObject>(Item));
}
