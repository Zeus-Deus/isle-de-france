#include "FreightWorks.h"
#include "IntakeCrew.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"

namespace
{
    using FHoist=Lemuria::FBrakeRig;
    FVector Along(FHoist::V At){return FVector(At.X,At.Y,At.Z)*100.;}
}

UStaticMeshComponent* FFreightWorks::Add(FPiece Piece,const TCHAR* Name,const TCHAR* Material,const FTransform& Frame)
{
    auto* Part=Piece(Name);
    if(!Part)return nullptr;
    Pieces.Add(Part);
    if(!Part->GetMaterial(0) || Part->GetMaterial(0)->GetName()!=Material)return nullptr;
    Part->SetWorldTransform(Frame);
    return Part;
}

void FFreightWorks::Clear()
{
    for(auto* Part:Pieces)Part->DestroyComponent();
    Pieces.Reset();Visible=false;
    Bed=Rings=Wheel=Shoe=Left=Right=Fork=Hatch=nullptr;
}

bool FFreightWorks::Mount(FPiece Piece,const FTransform& Frame)
{
    const auto Iron=[&](const TCHAR* Name){return Add(Piece,Name,TEXT("M_SurveyMetal"),Frame);};
    if(Add(Piece,TEXT("SM_FreightStair"),TEXT("M_Spillway"),Frame) &&
       Add(Piece,TEXT("SM_Undercroft"),TEXT("M_Spillway"),Frame) && Iron(TEXT("SM_FreightFrame")))
    {
        Bed=Iron(TEXT("SM_FreightTray"));Rings=Iron(TEXT("SM_FreightRings"));
        Wheel=Iron(TEXT("SM_FreightWheel"));Shoe=Iron(TEXT("SM_FreightShoe"));
        Left=Iron(TEXT("SM_FreightLine"));Right=Iron(TEXT("SM_FreightLine"));
        Fork=Iron(TEXT("SM_FreightFork"));Hatch=Iron(TEXT("SM_FreightHatch"));
        if(Bed && Rings && Wheel && Shoe && Left && Right && Fork && Hatch)return true;
    }
    Clear();return false;
}

bool FFreightWorks::Seal(FPiece Piece,const FTransform& Frame)
{
    // Use the stop already required in the pressure court. Close the upper
    // doorway and lay one flat across the cut, just below the paving.
    const FTransform Door(FVector(10814.,902.,0.));
    const FTransform Plate(FQuat(FVector::YAxisVector,UE_DOUBLE_PI*.5),
                           FVector(10573.,629.2,12.),FVector(.50,.54,.27));
    if(Add(Piece,TEXT("SM_Sluice"),TEXT("M_Spillway"),Door*Frame) &&
       Add(Piece,TEXT("SM_Sluice"),TEXT("M_Spillway"),Plate*Frame))return true;
    Clear();return false;
}

void FFreightWorks::Hide()
{
    for(auto* Part:Pieces)Part->SetHiddenInGame(true);
    Visible=false;
}

void FFreightWorks::Draw(const FHoist& Rig,const FTransform& Frame)
{
    if(Bed)
    {
        Bed->SetWorldTransform(FTransform(Along(Rig.Tray))*Frame);
        Rings->SetWorldTransform(FTransform(Along(Rig.Rings))*Frame);
        Fork->SetWorldTransform(FTransform(Along(Rig.Finger))*Frame);
        Hatch->SetWorldTransform(FTransform(Along(Rig.Hatch))*Frame);
        const FVector Hub=Along({FHoist::RopeX,FHoist::Mid,FHoist::Axle});
        Wheel->SetWorldTransform(FTransform(FQuat(FVector::XAxisVector,Rig.Turn),Hub)*Frame);
        Shoe->SetWorldTransform(FTransform(Hub+FVector(0.,0.,Rig.Shoe*100.))*Frame);
        const auto Line=[&](UStaticMeshComponent* Part,FHoist::V Stop,double Length)
        {
            const FVector Lower=Along({FHoist::RopeX,Stop.Y,Stop.Z+FHoist::Knot});
            Part->SetWorldTransform(FTransform(FQuat::Identity,Lower,FVector(1.,1.,Length))*Frame);
        };
        Line(Left,Rig.Tray,Rig.Left);Line(Right,Rig.Rings,Rig.Right);
    }
    if(!Visible)
    {
        for(auto* Part:Pieces)Part->SetHiddenInGame(false);
        Visible=true;
    }
}

void FFreightWorks::Describe(FJsonObject& Out,const FIntakeCrew& Crew,const FTransform& Frame,
                              const FVector& Eye,TFunctionRef<bool(FVector)> InFrame) const
{
    if(!Visible || !Bed || Bed->bHiddenInGame)return;
    // Through the inspection bay only. The slab, rails and cabinet are
    // visual geometry. Never infer a load on the other side of a shutter.
    const FVector P=Frame.InverseTransformPosition(Eye)*.01;
    if(P.X<104.7 || P.X>105.39 || P.Y<5.38 || P.Y>6.40 || P.Z< -1.98 || P.Z> -1.83)return;
    const auto Shown=[&](const UStaticMeshComponent* Part,FVector Offset)
    {
        return !Part->bHiddenInGame && InFrame(Part->GetComponentTransform().TransformPosition(Offset));
    };
    const auto Local=[&](const UStaticMeshComponent* Part)
    {
        return Frame.InverseTransformPosition(Part->GetComponentLocation())*.01;
    };
    const double Z=Local(Bed).Z;
    if(Z<=-1.42 && Shown(Bed,FVector(-23.4,0.,1.2)))Out.SetNumberField(TEXT("freight_z"),Z);
    if(P.Y>=5.74 && P.Y<=6.21 && Shown(Hatch,FVector(-2.1,-4.,16.7)))
        Out.SetNumberField(TEXT("hatch_lift"),Local(Hatch).Z-Lemuria::FBrakeRun::Foot);
    // Inspect the near slip of the top disc. At the two edges of the
    // opening the nearer side of the stack changes with the observer.
    if(Z> -2.50 || Local(Fork).X>106.34)return;
    const int32 Count=Crew.OnTray();
    if(!Count)
    {
        if(Shown(Bed,FVector(-10.,7.1,0.)))Out.SetNumberField(TEXT("freight_load"),0);
        return;
    }
    const auto* Top=Crew.LoadPart(Count);
    if(Shown(Top,FVector(9.4,P.Y<5.98?4.:-4.,4.2)))Out.SetNumberField(TEXT("freight_load"),Count);
}
