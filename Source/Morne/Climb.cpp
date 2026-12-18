#include "Spur.h"
#include "BeachWalker.h"
#include "ShoreSound.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Math/RotationMatrix.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"

namespace
{
    FVector LocalPoint(Lemuria::FPoint P){return FVector(P.X,P.Y,P.Z);}

    FVector BendJoint(FVector A,FVector B,FVector Pole,double First,double Second)
    {
        const FVector Axis=(B-A).GetSafeNormal();
        const double L=FMath::Max(1.,FVector::Distance(A,B));
        const double Along=FMath::Clamp((First*First-Second*Second+L*L)/(2.*L),-First,First);
        const double Bend=FMath::Sqrt(FMath::Max(0.,First*First-Along*Along));
        return A+Along*Axis+Bend*FVector::VectorPlaneProject(Pole,Axis).GetSafeNormal();
    }
}

UStaticMeshComponent* FSpur::Piece(const FString& Name)
{
    const FString PathName=FString::Printf(TEXT("/Game/LeMorne/Meshes/%s.%s"),*Name,*Name);
    auto* Geometry=LoadObject<UStaticMesh>(nullptr,*PathName);
    if(!Geometry)return nullptr;
    auto* Part=NewObject<UStaticMeshComponent>(&W);
    Part->SetMobility(EComponentMobility::Movable);
    Part->SetupAttachment(W.GetRootComponent());
    Part->SetAbsolute(true,true,true);
    Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Part->SetCanEverAffectNavigation(false);
    Part->SetStaticMesh(Geometry);
    Part->SetHiddenInGame(true);
    W.AddInstanceComponent(Part);
    Part->RegisterComponent();
    return Part;
}

bool FSpur::SurveyRocks()
{
    if(!W.BodyLoaded)return false;
    TArray<uint8> Bytes;
    if(!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Field/Notches.rock"))) || Bytes.Num()<8)return false;
    FMemoryReader In(Bytes);
    int32 Tag=0,Count=0;In<<Tag<<Count;
    if(Tag!=0x31434d4c || Count!=Faces.Num())return false;
    for(int32 I=0;I<Count;++I)
    {
        FFace& F=Rock.AddDefaulted_GetRef();
        F.Root=Path[Faces[I].X];
        const FVector Wall=Path[Faces[I].Y]-F.Root;
        F.UpHill=Wall.GetSafeNormal2D().Rotation().Quaternion();
        int32 Size=0; float Run=0,Height=0,Grade=0;
        In<<Size<<Run<<Height<<Grade;
        if(In.IsError() || Size<20 || Size>=80 || !(FMath::Abs(Wall.Z-Height)<.04) ||
            !(FMath::Abs(Wall.Size2D()-Run)<.04) || !(FMath::Abs(Grade-.296f)<1.e-5f))return false;
        F.Height=Height;F.Grade=Grade;
        for(int32 J=0;J<Size;++J)
        {
            FVector3f Sole,Grip;In<<Sole<<Grip;
            const double Side=(J&1)?1.:-1.;
            if(In.IsError() || Sole.ContainsNaN() || Grip.ContainsNaN() || Sole.Y*Side<8. || Grip.Y*Side<8. ||
                Sole.GetAbsMax()>1700 || Grip.GetAbsMax()>1700 || FMath::Abs(Sole.Y)>54 || FMath::Abs(Grip.Y)>54 ||
                FMath::Abs(Sole.X-Sole.Z*Grade+14.9f)>5.f || FMath::Abs(Grip.X-Grip.Z*Grade+8.13f)>5.f ||
                Grip.Z-Sole.Z<105.f || Grip.Z-Sole.Z>150.f)return false;
            if(J)
            {
                const auto& Prev=F.Chips.Last();
                if(Sole.Z-Prev.Foot.Z<10. || Sole.Z-Prev.Foot.Z>30.4 || Grip.Z-Prev.Hand.Z<10. || Grip.Z-Prev.Hand.Z>30.4)return false;
            }
            F.Chips.Add(Lemuria::FNotch{{Sole.X,Sole.Y,Sole.Z},{Grip.X,Grip.Y,Grip.Z}});
        }
        if(FMath::Abs(F.Chips.Last().Foot.Z-Height)>.01)return false;
    }
    if(In.IsError() || In.Tell()!=In.TotalSize())return false;
    for(int32 I=0;I<Count;++I)
    {
        const auto& F=Rock[I];
        for(const TCHAR* Form:{TEXT("SM_Pitch"),TEXT("SM_Line")})
        {
            auto* Skin=Piece(FString::Printf(TEXT("%s%d"),Form,I));
            if(!Skin)return false;
            Skin->SetWorldLocationAndRotation(F.Root,F.UpHill);
            Skin->SetHiddenInGame(false);
        }
    }
    Waist=Piece(TEXT("SM_WaistLoop"));Keeper=Piece(TEXT("SM_Runner"));
    if(!Waist || !Keeper)return false;
    for(auto& L:Lead){L=Piece(TEXT("SM_Jackline"));if(!L)return false;}
    for(auto& L:Arms)
    {
        L.Palm=Piece(TEXT("SM_EdgeGrip"));L.Forearm=Piece(TEXT("SM_LoadArm"));L.Sleeve=Piece(TEXT("SM_ReachSleeve"));
        if(!L.Palm || !L.Forearm || !L.Sleeve)return false;
        L.Skin=L.Palm->CreateDynamicMaterialInstance(0);
        if(!L.Skin)return false;
    }
    for(auto* C:{Arms[0].Palm,Arms[0].Forearm,Arms[0].Sleeve})C->SetWorldScale3D(FVector(1,-1,1));
    return true;
}

void FSpur::Stow()
{
    for(auto& L:Arms)for(auto* Part:{L.Palm,L.Sleeve,L.Forearm})Part->SetHiddenInGame(true);
    for(auto* Part:Lead)Part->SetHiddenInGame(true);
    Keeper->SetHiddenInGame(true);
    Waist->SetHiddenInGame(!Belt);
    for(int32 I=8;I<10;++I)W.Body[I]->SetHiddenInGame(!W.VisibleArms);
}

void FSpur::ChangeOver(bool AtTop,bool Entering)
{
    const auto& F=Rock[OnLine];
    Upper=AtTop;
    Hold=Upper?double(F.Chips.Num()-2):0.;
    Transfer=Entering?1:-1;Set=Entering?0.:1.;
    Rest=Entering?W.GetActorLocation():Path[Upper?Faces[OnLine].Y+4:Faces[OnLine].X-5];
    float Z=0;
    if(!Entering && W.GroundAt(Rest,Z))Rest.Z=Z;
    const FVector End=F.Root+F.UpHill.RotateVector(FVector(Upper?F.Height*F.Grade-15.:-10.,0.,0.));
    Duration=FMath::Max(1.40,FVector::Dist2D(Rest,End)/133.+.26);
    W.FlatVelocity=FVector::ZeroVector;W.Pace=0;W.Crouch=0;
    if(W.Sound)W.Sound->Rig(Entering?2:4);
}

FString FSpur::Grasp()
{
    if(Scrambling())
    {
        if(Transfer!=0)return TEXT("busy");
        if(Hold<=.001 || Hold>=Rock[OnLine].Chips.Num()-2.001)
        {
            ChangeOver(Hold>.001,false);return {};
        }
        return TEXT("on_line");
    }
    const FVector Here=W.GetActorLocation();
    for(int32 I=0;I<Rock.Num();++I)
    {
        for(const bool Above:{false,true})
        {
            const auto& F=Rock[I];const auto Anchor=Path[Above?Faces[I].Y:Faces[I].X];
            const auto Local=F.UpHill.UnrotateVector(Here-Anchor);
            if(FMath::Abs(Local.Y)>103. || FMath::Abs(Local.Z)>36. || Local.Size2D()>183.)continue;
            if((Above?-1.:1.)*FVector::DotProduct(W.Aim.Vector().GetSafeNormal2D(),F.UpHill.GetAxisX())<.18)continue;
            OnLine=I;SteppedOff=false;Belt=true;ChangeOver(Above,true);
            UE_LOG(LogTemp,Display,TEXT("LEMURIA at line %d %s"),I,Above?TEXT("top"):TEXT("foot"));
            return {};
        }
    }
    return TEXT("out_of_reach");
}

bool FSpur::Climb(float Dt,double Push)
{
    if(!Scrambling())
    {
        // Do not turn a held climb input into a blind step over the far edge.
        if(SteppedOff && FMath::Abs(Push)>.12)return true;
        SteppedOff=false;return false;
    }
    W.Crouch=0;
    const auto& F=Rock[OnLine];
    if(Transfer)
    {
        Set=FMath::Clamp(Set+Dt*Transfer/Duration,0.,1.);
        if(Set==1.){Transfer=0;if(W.Sound)W.Sound->Rig(3);}
        else if(Set==0. && Transfer<0)
        {
            UE_LOG(LogTemp,Display,TEXT("LEMURIA left line %d %s"),OnLine,Upper?TEXT("top"):TEXT("foot"));
            OnLine=-1;Transfer=0;SteppedOff=true;Stow();
            W.Place(Rest.X,Rest.Y,W.Aim.Yaw,W.Aim.Pitch);
        }
    }
    else if(FMath::Abs(Push)>.12)
    {
        const double Old=Hold,Last=F.Chips.Num()-2;
        Hold=FMath::Clamp(Hold+FMath::Clamp(Push,-1.,1.)*Dt/.77,0.,Last);
        if(FMath::FloorToInt(Hold+.04)!=FMath::FloorToInt(Old+.04))++W.Steps;
        if(FMath::FloorToInt(Hold+.235)!=FMath::FloorToInt(Old+.235) && W.Sound)W.Sound->Handle(6+(int32(Hold)&1));
        if(Hold==0. || Hold==Last)ChangeOver(Hold==Last,false);
    }
    return true;
}

void FSpur::Prewarm(int32 Index)
{
    // Off the action clock, before the recorder or live relay accepts input.
    if(Index==35)
    {
        OnLine=0;Belt=true;Hold=5.45;Set=1.;Transfer=0;
        W.Aim=FRotator(-31,107,0);
    }
    if(Index==43)W.Aim=FRotator(-4,65,0);
    // The last turn looks back into the gully from above. Exercise that
    // draw, including the line seen against the valley, before recording.
    if(Index==50)
    {
        Reset();const FVector Shelf=AtDistance(486.48);
        W.Place(Shelf.X,Shelf.Y,237.5,-31.5);
    }
    if(Index==60)
    {
        Reset();const FVector Below=AtDistance(481.11);
        W.Place(Below.X,Below.Y,80.11,14.);
    }
}

void FSpur::Pose()
{
    if(Scrambling())HoldPose();
    else if(Belt)
    {
        Waist->SetWorldTransform(W.Body[6]->GetComponentTransform());
        Waist->SetHiddenInGame(false);
    }
}

void FSpur::HoldPose()
{
    const FFace& F=Rock[OnLine];const FQuat Q=F.UpHill;
    const auto Live=Lemuria::SolveGrip(F.Chips.GetData(),F.Chips.Num(),Hold);
    const auto World=[&](FVector L){return F.Root+Q.RotateVector(L);};
    const FVector Left=LocalPoint(Live.Side[0].Ankle),Right=LocalPoint(Live.Side[1].Ankle);
    const FVector SoleMid=(Left+Right)*.5-FVector(0,0,10);
    const FVector Landing=Q.UnrotateVector(Rest-F.Root);
    const double Run=FVector::Dist2D(Landing,SoleMid);
    const double Move=Lemuria::Settle(Set);
    const double Loaded=1.-Lemuria::Settle((1.-Move)*Run/54.);
    const FVector Centre=FMath::Lerp(Landing,SoleMid,Move);
    const FVector Up=FVector::UpVector,Across=Q.GetAxisY(),Forward=Q.GetAxisX();
    W.SetActorLocation(World(Centre));W.Ground=W.GetActorLocation().Z;
    // To see the next boot the climber leans out past the rolled sleeve.
    // Only the neck follows the eyes. Grips and feet stay in the rock frame.
    const double Bow=FMath::SmoothStep(21.,69.,-W.Aim.Pitch);
    const FVector Looking=Q.UnrotateVector(FRotator(0,W.Aim.Yaw,0).Vector());
    // Pivot over the sternum as the chin drops, peering inside the crook
    // of the arm. Keep the hanging shoulder opposite the line of sight.
    const auto ViewLift=LocalPoint(Live.Head)-SoleMid+Bow*FVector(13.+3.*Looking.X,-8.9*Looking.Y,-3.);
    const auto Standing=FRotator(0,W.Aim.Yaw,0).RotateVector(FVector(9.,0.,159.));
    W.Eye=W.GetActorLocation()+FMath::Lerp(Standing,Q.RotateVector(ViewLift),Loaded);
    W.Eye.Z+=.18*FMath::Sin(1.41f*W.Clock);
    W.Height=W.Eye.Z-W.Ground;
    W.View.Roll+=Loaded*.42*FMath::Sin(PI*Hold);

    FVector Boots[2];double Lift[2];
    const int32 Pairs=FMath::Max(1,FMath::CeilToInt(Run/80.));
    const double Turns=Move*(2*Pairs);
    // Move one shoe at a time across the lip, not two sliding shoes on a rail.
    for(int32 I=0;I<2;++I)
    {
        const auto& L=Live.Side[I];const double Side=I?1.:-1.;
        const FVector A=Landing+FVector(2.+6.*Side,11.8*Side,10.);
        const FVector B=LocalPoint(L.Ankle);
        const double Step=FMath::Clamp(Turns-I,0.,2.*Pairs-1.);
        const int32 Pair=FMath::Min(int32(Step*.5),Pairs-1);
        const double T=Lemuria::Settle(Step-2.*Pair);
        const double Swing=4.*T*(1.-T);
        const double Before=Pair==0?0.:(2.*Pair-1.+I)/(2.*Pairs);
        const double After=Pair==Pairs-1?1.:(2.*Pair+1.+I)/(2.*Pairs);
        FVector Foot=FMath::Lerp(A,B,FMath::Lerp(Before,After,T));
        if(Upper && Move<1.)Foot.Z=FMath::Lerp(F.Height+8.8,Foot.Z,FMath::Max(1.-Lemuria::Settle((1.-Move)*Run/57.),Lemuria::Settle(1.-Move*Run/90.)));
        Foot.Z+=Swing*8.;
        Boots[I]=World(Foot);Lift[I]=FMath::Max(L.Lift,Swing);
    }
    FVector Hip=FMath::Lerp(Centre+FVector(-3.,0.,91.35),LocalPoint(Live.Waist),Loaded);
    for(int32 I=0;I<2;++I)
    {
        const auto Delta=Q.UnrotateVector(Boots[I]-F.Root)-Hip-FVector(0.,I?10.1:-10.1,0.);
        Hip.Z+=FMath::Min(0.,Delta.Z+FMath::Sqrt(FMath::Max(0.,82.84*82.84-Delta.SizeSquared2D())));
    }
    const FVector WaistAt=World(Hip);
    const FQuat Spine=Q*FRotator(-4.-(17.-7.8*Bow)*Loaded,0,0).Quaternion();
    W.Body[6]->SetWorldLocationAndRotation(WaistAt,Spine);
    W.Body[7]->SetWorldLocationAndRotation(WaistAt,Spine);
    Waist->SetWorldLocationAndRotation(WaistAt,Spine);Waist->SetHiddenInGame(false);
    for(int32 I=0;I<2;++I)
    {
        const double Side=I?1.:-1.;const auto& L=Live.Side[I];
        auto& Leg=W.Feet[I];const FVector Ankle=Boots[I];
        const FVector Socket=WaistAt+Across*(Side*10.1);
        const auto Knee=BendJoint(Ankle,Socket,Forward+Across*Side*(.09+.59*Loaded),39.,44.);
        const auto Shin=FRotationMatrix::MakeFromZY(Knee-Ankle,Across).ToQuat();
        const auto Thigh=FRotationMatrix::MakeFromZY(Socket-Knee,Across).ToQuat();
        const FQuat Shoe=Q*FRotator(8.*Lift[I],Side*(6.-4.*Loaded),0.).Quaternion();
        Leg.Down=Ankle-Shoe.RotateVector(Up*10.);Leg.Yaw=Shoe.Rotator().Yaw;Leg.Span=FVector::Distance(Ankle,Socket);
        Leg.Swing=Lift[I];Leg.Lift=Lift[I]*8.f;Leg.Soft=false;Leg.Seated=0;Leg.Surface=Leg.Down.Z-Leg.Lift;Leg.Clearance=Leg.Lift;
        W.Body[I*3]->SetWorldLocationAndRotation(Leg.Down,Shoe);
        W.Body[I*3+1]->SetWorldLocationAndRotation(Knee-Shin.RotateVector(Up*49.),Shin);
        W.Body[I*3+2]->SetWorldLocationAndRotation(Socket-Thigh.RotateVector(Up*93.),Thigh);
        W.Banks[I]->SetVisibility(false);W.Body[8+I]->SetHiddenInGame(true);
        auto& Arm=Arms[I];
        for(auto* PiecePtr:{Arm.Palm,Arm.Sleeve,Arm.Forearm})PiecePtr->SetHiddenInGame(!W.VisibleArms);
        const FVector Shoulder=WaistAt+Q.RotateVector(FMath::Lerp(FVector(.4,Side*19.67,48.1),LocalPoint(L.Clavicle)-LocalPoint(Live.Waist),Loaded));
        const FVector Tucked=Shoulder+Q.RotateVector(FVector(26.,Side*3.1,-34.));
        const FVector Grip=World(LocalPoint(L.Palm));
        const double Pick=Lemuria::Settle((Loaded-.07*I)/(1.-.07*I));
        const FVector Wrist=FMath::Lerp(Tucked,Grip,Pick);
        const FVector Pole=-Up-Forward*.67+Across*Side*(.86+1.94*Bow);
        const auto Elbow=BendJoint(Wrist,Shoulder,Pole,27.5,32.4);
        Arm.Span=FVector::Distance(Wrist,Shoulder);Arm.Curl=1.-Pick*(1.-L.Curl);
        Arm.Sleeve->SetWorldLocationAndRotation(Shoulder,FRotationMatrix::MakeFromZY(Shoulder-Elbow,Across).ToQuat());
        Arm.Forearm->SetWorldLocationAndRotation(Wrist,FRotationMatrix::MakeFromZY(Wrist-Elbow,Across).ToQuat());
        const auto Hand=Q*FRotator(-76.*(1.-Pick)+11.*L.Curl,Side*8.*L.Curl,Side*12.*Arm.Curl).Quaternion();
        Arm.Palm->SetWorldLocationAndRotation(Wrist,Hand);
        const FVector Hinge=Wrist+Hand.RotateVector(FVector(1.,0.,10.8));
        Arm.Skin->SetVectorParameterValue(TEXT("Knuckle"),FLinearColor(FVector3f(Hinge)));
        Arm.Skin->SetVectorParameterValue(TEXT("Inward"),FLinearColor(FVector3f(Hand.GetAxisX())));
        Arm.Skin->SetVectorParameterValue(TEXT("Raised"),FLinearColor(FVector3f(Hand.GetAxisZ())));
        Arm.Skin->SetScalarParameterValue(TEXT("Uncurl"),float(Arm.Curl));
    }
    const double Z=FMath::Clamp(Hip.Z+23.,25.,F.Height+103.);
    const FVector Wire=World(FVector(F.Grade*Z-13.7,49.5+1.1*FMath::Sin(Z*.0161),Z));
    const FVector Hook=WaistAt+Spine.RotateVector(FVector(19.45,.2,4.6));
    const bool Clipped=Loaded>.45;
    Keeper->SetHiddenInGame(!Clipped);
    Keeper->SetWorldLocationAndRotation(Wire-Across*3.,Q*FRotator(0,87.,-9.).Quaternion());
    FVector A=Hook;
    for(int32 I=0;I<3;++I)
    {
        const double T=(I+1)/3.;
        FVector B=FMath::Lerp(Hook,Wire-Across*7.,T)-Up*(T*(1.-T)*(16.+2.8*FMath::Cos(PI*Hold)));
        Lead[I]->SetWorldScale3D(FVector(1,1,FVector::Distance(B,A)*.01));
        Lead[I]->SetWorldLocationAndRotation(A,FRotationMatrix::MakeFromZX(B-A,Forward).ToQuat());
        Lead[I]->SetHiddenInGame(!Clipped);A=B;
    }
}

void FSpur::Record(FString& Rows,int32 Frame) const
{
    Rows+=FString::Printf(TEXT("%d,%d,%d,%d"),Frame,OnLine,int32(Belt),int32(Scrambling() && !Transfer));
    for(const auto& L:Arms)
    {
        const FVector P=L.Palm->GetComponentLocation();
        Rows+=FString::Printf(TEXT(",%.5f,%.5f,%.5f,%.5f,%.6f"),P.X,P.Y,P.Z,L.Span,L.Curl);
    }
    Rows+=TEXT("\n");
}
