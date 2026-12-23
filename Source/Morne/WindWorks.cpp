#include "WindWorks.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"

namespace
{
    using FStand=Lemuria::FWindStand;
    using FLine=Lemuria::FWindRig;
    using K=FStand::EPart;
    const TCHAR* const Hardware[]={
        TEXT("SM_WindBed"),TEXT("SM_WindRack"),TEXT("SM_WindRail"),TEXT("SM_EastThroat"),
        TEXT("SM_PeelTray"),TEXT("SM_Rind"),TEXT("SM_PeelFork"),TEXT("SM_DrawHead"),
        TEXT("SM_WindSail"),TEXT("SM_EastGate"),TEXT("SM_EastTell"),TEXT("SM_ClutchWheel"),TEXT("SM_ReedTube")
    };
    static_assert(UE_ARRAY_COUNT(Hardware)==int(K::Reed)+1);
    FTransform Place(const FStand::FSeat& S,const FTransform& Frame)
    {
        const FQuat Rotation=S.XTurn!=0.?FQuat(FVector::XAxisVector,S.XTurn):
                             S.YTurn!=0.?FQuat(FVector::YAxisVector,S.YTurn):FQuat::Identity;
        return FTransform(Rotation,FVector(S.At.X,S.At.Y,S.At.Z)*100.,FVector(S.Size,S.Size,1.))*Frame;
    }
}

bool FWindWorks::Mount(TFunctionRef<UStaticMeshComponent*(const TCHAR*)> Piece,const FTransform& Frame)
{
    if(!Parts.IsEmpty())return false;
    const FStand Layout(FLine::Pose({}));
    for(const auto& Seat:Layout.Parts)
    {
        const auto* Name=Hardware[int(Seat.Kind)];
        auto* Part=Piece(Name);
        if(Part)Parts.Add(Part);
        const TCHAR* Finish=Seat.Kind==K::Bed?TEXT("M_Spillway"):TEXT("M_SurveyMetal");
        if(!Part || !Part->IsRegistered() || !Part->GetStaticMesh() || Part->GetStaticMesh()->GetName()!=Name ||
           !Part->GetMaterial(0) || Part->GetMaterial(0)->GetName()!=Finish)
        {
            for(auto* Made:Parts)Made->DestroyComponent();
            Parts.Reset();return false;
        }
        Part->SetWorldTransform(Place(Seat,Frame));
    }
    return true;
}

void FWindWorks::Hide()
{
    if(!Visible)return;
    for(auto* Part:Parts)Part->SetHiddenInGame(true);
    Visible=false;
}

void FWindWorks::Draw(const FLine& Rig,const FTransform& Frame)
{
    if(!Ready())return;
    // Update before revealing: a whole wash can pass between visits.
    if(!Visible || Rig.Turn!=Last.Turn || Rig.Tray.X!=Last.Tray.X || Rig.Tray.Z!=Last.Tray.Z || Rig.Tell!=Last.Tell)
    {
        const FStand Layout(Rig);
        for(int I=FStand::Fixed;I<FStand::Count;++I)
        {
            const auto& S=Layout.Parts[I];
            if(Visible && (S.Kind==K::Sail?Rig.Turn==Last.Turn:S.Kind==K::Gate?Rig.Intake==Last.Intake:
               S.Kind==K::Cuff?Rig.Tell==Last.Tell:Rig.Tray.X==Last.Tray.X && Rig.Tray.Z==Last.Tray.Z))continue;
            Parts[I]->SetWorldTransform(Place(S,Frame));
        }
        Last=Rig;
    }
    if(!Visible)
    {
        for(auto* Part:Parts)Part->SetHiddenInGame(false);
        Visible=true;
    }
}

void FWindWorks::Describe(FJsonObject& Out,const FTransform& Frame,const FVector& Eye,
                            TFunctionRef<bool(FVector)> InFrame) const
{
    // These are observations only. Don't give the route, dose or work clock
    // away through the wall; only a person inside the three doors can see in.
    const FVector P=Frame.InverseTransformPosition(Eye)*.01;
    if(P.Y> -13.194 || P.Y< -16.17 || P.X<75.44 || P.X>83.48 || P.Z<.8 || P.Z>2.32)return;
    Out.SetBoolField(TEXT("wind_available"),Ready() && Visible);
    if(!Ready() || !Visible)return;
    const FStand Layout(Last);
    const UStaticMeshComponent *Drawer=nullptr,*Sail=nullptr,*Cuff=nullptr,*Gate=nullptr;
    bool Supported=true;
    for(int I=0;I<FStand::Count;++I)
    {
        const auto* Part=Parts[I];const auto& Seat=Layout.Parts[I];
        Supported&=Part->IsRegistered() && !Part->bHiddenInGame &&
                    Part->GetComponentTransform().Equals(Place(Seat,Frame),.001);
        if(Seat.Kind==K::Tray)Drawer=Part;
        if(Seat.Kind==K::Sail)Sail=Part;
        if(Seat.Kind==K::Cuff)Cuff=Part;
        if(Seat.Kind==K::Gate)Gate=Part;
    }
    const auto Seen=[&](const UStaticMeshComponent* Part,FVector Offset,double Limit)
    {
        if(!Part || Part->bHiddenInGame || !Part->IsRegistered())return false;
        const FVector Point=Part->GetComponentTransform().TransformPosition(Offset);
        return FVector::DistSquared(Eye,Point)<Limit*Limit && InFrame(Point);
    };
    if(Seen(Drawer,FVector::ZeroVector,485.))
    {
        const auto Weight=Frame.InverseTransformPosition(Drawer->GetComponentLocation());
        Out.SetNumberField(TEXT("wind_drawer_x"),Weight.X*.01);
        Out.SetNumberField(TEXT("wind_drawer_z"),Weight.Z*.01);
        Out.SetBoolField(TEXT("wind_supported"),Supported);
    }
    if(Seen(Sail,FVector::ZeroVector,314.))
    {
        const auto Axis=Frame.InverseTransformVectorNoScale(Sail->GetComponentTransform().GetUnitAxis(EAxis::Y));
        Out.SetNumberField(TEXT("wind_sail"),FMath::Atan2(Axis.Z,Axis.Y));
    }
    if(P.X>81.5 && Gate && Seen(Cuff,FVector(0.,0.,-19.),245.) && Supported)
    {
        const auto Axis=Frame.InverseTransformVectorNoScale(Cuff->GetComponentTransform().GetUnitAxis(EAxis::Z));
        Out.SetNumberField(TEXT("wind_cuff"),FMath::Atan2(Axis.X,Axis.Z));
        Out.SetNumberField(TEXT("wind_intake"),Frame.InverseTransformPosition(Gate->GetComponentLocation()).Z*.01);
    }
}
