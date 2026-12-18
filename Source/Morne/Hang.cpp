#include "Downwind.h"
#include "BeachWalker.h"
#include "Spur.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Math/RotationMatrix.h"

namespace
{
    FVector Articulate(const FVector& A,const FVector& B,const FVector& Pole,double Lower,double Upper)
    {
        const FVector Axis=(B-A).GetSafeNormal();
        const double Span=FMath::Max(1.,FVector::Distance(A,B));
        const double Along=FMath::Clamp((Lower*Lower-Upper*Upper+Span*Span)/(2.*Span),-Lower,Lower);
        const double Deflection=FMath::Sqrt(FMath::Max(0.,Lower*Lower-Along*Along));
        return A+Axis*Along+FVector::VectorPlaneProject(Pole,Axis).GetSafeNormal()*Deflection;
    }
}

void FDownwind::SuspendBody(const FQuat& Heading,double Weight)
{
    const FVector Centre=W.GetActorLocation(),Up=FVector::UpVector;
    const FVector Sideways=Heading.GetAxisY(),Ahead=Heading.GetAxisX();
    const auto& S=Trip.Wing;
    const double Tilt=FMath::SmoothStep(26.,81.,-W.Aim.Pitch);
    // The suspension sits between the pilot and the airmass. A bank rolls
    // the wing farther than the pelvis, and the head farther still towards
    // level. The feet swing on their own time, not with the view direction.
    const double Lean=Weight*(6.5+4.8*FMath::Sin(.92*S.Time)*S.BankRate);
    const FQuat Seat=Heading*FRotator(Lean,0.,Weight*FMath::RadiansToDegrees(S.Roll)*.33).Quaternion();
    FVector Hip=Centre+Heading.RotateVector(FVector(-2.2-5.8*Weight,1.9*Weight*S.Lean,91.5-3.1*Weight));
    FVector ShoeAt[2];FQuat Shoes[2];
    for(int32 I=0;I<2;++I)
    {
        const double Side=I?1.:-1.;
        auto& Foot=W.Feet[I];
        double Rise=0.,Wave=0.,Toe=0.,Length=0.,Angle=0.;
        if(Carried())
        {
            // Run out the last step. Feet hang forward under the harness;
            // come back underneath the pilot before the flare finishes.
            const double Tuck=FMath::Sin(2.24*S.Time+.4*Side);
            const double FinalStep=(1.-Lemuria::Settle(S.Time/.65));
            Length=Weight*(46.+3.6*Side+3.1*Tuck-8.*S.Brake)+FinalStep*(I?-32.:0.);
            Toe=Weight*(-15.+6.*Side+3.1*Tuck)+FinalStep*(I?-12.:0.);
            Rise=Weight*(44.+3.*Side+2.7*Tuck)+FinalStep*(I?14.:1.3);
            Wave=1.;Angle=Weight*(1.9*S.Lean+1.3*Tuck);
        }
        else
        {
            const double Strides=StepDistance/52.;
            const double Previous=2.*std::floor((Strides-I)*.5)+I;
            const double A=FMath::Max(0.,Previous),B=Previous+2.;
            const double Stage=Strides-Previous;
            const double Cycle=Lemuria::Settle((Stage-(Previous<0.?1.:.34))/(Previous<0.?.86:1.52));
            Wave=FMath::Sin(PI*Cycle);
            if(Wave<.0001)Wave=0.;
            Length=52.*(FMath::Lerp(A,B,Cycle)-Strides);
            Toe=-11.*Wave*FMath::Cos(PI*Cycle);Rise=14.*Wave;
        }
        const FVector Local(Length+2.,Side*(11.8+Weight*2.7)+Angle,0.);
        auto Contact=Centre+Heading.RotateVector(Local);
        float Z=Centre.Z;FVector Normal=Up;bool Sand=false;
        if(!Carried() && W.GroundAt(Contact,Z,&Normal,&Sand) && FMath::Abs(Z-Centre.Z)<21.f)Contact.Z=Z;
        else{Normal=Up;Sand=false;}
        const auto FootFrame=FRotationMatrix::MakeFromZX(Normal,Ahead).ToQuat();
        Shoes[I]=FootFrame*FRotator(Toe,Side*(6.+5.*Weight),-1.6*Weight*Side).Quaternion();
        ShoeAt[I]=Contact+Up*Rise;
        Foot.Down=ShoeAt[I];Foot.Yaw=Shoes[I].Rotator().Yaw;Foot.Swing=Wave;Foot.Lift=Rise;
        Foot.Clearance=Rise;Foot.Soft=Sand;Foot.Seated=0;Foot.Surface=Contact.Z;Foot.Placed=true;Foot.Moving=false;
        const auto Delta=Contact+Up*Rise+Shoes[I].GetAxisZ()*10.-Hip-Sideways*Side*10.1;
        Hip.Z+=FMath::Min(0.,Delta.Z+FMath::Sqrt(FMath::Max(0.,82.84*82.84-Delta.SizeSquared2D())));
    }
    W.Body[6]->SetWorldLocationAndRotation(Hip,Seat);
    // The thighs rock back with the seat. The chest stays over the
    // brake cords and comes forward slightly in a loaded turn.
    const double Brace=-Weight*(1.1+9.3*FMath::Abs(S.Roll));
    const auto Chest=Heading*FRotator(Brace,0.,Weight*FMath::RadiansToDegrees(S.Roll)*.33).Quaternion();
    W.Body[7]->SetWorldLocationAndRotation(Hip,Chest);
    T.Waist->SetWorldLocationAndRotation(Hip,Seat);T.Waist->SetHiddenInGame(false);
    for(int32 I=0;I<2;++I)
    {
        const double Side=I?1.:-1.;
        auto& Foot=W.Feet[I];
        const FVector Ankle=ShoeAt[I]+Shoes[I].GetAxisZ()*10.,Socket=Hip+Sideways*Side*10.1;
        const FVector Knee=Articulate(Ankle,Socket,Ahead+Sideways*Side*(.09+.19*Weight),39.,44.);
        const auto Shin=FRotationMatrix::MakeFromZY(Knee-Ankle,Sideways).ToQuat();
        const auto Thigh=FRotationMatrix::MakeFromZY(Socket-Knee,Sideways).ToQuat();
        W.Body[I*3]->SetWorldLocationAndRotation(ShoeAt[I],Shoes[I]);
        W.Body[I*3+1]->SetWorldLocationAndRotation(Knee-Shin.GetAxisZ()*49.,Shin);
        W.Body[I*3+2]->SetWorldLocationAndRotation(Socket-Thigh.GetAxisZ()*93.,Thigh);
        Foot.Span=FVector::Distance(Ankle,Socket);
        W.Banks[I]->SetVisibility(false);
    }
    const double Load=Carried()?Lemuria::Settle(S.Time/.85):0.;
    const double Jog=Carried()?0.:FMath::Min(W.FlatVelocity.Size2D()/355.,1.);
    const double Bob=Jog*FMath::Sin(StepDistance*PI/26.);
    W.Height=159.-5.*Weight+1.4*Bob;
    // Pivot about the neck. Rotating a long forward offset with the head
    // would move the near eye into its own sleeve on a downward glance.
    const double Relative=FMath::DegreesToRadians(W.Aim.Yaw-Heading.Rotator().Yaw);
    const double CheckBack=Weight*FMath::SmoothStep(51.,114.,FMath::Abs(FMath::UnwindDegrees(W.Aim.Yaw-Heading.Rotator().Yaw)));
    // When the pilot checks behind a shoulder the eye follows an arc back
    // over the spine. The two brake loops and both wrists stay under load.
    const FVector EyeLead=Ahead*(2.+10.*Tilt-15.*CheckBack)+Sideways*(5.*CheckBack*FMath::Sin(Relative))
        +FRotator(0,W.Aim.Yaw,0).Vector()*(2.5+3.*Tilt);
    W.Eye=Centre+EyeLead+Up*(W.Height-2.85*Tilt+.22*FMath::Sin(W.Clock*1.41)+2.*CheckBack);
    if(Carried() && S.Flare>0.)
    {
        const auto Standing=FRotator(0,W.Aim.Yaw,0).Vector()*(9.+15.*Tilt);
        W.Eye+=(Standing-EyeLead)*Lemuria::Settle((S.Flare-.75)*4.);
    }
    W.View=W.Aim;W.View.Pitch+=.23*Bob+Load*(2.5*S.Pitch+.086*FMath::Sin(.74*S.Time));
    const double Roll=Load*.49*FMath::RadiansToDegrees(S.Roll);
    W.View.Pitch+=Roll*FMath::Sin(Relative)*FMath::Cos(FMath::DegreesToRadians(W.View.Pitch));
    W.View.Roll=Roll*FMath::Cos(Relative)+W.Lean+.69*Jog*FMath::Sin(W.Stride);
}

void FDownwind::ArmTo(int32 Index,const FVector& Shoulder,const FVector& Wrist,const FQuat& Knuckle,const FVector& Pole,const FVector& Across)
{
    auto& Arm=T.Arms[Index];
    W.Body[8+Index]->SetHiddenInGame(true);
    for(auto* Part:{Arm.Forearm,Arm.Sleeve,Grip[Index]})Part->SetHiddenInGame(!W.VisibleArms);
    Grip[Index]->SetWorldTransform(FTransform(Knuckle,Wrist,FVector(1.,Index?1.:-1.,1.)));
    const FVector Elbow=Articulate(Wrist,Shoulder,Pole,27.5,32.4);
    Arm.Sleeve->SetWorldLocationAndRotation(Shoulder,FRotationMatrix::MakeFromZY(Shoulder-Elbow,Across).ToQuat());
    Arm.Forearm->SetWorldLocationAndRotation(Wrist,FRotationMatrix::MakeFromZY(Wrist-Elbow,Across).ToQuat());
    Reach=FMath::Max(Reach,FVector::Distance(Shoulder,Wrist));
    if(W.Recorder)
    {
        HeadGap=FMath::Min(HeadGap,FMath::PointDistToSegment(W.Eye,Shoulder,Elbow));
        HeadGap=FMath::Min(HeadGap,FMath::PointDistToSegment(W.Eye,Elbow,Wrist));
        if(!Bag->bHiddenInGame)
        {
            // Compressed envelope including buckle tops, not the loop
            // itself. Sweep the cuff and sleeve above the long bundle.
            for(int32 I=0;I<=40;++I)
            {
                const double U=I*.025;
                const FVector Centre=Bag->GetComponentTransform().InverseTransformPosition(FMath::Lerp(Wrist,Elbow,U));
                const FVector D=(Centre-FVector(0,0,15.)).GetAbs()-FVector(40.7,22.,15.4);
                const double Radius=U<.35?3.15:5.7;
                CuffGap=FMath::Min(CuffGap,D.ComponentMax(FVector::ZeroVector).Size()-Radius);
            }
        }
    }
}

void FDownwind::Carry()
{
    const double Age=Trip.Age;
    const auto Ease=[Age](double A,double B){return Lemuria::Settle((Age-A)/(B-A));};
    const FQuat Facing=FRotator(0.,W.Aim.Yaw,0.).Quaternion();
    const FVector Up=FVector::UpVector,Across=Facing.GetAxisY(),Ahead=Facing.GetAxisX();
    const double Fold=W.Crouch;
    W.Eye-=Ahead*(13.*Fold);
    const auto Spine=FQuat::Slerp(W.Body[7]->GetComponentQuat(),Facing*FRotator(-64.,0,0).Quaternion(),Fold);
    W.Body[7]->SetWorldRotation(Spine);
    // Counterbalance the carrying side instead of swinging the other
    // fingertips through the top pocket as the torso folds.
    const auto Left=W.Body[7]->GetComponentTransform().TransformPosition(FVector(.4,-19.67,48.1));
    W.Body[8]->SetWorldLocationAndRotation(Left,FQuat::Slerp(W.Body[8]->GetComponentQuat(),Facing*FRotator(-24.,-13.,15.).Quaternion(),Fold));
    if(Age<.76)return;
    if(Age>=2.7)
    {
        Bag->SetHiddenInGame(true);
        Grip[1]->SetHiddenInGame(true);
        auto& Arm=T.Arms[1];Arm.Sleeve->SetHiddenInGame(true);Arm.Forearm->SetHiddenInGame(true);
        return;
    }
    const double Travel=Ease(1.38,2.65),Lift=Ease(1.34,2.26);
    const FVector Handle=Packed.TransformPosition(Saddle);
    const FQuat Start=FRotator(0,8.,0).Quaternion();
    const FVector Initial=Start.UnrotateVector(Handle-Kneel);
    // Lift before swinging the long axis back beside the hip. The exact
    // first position and normal come from the rock, not an idealised plane.
    FVector At=FMath::Lerp(Initial,FVector(-3.,58.,91.),Travel);
    At.Z=FMath::Lerp(Initial.Z,91.,Lift);
    At+=FVector(6.,2.,0.)*FMath::Sin(PI*Travel);
    const FVector Goal=Age<1.34?Handle:W.GetActorLocation()+Facing.RotateVector(At);
    const FQuat Bundle=Facing*FQuat::Slerp(Start.Inverse()*Packed.GetRotation(),FQuat::Identity,Travel);
    if(Age>=1.34)Bag->SetWorldLocationAndRotation(Goal-Bundle.RotateVector(Saddle),Bundle);
    const FQuat Frame=Bag->GetComponentQuat();
    const double Bend=FMath::DegreesToRadians(40.+44.*Travel);
    const FQuat Palm=FRotationMatrix::MakeFromYZ(-Frame.GetAxisX(),Frame.GetAxisY()*FMath::Cos(Bend)-Frame.GetAxisZ()*FMath::Sin(Bend)).ToQuat();
    const FVector Shoulder=W.Body[7]->GetComponentTransform().TransformPosition(FVector(.4,19.67,48.1));
    const double Take=Ease(.76,1.26);
    const FVector Wrist=FMath::Lerp(Shoulder+Ahead*12.+Across*7.-Up*45.,Goal-Palm.RotateVector(FVector(3.4,0.,7.7)),Take)
        +Up*(6.*FMath::Sin(PI*Take));
    ArmTo(1,Shoulder,Wrist,Palm,Across*.78-Ahead*.76+Up*.44,Across);
    Lifting=Age>=1.26;
    const FTransform& Pack=Bag->GetComponentTransform();
    SaddleError=FVector::Distance(Grip[1]->GetComponentTransform().TransformPosition(FVector(3.4,0.,7.7)),Pack.TransformPosition(Saddle));
    if(!W.Recorder || !Lifting)return;
    // Distance of the last corner past the 16:9 review frame's lower edge.
    FVector Lo,Hi;Bag->GetLocalBounds(Lo,Hi);Clearance=1000.;
    for(int32 I=0;I<8;++I)
    {
        const FVector Corner(I&1?Lo.X:Hi.X,I&2?Lo.Y:Hi.Y,I&4?Lo.Z:Hi.Z);
        const auto Point=W.View.UnrotateVector(Pack.TransformPosition(Corner)-W.Eye);
        Clearance=FMath::Min(Clearance,-Point.Z-Point.X*FMath::Tan(FMath::DegreesToRadians(44.))*9./16.);
    }
}

void FDownwind::Riser(const FTransform& Rig,double Load)
{
    const FVector Up=Rig.GetUnitAxis(EAxis::Z),Across=Rig.GetUnitAxis(EAxis::Y),Forward=Rig.GetUnitAxis(EAxis::X);
    for(auto* Part:{Cloth,Lines,Gear}){Part->SetHiddenInGame(false);Part->SetWorldTransform(Rig);}
    const auto Pin=[this](FName Name,const FVector& V){Webbing->SetVectorParameterValue(Name,FLinearColor(FVector3f(V)));};
    Pin(TEXT("WebAnchor"),Rig.GetLocation());Pin(TEXT("WebUp"),Up);Pin(TEXT("WebAcross"),Across);
    const auto& S=Trip.Wing;
    Error=Reach=0.;
    for(int32 I=0;I<2;++I)
    {
        const double Side=I?1.:-1.;
        const double Pressure=FMath::Max(0.,S.Lean*Side)+.54*FMath::Max(0.,S.Brake);
        const double Play=.044+.032*FMath::Sin(1.74*S.Time+.93*Side);
        const double Pull=FMath::Lerp(FMath::Clamp(.94*Pressure+Play,0.,1.),1.,S.Flare);
        Brake[I]=11.6*Pull;
        // Palm and web share one actuator. Nothing above the metal
        // thimbles moves with the hand; it follows the actual canopy.
        const FVector Shift=Rig.TransformVector(FVector(-2.1,-.8*Side,-11.6)*Pull);
        Pin(I?TEXT("WebStarboard"):TEXT("WebPort"),Shift);
        const FVector Shoulder=W.Body[7]->GetComponentTransform().TransformPosition(FVector(.4,Side*19.67,48.1));
        const FVector Wrist=Rig.TransformPosition(FVector(26.624262,Side*30.01577,-12.3949))+Shift;
        const FQuat Knuckle=Rig.GetRotation()*FRotator(28.,-127.809652*Side,0.).Quaternion();
        ArmTo(I,Shoulder,Wrist,Knuckle,-Up-Forward*.43+Across*Side*(.87+.34*Load),Across);
        const FVector Bar=Gear->GetComponentTransform().TransformPosition(FVector(27.,30.5*Side,-4.))+Shift;
        const FVector Actual=Grip[I]->GetComponentTransform().TransformPosition(FVector(3.4,0.,7.7));
        Error=FMath::Max(Error,FVector::Distance(Actual,Bar));
    }
}

void FDownwind::Pose()
{
    const auto& S=Trip.Wing;
    const double Direction=87.+6.2*FMath::Sin(.72*W.Clock)+2.4*FMath::Sin(2.3*W.Clock);
    for(auto* Part:{Post,Vane})Part->SetWorldRotation(FRotator(0,Direction,0));
    if(Landfall)
    {
        W.Eye=Landfall<4?FVector(83.,-4277.,942.):Landfall<7?FVector(2570.,-1430.,480.):FVector(4290.,500.,181.);
        W.View=FRotator(Landfall<7?-20.79:-63.,46.31,0.);
        return;
    }
    if(!Active() && !Check)return;
    Lifting=false;SaddleError=Clearance=Reach=0.;CuffGap=HeadGap=1000.;
    const bool Fitting=Trip.Phase==FTrip::EPhase::Fit;
    const double Inflate=Fitting?Lemuria::Settle((Trip.Age-2.74)/.96):1.;
    if(Fitting && !Sail)Carry();
    const double Drop=Trip.Rollout()?Lemuria::Settle((Trip.Age-.77)/1.32):0.;
    const double Weight=Carried()?Lemuria::Settle(S.Time/.94)*Lemuria::Settle((S.Z-.83)/4.3):0.;
    const double Yaw=Carried() || Trip.Rollout()?FMath::RadiansToDegrees(S.Yaw):-87.08958486;
    const FQuat Heading=FRotator(0.,Yaw,0.).Quaternion();
    if(OwnsFeet())SuspendBody(Heading,Weight);
    if(Inflate<.001 || Drop>.999)
    {
        if(Sail)Stow();
        return;
    }
    Sail=true;
    const double Flare=Carried() || Trip.Rollout()?S.Flare:0.;
    const double Lurch=1.-Inflate+Drop;
    const double Pitch=FMath::RadiansToDegrees(S.Pitch)*.52+Lurch*29.;
    const double Bank=FMath::RadiansToDegrees(S.Roll);
    const auto WingFrame=FRotator(Pitch,Yaw,Bank).Quaternion();
    const FVector Root=W.GetActorLocation()+Heading.RotateVector(FVector(16.7-5.*Flare-12.*Lurch,1.8*Weight*S.Lean,W.Height-6.*Flare-53.*Lurch));
    Riser(FTransform(WingFrame,Root),Weight);
}
