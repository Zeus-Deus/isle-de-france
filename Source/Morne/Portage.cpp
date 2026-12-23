#include "Portage.h"
#include "Skiff.h"
#include "BeachWalker.h"
#include "Fieldwork.h"
#include "LoadRig.h"
#include "Spur.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"

namespace
{
    using FLoad=Lemuria::FPortage;
    using FRig=Lemuria::FLoadRig;
    using FWeir=Lemuria::FWeir;
    FVector Cm(FRig::V P){return FVector(P.X,P.Y,P.Z)*100.;}
    FTransform Survey()
    {
        return FTransform(FRotator(0.,FWeir::Heading,0.),FVector(FWeir::East,FWeir::North,FWeir::Level)*100.);
    }
    FTransform Post(const FTransform& Frame,int32 Id,FLoad::FGrip Fingers)
    {
        const double Side=Id?1.:-1.;
        // Palm inward, thumb under the lip. Reflect the skin once, not
        // the rotation. The gilded post leans fourteen degrees forward.
        const FQuat Palm(.557207747523,-Side*.557207747523,.435338404118,-Side*.435338404118);
        return FTransform(Frame.GetRotation()*Palm,Frame.TransformPosition(Cm(FRig::Wrist(Side,Fingers))),FVector(1.,Side,1.));
    }
}

struct FPortageMount
{
    UStaticMeshComponent *Cradle=nullptr,*Hearth=nullptr,*Fan=nullptr,*Tray=nullptr,*Clay=nullptr;
    UStaticMeshComponent* Gloves[2][4]={};
    int32 Skin[2]={};
    void Present(bool Show,bool Loaded,const FTransform& At,double Turn)
    {
        for(auto* Part:{Cradle,Hearth,Fan})Part->SetHiddenInGame(!Show);
        Tray->SetHiddenInGame(!Show || !Loaded);Clay->SetHiddenInGame(!Show || !Loaded);
        if(!Show)return;
        Fan->SetWorldTransform(FTransform(FQuat(FVector::XAxisVector,Turn),Cm(FRig::Axis))*Survey());
        if(Loaded)
        {
            Tray->SetWorldTransform(At);
            Clay->SetWorldTransform(FTransform(FVector(0.,0.,2.2))*At);
        }
    }
};

void FSkiff::MountPortage()
{
    auto Set=MakeShared<FPortageMount>();
    TArray<UStaticMeshComponent*> Pieces;
    const auto Mount=[&](const TCHAR* Name,const TCHAR* Finish=TEXT("M_SurveyMetal"))
    {
        auto* Piece=T.Piece(Name);
        if(Piece)
        {
            Pieces.Add(Piece);
            if(!Piece->IsRegistered() || !Piece->GetMaterial(0) || Piece->GetMaterial(0)->GetName()!=Finish)
                return (UStaticMeshComponent*)nullptr;
            Piece->SetWorldTransform(Survey());
        }
        return Piece;
    };
    Set->Cradle=Mount(TEXT("SM_FilterCradle"));Set->Hearth=Mount(TEXT("SM_FilterHearth"));
    Set->Fan=Mount(TEXT("SM_FilterFan"));Set->Tray=Mount(TEXT("SM_FilterSling"));Set->Clay=Mount(TEXT("SM_ClayDisc"));
    bool Ready=Set->Cradle && Set->Hearth && Set->Fan && Set->Tray && Set->Clay;
    const TCHAR* Shapes[]={TEXT("SM_BearHand1"),TEXT("SM_BearHand2"),TEXT("SM_BearHand3"),TEXT("SM_BearHand4")};
    for(auto& Side:Set->Gloves)for(int32 I=0;I<4;++I)
    {
        Side[I]=Mount(Shapes[I],TEXT("M_Stride"));
        Ready&=Side[I]!=nullptr;
    }
    if(Ready){Goods=Set;return;}
    for(auto* Part:Pieces)Part->DestroyComponent();
    UE_LOG(LogTemp,Warning,TEXT("LEMURIA spare cradle unavailable; laundry remains open"));
}

void FSkiff::HideBearHands()
{
    if(!Goods)return;
    for(int32 I=0;I<2;++I)
    {
        if(Goods->Skin[I])Goods->Gloves[I][Goods->Skin[I]-1]->SetHiddenInGame(true);
        Goods->Skin[I]=0;
    }
}

void FSkiff::ResetPortage()
{
    if(SpareCarry.Full() && W.Field)W.Field->StoryState().Shift.GiveBack();
    SpareCarry={};Court.Laden=false;
    if(!Goods)return;
    HideBearHands();Goods->Present(false,false,FTransform::Identity,0.);
}

void FSkiff::WarmPortage(int32 At)
{
    // These are prewarm draws only. Do not start a job or touch stock.
    if(At>=24){Goods->Present(false,false,FTransform::Identity,0.);return;}
    const auto Station=At<16?FLoad::Shelf:FLoad::Hearth;
    const auto Frame=FTransform(Cm(Station))*Survey();
    Goods->Present(true,true,Frame,.13*At);
    if(At>=16)return;
    constexpr double Outside[]={28.,18.,5.,0.};
    const int32 Index=At/4;
    for(int32 I=0;I<2;++I)
    {
        Goods->Skin[I]=Index+1;
        auto* Skin=Goods->Gloves[I][Index];
        Skin->SetWorldTransform(Post(Frame,I,{Index+1,Outside[Index]}));
        Skin->SetHiddenInGame(false);
    }
}

FTransform FSkiff::SlingFrame() const
{
    const auto A=FWeir::Local(Swimmer.X,Swimmer.Y);
    const auto Frame=FRig::Place({A.X,A.Y,Swimmer.Z-FWeir::Level},FMath::UnwindDegrees(TrimYaw-FWeir::Heading),
                                 SpareCarry.Pose(),SpareCarry.AtHearth(),Swimmer.Effort,DryStep);
    return FTransform(FRotator(0.,Frame.Yaw,0.),Cm(Frame.At))*Survey();
}

void FSkiff::BearArm(int32 Id,FVector Shoulder,FVector Wrist,FQuat Hand,FVector Hinge)
{
    const auto Pose=SpareCarry.Pose();
    const auto Fingers=Pose.Hand[Id];
    const auto Frame=SlingFrame();
    const auto Target=Post(Frame,Id,Fingers);
    const double Side=Id?1.:-1.,Amount=Pose.Reach;
    const auto Across=Frame.GetUnitAxis(EAxis::Y)*Side;
    const auto To=Target.GetLocation()-Shoulder;
    Shoulder+=To.GetSafeNormal()*(Amount*FMath::Clamp(To.Size()-58.4,0.,2.6));
    // Bring the fingers round the outside, not up through the catch pan.
    Wrist=FMath::Lerp(Wrist,Target.GetLocation(),Amount)+4.*Amount*(1.-Amount)*(5.2*Across+8.2*FVector::UpVector);
    Hand=FQuat::Slerp(Hand,Target.GetRotation(),Amount+.48*Amount*(1.-Amount));
    Hinge=FMath::Lerp(Hinge,.32*Across-FVector::UpVector,Amount);
    Goods->Skin[Id]=Fingers.Shape;
    auto* Skin=Fingers.Shape?Goods->Gloves[Id][Fingers.Shape-1]:Scull[Id];
    if(!Id)T.Arms[0].Forearm->SetWorldScale3D(FVector::OneVector);
    Sleeve(Id,Skin,Shoulder,FTransform(Hand,Wrist,FVector(1.,Side,1.)),Hinge,Hand.GetAxisY());
    if(!Id)SeatPointers(T.Arms[0].Forearm->GetComponentTransform(),Swimmer.Reserve);
}

FLoad::FView FSkiff::PortageView() const
{
    FLoad::FView V;
    if(!Goods || !GardenShown || !Court.Inside || !Court.Standing() || !HasTools() || Swimmer.Wet || MaskLift!=1.)return V;
    const auto A=FWeir::Local(Swimmer.X,Swimmer.Y);
    V.X=A.X;V.Y=A.Y;V.Z=Swimmer.Z-FWeir::Level;V.Yaw=FMath::UnwindDegrees(TrimYaw-FWeir::Heading);
    const bool Low=Lemuria::FFreightStair::Below(V.X,V.Z);
    if(!FRig::Reachable({V.X,V.Y,V.Z},V.Yaw,Low) || !Lemuria::FHandRoad::Free(V.X,V.Y,V.Z))return V;
    auto* Support=Low?Goods->Hearth:Goods->Cradle;
    if(Support->bHiddenInGame || !Support->IsRegistered())return V;
    const auto Seat=Low?FLoad::Hearth:FLoad::Shelf;
    const auto& Base=Support->GetComponentTransform();
    const auto Aim=Base.TransformPosition(Cm(Seat)+FVector(0.,0.,5.));
    const auto Pin=Cm(Seat)+FVector(-10.7,19.,-.7);
    const auto Button=Base.TransformPosition(Pin);
    V.Dot=FVector::DotProduct(W.View.Vector(),(Aim-W.Eye).GetSafeNormal());
    V.Dry=true;
    V.Still=!Court.Following() && Swimmer.Effort<.12 && FMath::Square(Swimmer.U)+FMath::Square(Swimmer.V)<.012;
    V.Free=!LightOn && DrawLamp<=.01 && !Inspecting && LiftGauge<=.01 && !Knock.Busy() && !WardDesk.Busy() &&
           !DryGardenLogic.Busy() && Court.GripTime<=0. && W.Field->StoryState().Shift.Ledger.Here();
    // Both seats are open on the same side. Confine the ray to this
    // tested approach: the furniture has no pawn-blocking collision.
    const auto Clear=[this](FVector Point)
    {
        return W.InFrame(Point) && !W.GetWorld()->LineTraceTestByChannel(W.Eye,Point,ECC_Visibility,
            FCollisionQueryParams(SCENE_QUERY_STAT(ClaySlide),true,&W));
    };
    V.Clear=V.Dot>.936 && W.InFrame(Aim) && Clear(Button);
    // The pawn trace ignores our own sling. Require a visible patch of
    // the 12 mm button to start, not as the load settles over the slides.
    // Gate the action only; Clear still describes the rack for observers.
    if(V.Clear && V.Free && SpareCarry.Full() && !SpareCarry.Busy())
    {
        const auto& Tray=Goods->Tray->GetComponentTransform();
        const auto Local=[&Tray](FVector Point)
        {
            const auto Site=Tray.InverseTransformPosition(Point);
            return FRig::V{Site.X*.01,Site.Y*.01,Site.Z*.01};
        };
        const auto Eye=Local(W.Eye);
        V.Free=FRig::Sight(Eye,Local(Button));
        if(!V.Free)
        {
            for(const auto& Offset:{FVector(-.8,0.,0.),FVector(.8,0.,0.),FVector(0.,-.8,0.),FVector(0.,.8,0.)})
            {
                const auto Point=Base.TransformPosition(Pin+Offset);
                if(FRig::Sight(Eye,Local(Point)) && Clear(Point)){V.Free=true;break;}
            }
        }
    }
    return V;
}

void FSkiff::DrawPortage(const Lemuria::FFilterRun& Run,bool Show)
{
    const bool Loaded=Run.Fitted() || Run.Offered() || SpareCarry.Occupied();
    const auto At=SpareCarry.Occupied()?SlingFrame():FTransform(Cm(Run.Fitted()?FLoad::Hearth:FLoad::Shelf))*Survey();
    Goods->Present(Show,Loaded,At,Run.Wash.Wheel());
}

FLoad::FFit FSkiff::CarriedGap() const
{
    FLoad::FFit Result;
    if(!Goods || Goods->Tray->bHiddenInGame || Goods->Clay->bHiddenInGame)return Result;
    const auto& Tray=Goods->Tray->GetComponentTransform();
    const auto& Clay=Goods->Clay->GetComponentTransform();
    if(!Clay.Equals(FTransform(FVector(0.,0.,2.2))*Tray,.001))return Result;
    // Actual skin sites and opposing points on the waxed post in cm.
    // Compare installed component transforms, including the mirrored palm.
    const FVector Pads[]={{2.08741836,-.94561214,7.36955106},{5.50858751,-.74130250,6.61240146},
                          {3.44906002,-3.82525809,5.28350770},{3.89273167,-4.60710414,4.82206904}};
    const FVector Faces[]={{.33071305,20.28728602,9.23057269},{-.43808281,16.91806460,9.21169074},
                           {-.96626779,18.94374842,12.52174876},{-1.239899,18.5072683,13.429657}};
    for(int32 Id=0;Id<2;++Id)
    {
        if(Goods->Skin[Id]!=4)continue;
        const auto* Skin=Goods->Gloves[Id][3];
        if(!Skin->IsRegistered() || (W.VisibleArms && Skin->bHiddenInGame))continue;
        const auto& Palm=Skin->GetComponentTransform();
        const FVector Mirror(1.,Id?1.:-1.,1.);
        double Gap=0.;
        for(int32 J=0;J<4;++J)
            Gap=FMath::Max(Gap,10.*FVector::Distance(Palm.TransformPosition(Pads[J]),Tray.TransformPosition(Faces[J]*Mirror)));
        (Id?Result.Right:Result.Left)=Gap;
    }
    const bool Low=SpareCarry.AtHearth() || (!SpareCarry.Busy() && W.Field->StoryState().Shift.Fitted());
    const auto* Support=Low?Goods->Hearth:Goods->Cradle;
    if(Support->bHiddenInGame)return Result;
    const auto Origin=Cm(Low?FLoad::Hearth:FLoad::Shelf);
    Result.Seat=0.;
    for(double X:{-5.2,5.2})for(double Y:{-7.4,7.4})
    {
        const FVector Point(X,Y,0.);
        const auto Runner=Support->GetComponentTransform().TransformPosition(Origin+Point);
        Result.Seat=FMath::Max(Result.Seat,10.*FVector::Distance(Runner,Tray.TransformPosition(Point)));
    }
    return Result;
}

void FSkiff::DescribePortage(FJsonObject& Out,const FLoad::FFit& Bearing) const
{
    Out.SetBoolField(TEXT("spare_available"),Goods.IsValid());
    if(!Goods)return;
    const auto& Run=W.Field->StoryState().Shift;
    const auto V=PortageView();
    const auto Act=SpareCarry.Offer(Run,V);
    const TCHAR* Action[]={TEXT(""),TEXT("take"),TEXT("return"),TEXT("fit")};
    Out.SetBoolField(TEXT("spare_held"),SpareCarry.Full());Out.SetBoolField(TEXT("spare_busy"),SpareCarry.Busy());
    if(V.Clear || SpareCarry.Occupied())
    {
        const bool Here=SpareCarry.Local(Run,V) && !Goods->Tray->bHiddenInGame && !Goods->Clay->bHiddenInGame;
        const auto Fit=Here?CarriedGap():FLoad::FFit{};
        const bool Both=Fit.Left>=0. && Fit.Right>=0.;
        Out.SetStringField(TEXT("spare_action"),Action[int(Act)]);
        Out.SetNumberField(TEXT("spare_gap"),Both?FMath::Max(Fit.Left,Fit.Right):-1.);
        Out.SetBoolField(TEXT("spare_supported"),Fit.Seat>=0. && Fit.Seat<=.25);
        Out.SetNumberField(TEXT("spare_left"),Goods->Skin[0]);Out.SetNumberField(TEXT("spare_right"),Goods->Skin[1]);
        if(Here)
        {
            const auto P=Survey().InverseTransformPosition(Goods->Tray->GetComponentLocation())*.01;
            Out.SetNumberField(TEXT("spare_z"),P.Z);
            if(Bearing.Seat>=0.)
            {
                Out.SetNumberField(TEXT("spare_contact"),FMath::Max(Bearing.Left,Bearing.Right));
                Out.SetNumberField(TEXT("spare_landing"),Bearing.Seat);
            }
        }
        if(V.Clear && V.Z<0.)Out.SetBoolField(TEXT("spare_fitted"),Run.Fitted());
    }
    if(Goods->Fan->bHiddenInGame)return;
    const auto Eye=Survey().InverseTransformPosition(W.Eye)*.01;
    if(Eye.Z< -2.04 || Eye.Z> -1.78 || Eye.X<104.43 || Eye.X>105.42 || Eye.Y< -9.05 || Eye.Y> -7.33)return;
    const auto& Fan=Goods->Fan->GetComponentTransform();
    const auto BladePoint=Fan.TransformPosition(FVector(-1.839241,1.074946,14.016126));
    if(W.InFrame(BladePoint) && !W.GetWorld()->LineTraceTestByChannel(W.Eye,BladePoint,ECC_Visibility,
        FCollisionQueryParams(SCENE_QUERY_STAT(DryerWheel),true,&W)))
    {
        const auto Tip=Survey().InverseTransformVectorNoScale(Fan.GetUnitAxis(EAxis::Y));
        Out.SetNumberField(TEXT("hearth_rate"),Run.Wash.Speed());
        Out.SetNumberField(TEXT("hearth_turn"),FMath::Atan2(Tip.Z,Tip.Y));
    }
}
