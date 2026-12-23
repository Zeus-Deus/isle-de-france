#include "ProofWorks.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
    using FBed=Lemuria::FProofBench;
    using FWindow=Lemuria::FProofWindow;
}

bool FProofWorks::Mount(TFunctionRef<UStaticMeshComponent*(const TCHAR*)> Piece,const FTransform& Room)
{
    if(!Pieces.IsEmpty())return false;
    auto* Ink=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/LeMorne/Materials/M_WatchRoll.M_WatchRoll"));
    if(!Ink || !LoadObject<UTexture2D>(nullptr,TEXT("/Game/LeMorne/Textures/T_ProofSilver.T_ProofSilver")) ||
       !LoadObject<UTexture2D>(nullptr,TEXT("/Game/LeMorne/Textures/T_ProofRest.T_ProofRest")) ||
       !LoadObject<UTexture2D>(nullptr,TEXT("/Game/LeMorne/Textures/T_WatchCopies.T_WatchCopies")))return false;
    const auto Fail=[this]()
    {
        for(auto* Part:Pieces)Part->DestroyComponent();
        Pieces.Reset();Bed=Pulls=Hinge=Plate=Latch=Paper=Legs=nullptr;Page=nullptr;
        return false;
    };
    const auto Fit=[&](const TCHAR* Name,const TCHAR* Finish,const FTransform& Seat)->UStaticMeshComponent*
    {
        auto* Part=Piece(Name);
        if(!Part)return nullptr;
        Pieces.Add(Part);
        if(!Part->IsRegistered() || !Part->GetStaticMesh() || Part->GetStaticMesh()->GetName()!=Name ||
           !Part->GetMaterial(0) || Part->GetMaterial(0)->GetName()!=Finish)return nullptr;
        Part->SetWorldTransform(Seat);return Part;
    };
    Floor=Room;
    Base=FTransform(FRotator(-FBed::Tilt,90.,0.),FVector(FBed::X,FBed::Y,FBed::Z)*100.)*Room;
    Stop=FTransform(FRotator(-FBed::Tilt,90.,0.),FVector(FBed::X,FBed::LatchY,FBed::Z)*100.)*Room;
    Window=FTransform(FRotator(-Lemuria::FRunSight::Tilt,0.,0.),FVector(FWindow::X,FWindow::Y,FWindow::Z)*100.)*Room;
    Bed=Fit(TEXT("SM_ProofBed"),TEXT("M_SurveyMetal"),Base);
    Pulls=Fit(TEXT("SM_ProofRub"),TEXT("M_ProofRub"),Base);
    Hinge=Fit(TEXT("SM_ProofLeaf"),TEXT("M_SurveyMetal"),Base);
    Plate=Fit(TEXT("SM_ProofGlass"),TEXT("M_ProofGlass"),Base);
    Latch=Fit(TEXT("SM_ProofLatch"),TEXT("M_SurveyMetal"),Stop);
    Legs=Fit(TEXT("SM_OvenRail"),TEXT("M_SurveyMetal"),Room);
    Paper=Fit(TEXT("SM_Carbon"),TEXT("M_Carbon"),Window);
    if(!Bed || !Pulls || !Hinge || !Plate || !Latch || !Legs || !Paper)return Fail();
    Page=Paper->CreateDynamicMaterialInstance(0,Ink);
    if(!Page || Paper->GetMaterial(0)!=Page)return Fail();
    float Initial=0.f;
    for(auto Key:{TEXT("Leaf"),TEXT("LastLeaf"),TEXT("Feed"),TEXT("Select")})
        if(!Page->GetScalarParameterValue(Key,Initial))return Fail();
    Plate->SetCastShadow(false);
    return true;
}

FTransform FProofWorks::Rotated(double Degrees) const
{
    return FTransform(FQuat(FVector::ZAxisVector,FMath::DegreesToRadians(Degrees)))*Base;
}

void FProofWorks::Hide()
{
    if(!Shown)return;
    for(auto* Part:Pieces)Part->SetHiddenInGame(true);
    Shown=false;Last=-1.;
}

void FProofWorks::Draw(double Degrees,const Lemuria::FPressRoll& Roll)
{
    if(!Ready())return;
    if(Last!=Degrees)
    {
        const FTransform Leaf=Rotated(Degrees);
        Hinge->SetWorldTransform(Leaf);Plate->SetWorldTransform(Leaf);Last=Degrees;
    }
    Page->SetScalarParameterValue(TEXT("Leaf"),float(Roll.To));
    Page->SetScalarParameterValue(TEXT("LastLeaf"),float(Roll.From));
    Page->SetScalarParameterValue(TEXT("Feed"),float(Roll.Feed()));
    Page->SetScalarParameterValue(TEXT("Select"),float(Roll.Selection()));
    if(!Shown)
    {
        for(auto* Part:Pieces)Part->SetHiddenInGame(false);
        Shown=true;
    }
}

bool FProofWorks::Aligned(double Degrees) const
{
    if(!Shown || !Ready())return false;
    for(const auto* Part:Pieces)if(!Part->IsRegistered() || Part->bHiddenInGame)return false;
    const FTransform Leaf=Rotated(Degrees);
    return Plate->GetComponentTransform().Equals(Leaf,.001) && Hinge->GetComponentTransform().Equals(Leaf,.001) &&
           Bed->GetComponentTransform().Equals(Base,.001) && Pulls->GetComponentTransform().Equals(Base,.001) &&
           Latch->GetComponentTransform().Equals(Stop,.001) && Paper->GetComponentTransform().Equals(Window,.001) &&
           Legs->GetComponentTransform().Equals(Floor,.001) && Paper->GetMaterial(0)==Page;
}

bool FProofWorks::Legible(const Lemuria::FPressRoll& Roll) const
{
    return Shown && Roll.Held(Roll.To) && Page->K2_GetScalarParameterValue(TEXT("Feed"))==1.f &&
           Page->K2_GetScalarParameterValue(TEXT("Leaf"))==float(Roll.To) && Mark()==Roll.Selection();
}

double FProofWorks::Mark() const {return Page->K2_GetScalarParameterValue(TEXT("Select"));}

FVector FProofWorks::Centre() const
{
    return Plate->GetComponentTransform().TransformPosition(FVector(0.,FBed::Offset*100.,0.));
}

double FProofWorks::Angle() const
{
    const auto Axis=Base.InverseTransformVectorNoScale(Plate->GetComponentTransform().GetUnitAxis(EAxis::Y));
    return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Axis.Y,-1.,1.)));
}
