#include "BeachWalker.h"
#include "CarryPose.h"
#include "Downwind.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Math/RotationMatrix.h"

void ABeachWalker::LoadBody()
{
    if (!LoadSwash()) { UE_LOG(LogTemp,Error,TEXT("SHORE missing dynamic Runup.hgt")); return; }
    const TCHAR* Parts[]={TEXT("Shoe"),TEXT("Shin"),TEXT("Thigh")};
    for (int32 Side=0;Side<2;++Side)
    {
        for (const TCHAR* Part:Parts)
        {
            const FString ID=FString::Printf(TEXT("SM_%sStride%s"),Part,Side?TEXT(""):TEXT("Left"));
            UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/LeMorne/Meshes/")+ID+TEXT(".")+ID));
            if (!Mesh) { UE_LOG(LogTemp,Error,TEXT("SHORE body missing: %s"),*ID);return; }
            UStaticMeshComponent* Piece=NewObject<UStaticMeshComponent>(this,*ID);
            Piece->SetMobility(EComponentMobility::Movable);
            Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Piece->SetCanEverAffectNavigation(false);
            Piece->SetupAttachment(GetRootComponent());
            Piece->SetAbsolute(true,true,true);
            Piece->SetStaticMesh(Mesh);
            Piece->RegisterComponent();
            if (Part!=Parts[2])
            {
                auto* Cloth=Piece->CreateDynamicMaterialInstance(0);
                if (!Cloth) { UE_LOG(LogTemp,Error,TEXT("SHORE missing garment instance"));return; }
                Garments.Add(Cloth);
            }
            Body.Add(Piece);
        }
    }
    VisibleArms=!FParse::Param(FCommandLine::Get(),TEXT("MorneHideArms"));
    const TCHAR* Upper[]={TEXT("SM_Shirt"),TEXT("SM_ShadowBust"),TEXT("SM_ShadowArm"),TEXT("SM_ShadowArm")};
    for (int32 I=0;I<4;++I)
    {
        const FString ID=Upper[I];
        UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/LeMorne/Meshes/")+ID+TEXT(".")+ID));
        if (!Mesh) { UE_LOG(LogTemp,Error,TEXT("SHORE upper body missing: %s"),*ID);return; }
        auto* Part=NewObject<UStaticMeshComponent>(this);
        Part->SetMobility(EComponentMobility::Movable);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetCanEverAffectNavigation(false);
        Part->SetupAttachment(GetRootComponent());
        Part->SetAbsolute(true,true,true);
        Part->SetStaticMesh(Mesh);
        // The camera is inside the head and shoulder shell. Keep those
        // shadow-only. Hands share exactly the pose of their shadows.
        if (I==1 || (I>=2 && !VisibleArms))
        {
            Part->SetHiddenInGame(true);
            Part->SetCastHiddenShadow(true);
        }
        Part->RegisterComponent();
        Body.Add(Part);
    }
    // A broken 3D ridge at either rubber edge, using the same dynamic
    // carbonate material as the sand below. No separate lighting or collision.
    for (const TCHAR* ID:{TEXT("SM_SoleBankLeft"),TEXT("SM_SoleBank")})
    {
        const FString Path=FString::Printf(TEXT("/Game/LeMorne/Meshes/%s.%s"),ID,ID);
        UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
        if (!Mesh || !Beach || !SandSupport) { UE_LOG(LogTemp,Error,TEXT("SHORE missing ground or %s"),ID); return; }
        auto* Rim=NewObject<UStaticMeshComponent>(this,ID);
        Rim->SetMobility(EComponentMobility::Movable);
        Rim->SetCanEverAffectNavigation(false);
        Rim->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Rim->SetCastShadow(false);
        Rim->SetVisibleInRayTracing(false);
        Rim->SetupAttachment(GetRootComponent());
        Rim->SetAbsolute(true,true,true);
        Rim->SetStaticMesh(Mesh);
        Rim->SetMaterial(0,Beach);
        Rim->SetVisibility(false);
        Rim->RegisterComponent();
        Banks.Add(Rim);
    }
    Body[8]->SetWorldScale3D(FVector(1.,-1.,1.));
    BodyLoaded=Body.Num()==10 && Banks.Num()==2 && Garments.Num()==4;
    UpdateBody(0);
}

void ABeachWalker::Land(int32 Index)
{
    ++Steps;
    LastLanding=Index;
    if (ImpressionPage && Feet[Index].Soft && Pace>.13f && Feet[Index].Down.Z>2.8f) Stamp(Index);
    if (Wakes && Water && Feet[Index].Down.Z<10.f)
    {
        const FVector P=Feet[Index].Down*.01;
        // A second footfall must not teleport the expanding ring of the first.
        static const FName Keys[]={TEXT("Ripple"),TEXT("RippleB"),TEXT("RippleC"),TEXT("RippleD")};
        Water->SetVectorParameterValue(Keys[RippleCount%4],FLinearColor(P.X,P.Y,GetWorld()->GetTimeSeconds(),1));
        ++RippleCount;
    }
}

void ABeachWalker::UpdateBody(float Dt)
{
    if (!BodyLoaded) return;
    const FVector Centre=GetActorLocation()+Shift;
    const double Speed=FlatVelocity.Size2D();
    const bool Braking=Sail && Sail->RunningOut();
    const FRotator YawRot(0,Braking?Sail->Bearing():Aim.Yaw,0);
    const FVector Ahead=YawRot.Vector(),Right=YawRot.RotateVector(FVector::RightVector);
    const FVector Motion=FlatVelocity.GetSafeNormal2D();
    const float SpeedFactor=FMath::Clamp(float(Speed/145.),0.f,1.f);
    const float Width=11.8f+4.4f*Crouch+5.1f*FMath::Abs(FVector::DotProduct(Right,Motion))*SpeedFactor;
    const float PosBias=FMath::Lerp(6.f,.75f,SpeedFactor);
    int32 Struck=-1;
    const double Covered=Sprint.Cover(Moved,Dt);
    if(!Braking && Hurried && Dt>0.f && Crouch<.3f && Lemuria::FSprint::Wanted(Sprint.On,FMath::Min(Speed,Covered)))
    {
        if(!Sprint.On)Sprint.Start(Feet[0].Down.X,Feet[0].Down.Y,Feet[1].Down.X,Feet[1].Down.Y,Motion.X,Motion.Y,Speed);
        Struck=Sprint.Step(Centre.X,Centre.Y,Motion.X,Motion.Y,Right.X,Right.Y,Moved,Speed,Dt);
    }
    else Sprint.Rest(Dt);
    Running=FMath::FInterpTo(Running,Sprint.On?1.f:0.f,Dt,7.f);
    FVector RestPose[2];
    int32 Candidate=-1;
    double Worst=0;
    for (int32 I=0;I<2;++I)
    {
        auto& Leg=Feet[I];
        const double Side=I==0 ? -1.:1.;
        RestPose[I]=Centre+Right*Side*Width+Ahead*(2.+Side*PosBias);
        const double DesiredYaw=Aim.Yaw+Side*6.;
        if(Braking)
        {
            const auto Stop=Sail->Footfall(I);
            Leg.Down=Centre+Right*Side*11.8+Ahead*(2.+Stop.Ahead);
            Leg.Yaw=YawRot.Yaw+Side*6.;Leg.Placed=true;Leg.Moving=false;
            Leg.Lift=Stop.Lift;Leg.Swing=Stop.Arc;
            continue;
        }
        if(Sprint.On)
        {
            const auto& Shoe=Sprint.Foot[I];
            Leg.Down.X=Shoe.X;Leg.Down.Y=Shoe.Y;Leg.Lift=Shoe.Lift;
            if(!Shoe.Down || Struck==I)Leg.Yaw=Aim.Yaw+Side*3.;
            Leg.Placed=true;Leg.Moving=false;Leg.Swing=0;
            continue;
        }
        if (!Leg.Placed)
        {
            Leg.Down=RestPose[I];
            Leg.Yaw=DesiredYaw;
            Leg.Placed=true;
        }
        if (!Leg.Moving)
        {
            const double Mismatch=FVector::Dist2D(Leg.Down,RestPose[I]);
            const double Turn=FMath::Abs(FMath::FindDeltaAngleDegrees(Leg.Yaw,DesiredYaw));
            const double Lateral=FVector::DotProduct(Motion,Right)*Side;
            // Give the outside foot priority when sidestepping, the trailing one when walking.
            const double Radius=Speed>14. ? FMath::Lerp(18.,30.,double(SpeedFactor))-Lateral*10. : 8.;
            const double Rank=FMath::Max(Mismatch/Radius,Turn/34.)+(I!=LastLanding?.07:0.);
            if (Rank>1. && Rank>Worst) {Worst=Rank;Candidate=I;}
        }
    }
    Rest=FMath::Max(0.f,Rest-Dt);
    if (!Feet[0].Moving && !Feet[1].Moving && Candidate!=-1 && Rest<=0)
    {
        auto& Leg=Feet[Candidate];
        const double Side=Candidate==0?-1.:1.;
        const auto& Other=Feet[1-Candidate];
        const double Lateral=FMath::Abs(FVector::DotProduct(Motion,Right));
        Leg.From=Leg.Down;
        Leg.FromYaw=Leg.Yaw;
        Leg.ToYaw=Leg.Yaw+FMath::FindDeltaAngleDegrees(Leg.Yaw,Aim.Yaw+Side*5.7);
        Leg.Duration=Speed<15.?.235f:FMath::Clamp(float(41./Speed),.19f,.375f)*(1.f-.30f*Lateral);
        Leg.To=RestPose[Candidate]+FlatVelocity*(Leg.Duration+.093f);
        // Project the landing clear of the supporting shoe, including on an abrupt reversal.
        const double Gap=FVector::DotProduct(Leg.To-Other.Down,Right)*Side;
        if (Gap<16.) Leg.To+=Right*Side*(16.-Gap);
        Leg.Arc=FMath::Clamp(float(FVector::Dist2D(Leg.From,Leg.To)*.127),3.f,12.f);
        Leg.Moving=true;
        Leg.Swing=0;
    }
    FVector Ankles[2];
    double HipZ=Ground+91.35-Crouch*26.-Pace*3.1+Pace*FMath::Sin(2.f*Stride-.65f)*.82-Running*(5.-2.2*Sprint.Gait.Bounce());
    const FVector HipBase=Centre-Ahead*(3.+Crouch*16.)+Right*FMath::Sin(Stride)*Pace*1.35;
    for (int32 I=0;I<2;++I)
    {
        auto& Leg=Feet[I];
        const double Side=I==0 ? -1.:1.;
        const FVector Other=Feet[1-I].Down;
        if(!Braking && !Sprint.On)Leg.Lift=Leg.Moving?0.f:float(Sprint.Foot[I].Lift);
        if (Leg.Moving)
        {
            // Retarget only the airborne foot. A stale prediction after a sharp turn can
            // otherwise leave a planted ankle two steps out of reach, especially at low FPS.
            const double Reach=FVector::Dist2D(Centre,Other);
            const double Catch=1.+1.8*FMath::SmoothStep(32.,52.,Reach);
            Leg.Swing=FMath::Min(1.f,Leg.Swing+float(Catch)*Dt/Leg.Duration);
            const double Horizon=(1.-Leg.Swing)*Leg.Duration/Catch+.10;
            Leg.To=RestPose[I]+FlatVelocity*Horizon;
            const double Separation=FVector::DotProduct(Leg.To-Other,Right)*Side;
            if (Separation<16.) Leg.To+=Right*Side*(16.-Separation);
            Leg.ToYaw=Leg.FromYaw+FMath::FindDeltaAngleDegrees(Leg.FromYaw,Aim.Yaw+Side*5.7);
            const double T=Leg.Swing;
            const double S=T*T*(3.-2.*T);
            Leg.Yaw=FMath::Lerp(Leg.FromYaw,Leg.ToYaw,S);
            Leg.Down=FMath::Lerp(Leg.From,Leg.To,S);
            Leg.Lift=Leg.Arc*FMath::Square(FMath::Sin(PI*T));
            Leg.Down+=Right*Side*FMath::Sin(PI*T)*2.1;
            FVector Across=(Leg.Down-Other).GetSafeNormal2D();
            if (Across.IsNearlyZero()) Across=Right*Side;
            Leg.Down+=Across*FMath::Max(0.,15.-FVector::Dist2D(Leg.Down,Other));
        }
        const FVector Front=FRotator(0,Leg.Yaw,0).Vector();
        float Z=Ground,Rear=Ground,Tip=Ground;
        FVector Up=FVector::UpVector;
        bool AtHeel=false, AtToe=false, AtCentre=false;
        GroundAt(Leg.Down,Z,&Up,&AtCentre);
        GroundAt(Leg.Down-Front*5.,Rear,nullptr,&AtHeel);
        GroundAt(Leg.Down+Front*14.,Tip,nullptr,&AtToe);
        Leg.Soft=AtHeel && AtCentre && AtToe && Up.Z>.94 && FMath::Abs(Z-Ground)<17.f;
        if (FMath::Abs(Z-Ground)>25) Z=Ground;
        if (FMath::Abs(Rear-Z)>9 || FMath::Abs(Tip-Z)>14) Rear=Tip=Z;
        const double Grade=FMath::Clamp((Tip-Rear)/19.,-.46,.46);
        // The leg sinks into loose carbonate, not rock. Ramp pressure away
        // at toe-off rather than snapping the sole or carrying the rim.
        const float Bearing=FMath::Clamp(float(Rear+Grade*5.),Z-.2f,Z+.78f);
        Leg.Seated=Leg.Soft ? FMath::SmoothStep(2.8f,11.8f,Z)*(1.f-FMath::SmoothStep(.015f,.44f,Leg.Lift)):0.f;
        const float Sole=Bearing-.15f-.411f*Leg.Seated;
        Leg.Down.Z=Sole+Leg.Lift;
        Leg.Clearance=Leg.Down.Z-Z;
        if (Up.Z<.86) Up=FVector::UpVector;
        const FVector Next=(Front+FVector::UpVector*Grade).GetSafeNormal();
        FQuat Shoe=FRotationMatrix::MakeFromXZ(Next,Up).ToQuat();
        auto* Rim=Banks[I].Get();
        const bool Show=RaisedSand && Leg.Seated>.015f;
        if (Show)
        {
            FVector Base=Leg.Down;
            Base.Z=Bearing-.86f*(1.f-Leg.Seated);
            Rim->SetWorldLocationAndRotation(Base,Shoe);
        }
        if (Rim->IsVisible()!=Show) Rim->SetVisibility(Show);
        if(Braking && Sail->Footfall(I).Contact)Land(I);
        if(Sprint.On)
        {
            Shoe=Shoe*FRotator(-Sprint.Foot[I].Heel,0.,0.).Quaternion();
            if(Struck==I)Land(I);
        }
        if (Leg.Moving)
        {
            Shoe=Shoe*FRotator(-9.f*FMath::Sin(2.f*PI*Leg.Swing),0.,0.).Quaternion();
            if (Leg.Swing>=1.f) {Leg.Moving=false;Leg.Swing=0;Rest=.025f;Land(I);}
        }
        Body[3*I]->SetWorldLocationAndRotation(Leg.Down,Shoe);
        Ankles[I]=Leg.Down+Shoe.RotateVector(FVector(0,0,10));
        const FVector Upper=HipBase+Right*Side*10.1;
        const double DistSq=FVector::DistSquared2D(Upper,Ankles[I]);
        HipZ=FMath::Min(HipZ,Ankles[I].Z+FMath::Sqrt(FMath::Max(1849.,82.84*82.84-DistSq)));
    }
    // The persistent impression atlas records past landings. The living
    // contact is different: two pressure lips anchored to the actual shoes,
    // including the initial stance and a crouch before taking the first step.
    if (PlantSoles && Beach)
    {
        static const FName Locks[]={TEXT("LeftPlant"),TEXT("RightPlant")};
        for (int32 I=0;I<2;++I)
        {
            const auto& Foot=Feet[I];
            const FVector Seat=Foot.Down*.01;
            Beach->SetVectorParameterValue(Locks[I],FLinearColor(Seat.X,Seat.Y,Seat.Z,1));
        }
        Beach->SetVectorParameterValue(TEXT("SoleAzimuth"),FLinearColor(
            FMath::DegreesToRadians(Feet[0].Yaw),FMath::DegreesToRadians(Feet[1].Yaw),1,1));
    }
    FVector Waist=HipBase;
    Waist.Z=HipZ;
    const double Bob=FMath::Sin(Stride)*Pace;
    const auto Spine=FRotator(-4.-Crouch*27.,YawRot.Yaw+Bob*3.,Bob*1.6).Quaternion();
    Body[6]->SetWorldLocationAndRotation(Waist,Spine);
    // Couple each arm to the opposite ankle rather than cycling
    // on a timer. A stationary turn leaves the wrists relaxed, not splayed.
    const float Separation=FMath::Clamp(float(FVector::DotProduct(Ankles[1]-Ankles[0],Ahead)/52.),-1.f,1.f);
    ArmLag=FMath::FInterpTo(ArmLag,Separation*Pace,Dt,10.5f);
    // Let weight settle over one planted foot. Counter-rotate the relaxed
    // arms; this is body motion only, not another layer of camera roll.
    const auto Carry=Shore::RestPose(Clock,Pace,Crouch);
    const double Breath=FMath::Sin(Clock*1.41f-.18f);
    const double Tilt=FMath::SmoothStep(21.,79.,-Aim.Pitch);
    const auto Torso=FRotator(-3.1-6.5*Running-26.*Crouch-6.8*Tilt+.33*Breath,
        YawRot.Yaw-4.2*ArmLag+Carry.Twist,1.36*Bob+Carry.Roll).Quaternion();
    Body[7]->SetWorldLocationAndRotation(Waist,Torso);
    for (int32 I=0;I<2;++I)
    {
        const double Side=I==0?-1.:1.;
        const FVector Shoulder=Waist+Torso.RotateVector(FVector(.4,Side*19.67,48.1));
        const double Reach=-Side*ArmLag;
        const double Swing=-5.3+Reach*(21.+17.*Running)+15.*Running+Crouch*25.+Carry.Pitch(Side)+.47*Breath;
        const double Inward=4.4+Reach*3.2+Carry.Still*1.52;
        const double Roll=-Side*(Carry.Outside(Side)+Pace*.7)+Carry.Roll*.24;
        Body[8+I]->SetWorldLocationAndRotation(Shoulder,FRotator(Swing,YawRot.Yaw+.48*Carry.Twist-Side*Inward,Roll));
    }
    // Two-link solve from hip to planted ankle. Project a knee pole into the flexion plane.
    for (int32 I=0;I<2;++I)
    {
        const double Side=I==0?-1.:1.;
        FVector Hip=HipBase+Right*Side*10.1;
        Hip.Z=HipZ;
        const FVector Axis=(Hip-Ankles[I]).GetSafeNormal();
        const double L=FVector::Distance(Hip,Ankles[I]);
        Feet[I].Span=L;
        const double K=FMath::Clamp((39.*39.-44.*44.+L*L)/(2.*L),0.,39.);
        const double Bend=FMath::Sqrt(FMath::Max(0.,39.*39.-K*K));
        const FVector Pole=FVector::VectorPlaneProject(Ahead+Right*Side*(.06+Crouch*.21),Axis).GetSafeNormal();
        const FVector Knee=Ankles[I]+Axis*K+Pole*Bend;
        UpdateWaterContact(I,Dt,Ankles[I],Knee,Hip);
        const FQuat Shin=FRotationMatrix::MakeFromZY(Knee-Ankles[I],Right).ToQuat();
        const FQuat Thigh=FRotationMatrix::MakeFromZY(Hip-Knee,Right).ToQuat();
        Body[3*I+1]->SetWorldLocationAndRotation(Knee-Shin.RotateVector(FVector(0.,0.,49.)),Shin);
        Body[3*I+2]->SetWorldLocationAndRotation(Hip-Thigh.RotateVector(FVector(0.,0.,93.)),Thigh);
    }
}
