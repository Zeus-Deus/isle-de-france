#include "Spur.h"
#include "BeachWalker.h"
#include "Fieldwork.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
    const FName SandToes[]={TEXT("Toe0"),TEXT("Toe1"),TEXT("Toe2"),TEXT("Toe3"),
                            TEXT("Toe4"),TEXT("Toe5"),TEXT("Toe6"),TEXT("Toe7")};
    FVector ShellPoint(const Lemuria::FSandRunner& Crab)
    {
        return FVector(Crab.Anchor.X,Crab.Anchor.Y,Crab.Anchor.Z)*100.;
    }
}

void FSpur::MountStrand()
{
    if(Carapace)return;
    Curl=Piece(TEXT("SM_SandRefuge"));
    Shell=Piece(TEXT("SM_SandRunner"));
    const auto Abandon=[this]()
    {
        for(auto** Slot:{&Curl,&Shell})
        {
            if(*Slot)(*Slot)->DestroyComponent();
            *Slot=nullptr;
        }
        Carapace=nullptr;
        UE_LOG(LogTemp,Warning,TEXT("LEMURIA strand wildlife unavailable; shore remains open"));
    };
    for(auto* Part:{Curl,Shell})
        if(!Part || !Part->IsRegistered() || !Part->GetMaterial(0) ||
           Part->GetMaterial(0)->GetName()!=TEXT("M_SandRunner"))return Abandon();
    Carapace=Shell->CreateDynamicMaterialInstance(0);
    float Initial=0.f;
    if(!Carapace || !Carapace->GetScalarParameterValue(TEXT("Heave"),Initial) ||
       !Carapace->GetScalarParameterValue(TEXT("Alert"),Initial) ||
       !Carapace->GetScalarParameterValue(TEXT("Breath"),Initial) ||
       !Carapace->GetScalarParameterValue(TEXT("Rake"),Initial) ||
       !Carapace->GetScalarParameterValue(TEXT("Grip"),Initial))return Abandon();
    FLinearColor Tip;
    for(const auto& Name:SandToes)if(!Carapace->GetVectorParameterValue(Name,Tip))return Abandon();
    // Its footing is a small patch of the actual beach, not the smoothed
    // collision plane. The bark and the animal do not change that plane.
    const double Z=Runner.Height(Runner.HomeX,Runner.HomeY);
    Curl->SetWorldLocation(FVector(Runner.HomeX,Runner.HomeY,Z)*100.);
    Curl->SetHiddenInGame(false);
    Shell->SetEvaluateWorldPositionOffsetInRayTracing(true);
    Shell->SetBoundsScale(2.f);
}

void FSpur::PreviewStrand(int32 At)
{
    // Look into the mouth of the curl before the gate draw. No head start.
    if(At==25 && Carapace)W.Place(100.*Runner.HomeX+121.,100.*Runner.HomeY+18.,-171.,-58.);
}

void FSpur::TickStrand(double Dt,bool Rehearsal)
{
    if(!Carapace)return;
    const FVector Foot=W.GetActorLocation()*.01;
    if(!Rehearsal)Runner.Tick(Dt,Foot.X,Foot.Y);
    const bool Close=FMath::Square(Foot.X-Runner.HomeX)+FMath::Square(Foot.Y-Runner.HomeY)<24.*24.;
    if(Close!=NearStrand)
    {
        NearStrand=Close;
        Shell->SetHiddenInGame(!Close);
    }
    StrandVisible=false;
    if(!Close){SandWatch.Reset();return;}
    const FRotator Rotation(FMath::RadiansToDegrees(Runner.Pitch),FMath::RadiansToDegrees(Runner.Yaw),
                            FMath::RadiansToDegrees(Runner.Roll));
    Shell->SetWorldLocationAndRotation(FVector(Runner.X,Runner.Y,Runner.Z)*100.,Rotation);
    Carapace->SetScalarParameterValue(TEXT("Heave"),float(Runner.Heave));
    Carapace->SetScalarParameterValue(TEXT("Alert"),float(Runner.Alert));
    Carapace->SetScalarParameterValue(TEXT("Breath"),float(Runner.Breath));
    Carapace->SetScalarParameterValue(TEXT("Rake"),float(Runner.Rake));
    Carapace->SetScalarParameterValue(TEXT("Grip"),float(Runner.Grip));
    // Signed millimetres in the rig's frame. Only the body gets the offsets.
    for(int I=0;I<8;++I)
    {
        const auto& T=Runner.Toe[I];
        Carapace->SetVectorParameterValue(SandToes[I],FLinearColor(float(T.X),float(T.Y),float(T.Z),1.f));
    }
    const FVector Point=ShellPoint(Runner),To=Point-W.Eye;
    const double Dot=FVector::DotProduct(W.View.Vector(),To.GetSafeNormal());
    if(!Rehearsal && W.Field && !W.Field->AtRest() && Dot>.90 &&
       Lemuria::FSandWatch::Clear({W.Eye.X*.01,W.Eye.Y*.01,W.Eye.Z*.01},Runner.Anchor) && W.InFrame(Point))
    {
        StrandVisible=!W.GetWorld()->LineTraceTestByChannel(W.Eye,Point,ECC_Visibility,
            FCollisionQueryParams(SCENE_QUERY_STAT(StrandLife),true,&W));
    }
    SandWatch.Tick(Dt,Runner,To.Size()*.01,Dot,W.FlatVelocity.Size2D()*.01,StrandVisible);
}

void FSpur::AddStrandSight(TArray<TSharedPtr<FJsonValue>>& Entities) const
{
    if(!Carapace || !StrandVisible || !NearStrand || Shell->bHiddenInGame)return;
    const FVector Point=ShellPoint(Runner);
    auto Item=MakeShared<FJsonObject>();
    Item->SetStringField(TEXT("id"),TEXT("sandrunner"));
    Item->SetStringField(TEXT("kind"),TEXT("shore_crab"));
    Item->SetNumberField(TEXT("x"),Point.X);Item->SetNumberField(TEXT("y"),Point.Y);
    Item->SetNumberField(TEXT("z"),Point.Z);
    Item->SetNumberField(TEXT("distance"),FVector::Distance(W.Eye,Point));
    Item->SetBoolField(TEXT("in_range"),SandWatch.Ready());
    Item->SetStringField(TEXT("activity"),Runner.Alert>0.?TEXT("alert"):Runner.Rake>.2?TEXT("digging"):
                         Runner.Grip>.5?TEXT("lifting"):TEXT("watching"));
    if(SandWatch.Sifted())Item->SetBoolField(TEXT("sifted"),true);
    Entities.Add(MakeShared<FJsonValueObject>(Item));
}
