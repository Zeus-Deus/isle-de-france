#include "Skiff.h"
#include "BeachWalker.h"
#include "Spur.h"
#include "ShoreSound.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Math/RotationMatrix.h"

namespace
{
    // Depth, not elapsed time, sets the long hand. The two scales have
    // independent centres and hands; only the outer arc measures metres.
    const FVector DialCentre(-.1,5.,-5.4),AirCentre(.75,5.,-5.4);
    const FVector LampLip(11.,0.,0.),PowerGrip(-1.717645459,-3.4,-6.889099657);
    FQuat AcrossChest(double Tuck=0.)
    {
        return FRotator(-12.*Tuck,-23.-5.*Tuck,0.).Quaternion()*FRotator(31.,0.,0.).Quaternion()*
               FRotator(-54.125227,146.183713,-64.483971).Quaternion();
    }
}

bool FSkiff::PrepareTools()
{
    DepthBody=T.Piece(TEXT("SM_DepthBody"));DepthNeedle=T.Piece(TEXT("SM_DepthNeedle"));
    DepthAir=T.Piece(TEXT("SM_DepthAir"));Torch=T.Piece(TEXT("SM_DiverTorch"));
    TorchHand=T.Piece(TEXT("SM_TorchHand"));
    CrankGrip=T.Piece(TEXT("SM_CrankHand"));
    Folding[0]=T.Piece(TEXT("SM_TakeHold1"));Folding[1]=T.Piece(TEXT("SM_TakeHold2"));Folding[2]=T.Piece(TEXT("SM_TakeHold3"));
    for(auto* Beat:Folding)if(!Beat)return false;
    if(!DepthBody || !DepthNeedle || !DepthAir || !Torch || !TorchHand || !CrankGrip)return false;
    Beam=NewObject<USpotLightComponent>(&W);
    Beam->SetMobility(EComponentMobility::Movable);
    Beam->SetupAttachment(W.GetRootComponent());Beam->SetAbsolute(true,true,true);
    Beam->SetUseInverseSquaredFalloff(true);Beam->SetIntensityUnits(ELightUnits::Lumens);
    Beam->SetLightColor(FLinearColor(1.f,.947f,.836f));Beam->SetIntensity(0.f);
    // UE specifies half angles. Put the available flux in a search spot
    // (~62 kcd peak), rather than trying to outshine daylight with a flood.
    Beam->SetOuterConeAngle(6.f);Beam->SetInnerConeAngle(3.2f);
    Beam->SetSourceRadius(1.37f);Beam->SetAttenuationRadius(1540.f);
    Beam->SetCastShadows(true);Beam->SetVisibility(false);
    W.AddInstanceComponent(Beam);Beam->RegisterComponent();return true;
}

void FSkiff::DiveOff()
{
    LightOn=Inspecting=false;LiftGauge=DrawLamp=DepthM=LampPower=0.;Spot={};
    for(auto* Part:{DepthBody,DepthNeedle,DepthAir,Torch,TorchHand})Part->SetHiddenInGame(true);
    T.Arms[0].Forearm->SetWorldScale3D(FVector(1.,-1.,1.));
    Beam->SetIntensity(0.f);Beam->SetVisibility(false);
}

bool FSkiff::ToggleTorch()
{
    if(!HasTools() || SpareCarry.Occupied())return false;
    LightOn=!LightOn;
    if(W.Sound)W.Sound->Skiff(5);
    return true;
}

void FSkiff::DivePose(double Dt)
{
    const auto& S=Swimmer;
    if(!Crew.Kit.Worn() || !S.Equipped)return;
    // Dampen the needle at the surface before mapping it to an angle.
    const double Water=Court.Inside?Court.Pressure(S):FMath::Max(0.,S.Surface-S.Z);
    DepthM+=(Water-DepthM)*(1.-FMath::Exp(-11.*Dt));
    const bool FreeHand=Court.GripTime<=0. && !DryGardenLogic.Busy() && !Knock.Busy() && !WardDesk.Busy() && !Copying() &&
                        !SpareCarry.Occupied() && (MaskLift==0. || MaskLift==1.);
    LiftGauge=FMath::Clamp(LiftGauge+(Inspecting && FreeHand?1.39:-1.62)*Dt,0.,1.);
    DrawLamp=FMath::Clamp(DrawLamp+(LightOn?1.09:-1.27)*Dt,0.,1.);
    LampPower=FBoard::Ease(.68,.81,DrawLamp);
    const auto Position=Lemuria::FWeir::Local(S.X,S.Y);
    Spot=Lemuria::FWorkLight::Meter(Court.Inside,Position.X,Position.Y,S.Z-Lemuria::FWeir::Level);
    if(DrawLamp<=.37)
    {
        Torch->SetHiddenInGame(true);TorchHand->SetHiddenInGame(true);
        Beam->SetVisibility(false);Beam->SetIntensity(0.f);
    }
}

void FSkiff::SeatPointers(const FTransform& Arm,double Gas)
{
    const double Angle=DepthM>50.?-133.:125.-5.*FMath::Clamp(DepthM,0.,50.);
    DepthBody->SetWorldTransform(Arm);
    DepthNeedle->SetWorldTransform(FTransform(FRotator(Angle,0.,0.),DialCentre)*Arm);
    DepthAir->SetWorldTransform(FTransform(FRotator(116.+128.*FMath::Clamp(Gas,0.,1.),0.,0.),AirCentre)*Arm);
    for(auto* C:{DepthBody,DepthNeedle,DepthAir})C->SetHiddenInGame(!W.VisibleArms);
}

void FSkiff::SeatTorch(const FTransform& GripAt,double Power)
{
    Torch->SetWorldTransform(GripAt);Torch->SetHiddenInGame(!W.VisibleArms);
    const auto& Case=Torch->GetComponentTransform();
    Beam->SetWorldLocationAndRotation(Case.TransformPosition(LampLip),Case.GetRotation());
    Beam->SetOuterConeAngle(float(Spot.Outer));
    Beam->SetIntensity(float(2140.*Power));Beam->SetVisibility(Power>.0001);
}

void FSkiff::PrewarmDive()
{
    const auto Q=W.View.Quaternion();const FTransform Eye(Q,W.Eye);
    const auto Arm=FTransform(AcrossChest(),FVector(37.,-2.,-7.))*Eye;
    SeatPointers(Arm,1.);
    const auto Barrel=FTransform(FRotator(3.9,-4.7,-42.),FVector(35.,18.,-10.))*Eye;
    TorchHand->SetWorldTransform(FTransform(FRotator(0.,90.,-14.),PowerGrip)*Barrel);
    TorchHand->SetHiddenInGame(false);SeatTorch(Barrel,1.);
}

void FSkiff::DiveArm(int32 Id,const FVector& Shoulder,const FVector& Wrist,const FQuat& Palm,const FVector& Hinge)
{
    const auto Q=W.View.Quaternion();
    const auto& S=Swimmer;
    if(!Id)
    {
        // The clasp is fitted to the positive forearm. Mirror only the
        // open palm. Move the elbow across the chest, not the camera.
        const auto Base=AtJoint(Wrist,Shoulder,Hinge,27.5,32.4);
        const auto Start=FRotationMatrix::MakeFromZY(Wrist-Base,Palm.GetAxisY()).ToQuat();
        // The turning shoulder trails the eye at the bypass. Roll the
        // forearm and bring the elbow in, without zoom or extra arm span.
        const double Tuck=Court.Inside?FBoard::Ease(9.,17.,-Q.UnrotateVector(Shoulder-W.Eye).X):0.;
        const auto End=Q*AcrossChest(Tuck);
        const auto Aim=W.Eye+Q.RotateVector(FVector(23.+Tuck,-4.1-.9*Tuck,-3.9*(1.-Tuck)));
        const auto Reach=Aim-End.RotateVector(DialCentre+FVector(0,0,27.5));
        // The left palm stays on the loaded handle or mask clasp. The
        // gauge still moves with the arm but cannot steer its owner.
        const double Age=DryGardenLogic.Busy()?DryGardenLogic.Age():Court.GripTime>0.?Lemuria::FPullHand::End-Court.GripTime:0.;
        const double U=FBoard::Ease(0.,1.,LiftGauge)*(1.-FBoard::Ease(0.,Lemuria::FPullHand::Arrive,Age));
        const auto Rotate=FQuat::FindBetweenNormals((Base-Shoulder).GetSafeNormal(),(Reach-Shoulder).GetSafeNormal());
        const auto Joint=Shoulder+FQuat::Slerp(FQuat::Identity,Rotate,U).RotateVector(Base-Shoulder);
        const auto Lower=FQuat::Slerp(Start,End,U);
        const auto Tip=Joint+Lower.GetAxisZ()*27.5;
        const auto Fingers=FQuat::Slerp(Palm,End,U);
        T.Arms[0].Forearm->SetWorldScale3D(FVector::OneVector);
        auto* Skin=Clasped?CrankGrip:PullSkin?Folding[PullSkin-1]:Scull[0];
        Sleeve(0,Skin,Shoulder,FTransform(Fingers,Tip,FVector(1.,-1.,1.)),Joint-Tip,Lower.GetAxisY());
        if(Clasped)HandleGap=GripGap();
        SeatPointers(T.Arms[0].Forearm->GetComponentTransform(),S.Reserve);
        return;
    }
    // Reach down outside the view for the belt clip. Use the same rigid
    // grasp on the way out and back; the thumb stays beside the switch.
    const auto HandAt=FRotator(0.,90.,-14.).Quaternion();
    const double U=FBoard::Ease(.37,1.,DrawLamp);
    const double Bob=FMath::Sin(S.Stroke*.5);
    const auto Frame=Q*FRotator(FMath::Lerp(-16.,3.9+.66*Bob-Spot.Rake,U),FMath::Lerp(6.,-4.7+.51*FMath::Cos(S.Stroke),U),-42.).Quaternion();
    const auto Grasp=Frame*HandAt;
    const auto Seat=W.Eye+Q.RotateVector(FMath::Lerp(FVector(10.,19.5,-33.),FVector(24.5,15.2,-11.2+.49*Bob),U));
    const auto Want=Seat+Frame.RotateVector(PowerGrip);
    auto Target=Shoulder+(Want-Shoulder).GetClampedToMaxSize(57.5);
    // Let the lamp move in the picture when the head turns ahead of the
    // shoulders. Keep the barrel and grip together, and let the elbow
    // follow a compliant wrist instead of twisting it around a fixed point.
    const FVector HandAxis=Grasp.GetAxisZ();
    const FVector Elbow=AtJoint(Target,Shoulder,-HandAxis,27.5,32.4);
    const FVector Axis=(Target-Elbow).GetSafeNormal();
    const double Bend=FMath::Acos(FMath::Clamp(FVector::DotProduct(Axis,HandAxis),-1.,1.));
    constexpr double StartBend=.48869219,SoftBend=.17453293;
    if(Bend>StartBend)
    {
        const double Limit=StartBend+SoftBend*(1.-FMath::Exp((StartBend-Bend)/SoftBend));
        const auto Swing=FQuat::FindBetweenNormals(HandAxis,Axis);
        const auto ArmAxis=FQuat::Slerp(FQuat::Identity,Swing,Limit/Bend).RotateVector(HandAxis);
        const auto Forearm=27.5*ArmAxis;
        const auto Upper=(Target-Forearm-Shoulder).GetSafeNormal();
        Target=Shoulder+32.4*Upper+Forearm;
    }
    if(DrawLamp<=.37)
    {
        const double V=FBoard::Ease(0.,.37,DrawLamp);
        const auto Hand=FQuat::Slerp(Palm,Grasp,V);
        Sleeve(1,Scull[1],Shoulder,FTransform(Hand,FMath::Lerp(Wrist,Target,V)),FMath::Lerp(Hinge,-Grasp.GetAxisZ(),V),Hand.GetAxisY());
        return;
    }
    Sleeve(1,TorchHand,Shoulder,FTransform(Grasp,Target),-Grasp.GetAxisZ(),Grasp.GetAxisY());
    SeatTorch(FTransform(Frame,Target-Frame.RotateVector(PowerGrip)),LampOutput());
}

void FSkiff::RecordGauge(FString& Rows,int32 Frame) const
{
    const auto& Body=DepthBody->GetComponentTransform();
    const auto& Arm=T.Arms[0].Forearm->GetComponentTransform();
    const auto& Raised=TorchHand->GetComponentTransform();
    const auto& Case=Torch->GetComponentTransform();
    const auto Reading=[&Body](const UStaticMeshComponent* Pointer)
    {
        const auto Axis=Body.InverseTransformVectorNoScale(Pointer->GetComponentTransform().GetUnitAxis(EAxis::X));
        return FMath::RadiansToDegrees(FMath::Atan2(Axis.Z,Axis.X));
    };
    const auto Centre=DepthNeedle->GetComponentLocation();
    const auto Normal=Body.GetUnitAxis(EAxis::Y);
    const double FaceGap=FVector::Distance(Arm.TransformPosition(DialCentre),Centre)+
        FVector::Distance(Arm.TransformPosition(AirCentre),DepthAir->GetComponentLocation())+
        FVector::Distance(Arm.GetScaledAxis(EAxis::Y),Normal);
    const auto Check=Raised.TransformPosition(FVector(3.4,0.,7.1));
    const auto BeamAt=Beam->GetComponentLocation(),Ray=Beam->GetForwardVector();
    const double Optical=FVector::Distance(Case.TransformPosition(LampLip),BeamAt)+FVector::Distance(Ray,Case.GetUnitAxis(EAxis::X));
    const double Joint=FMath::Clamp(FVector::DotProduct(Raised.GetUnitAxis(EAxis::Z),T.Arms[1].Forearm->GetComponentTransform().GetUnitAxis(EAxis::Z)),-1.,1.);
    Rows+=FString::Printf(TEXT("%d,%d,%.7f,%d,%.7f,%.6f,%.7f,%.6f,%.5f,%.5f,%.6f,%.6f,%.6f,%.5f"),
        Frame,int(!DepthBody->bHiddenInGame),LiftGauge,int(!Torch->bHiddenInGame),LampOutput(),Beam->Intensity,
        Swimmer.Reserve,DepthM,Reading(DepthNeedle),Reading(DepthAir),FVector::Distance(Check,Case.GetLocation()),FaceGap,Optical,
        FMath::RadiansToDegrees(FMath::Acos(Joint)));
    for(const FVector& V:{Centre,Normal,BeamAt,Ray})Rows+=FString::Printf(TEXT(",%.7f,%.7f,%.7f"),V.X,V.Y,V.Z);
    Rows+=FString::Printf(TEXT(",%d,%d,%d,%d,%d,%d,%.5f,%.5f\n"),int(!Scull[0]->bHiddenInGame),int(!Scull[1]->bHiddenInGame),
        int(!TorchHand->bHiddenInGame),int(!DepthNeedle->bHiddenInGame),int(!DepthAir->bHiddenInGame),int(Beam->IsVisible()),
        Beam->OuterConeAngle,Beam->InnerConeAngle);
}
