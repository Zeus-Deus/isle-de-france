#include "Skiff.h"
#include "BeachWalker.h"
#include "Fieldwork.h"
#include "ShoreSound.h"
#include "Spur.h"
#include "Tow.h"
#include "Camera/CameraComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Math/RotationMatrix.h"

bool FSkiff::PrepareSwim()
{
    auto* Parent=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/LeMorne/Materials/M_WetPlate.M_WetPlate"));
    auto* Rim=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/LeMorne/Materials/M_Visor.M_Visor"));
    if(!Parent || !Rim)return false;
    for(auto& Hand:Scull)
    {
        Hand=T.Piece(TEXT("SM_ScullHand"));
        if(!Hand)return false;
    }
    Blade[0]=T.Piece(TEXT("SM_FlukeLeft"));Blade[1]=T.Piece(TEXT("SM_Fluke"));
    if(!Blade[0] || !Blade[1])return false;
    Boot[0]=T.Piece(TEXT("SM_DiverBootLeft"));Boot[1]=T.Piece(TEXT("SM_DiverBoot"));
    Loose[0]=T.Piece(TEXT("SM_LooseFinLeft"));Loose[1]=T.Piece(TEXT("SM_LooseFin"));
    if(!Boot[0] || !Boot[1] || !Loose[0] || !Loose[1])return false;
    FaceShadow=T.Piece(TEXT("SM_SwimCrown"));if(!FaceShadow)return false;
    FaceShadow->SetHiddenInGame(true);FaceShadow->SetCastHiddenShadow(true);
    W.WetPlate=UMaterialInstanceDynamic::Create(Parent,&W);
    W.Visor=UMaterialInstanceDynamic::Create(Rim,&W);
    return W.WetPlate!=nullptr && W.Visor!=nullptr && PrepareTools();
}

void FSkiff::StandShadow()
{
    W.Body[7]->SetCastShadow(true);
    FaceShadow->SetCastShadow(false);
}

void FSkiff::Fins(bool Show)
{
    const auto P=Lemuria::FWeir::Local(Swimmer.X,Swimmer.Y);
    Stowage=Show && Court.Inside?(Lemuria::FGlassRow::Beside(P.X,P.Y)?1.:FBoard::Ease(78.1,80.34,P.X)):0.;
    for(int32 I=0;I<2;++I)
    {
        W.Body[3*I]->SetHiddenInGame(Show);
        Blade[I]->SetHiddenInGame(!Show || Stowage>0.);
        Boot[I]->SetHiddenInGame(Stowage==0.);
        Loose[I]->SetHiddenInGame(Stowage==0.);
    }
}

void FSkiff::FinClip(int32 Id,const FTransform& Sole,const FTransform& Waist)
{
    // The closed and empty pockets register on the same heel. Clear the
    // toe before sweeping each blade back beside the harness. Reverse the
    // transfer on the same stretch of water if the player changes course.
    Boot[Id]->SetWorldTransform(Sole);
    const double Side=Id?1.:-1.;
    const double Take=FMath::Clamp((Stowage-Id*.18)/.82,0.,1.);
    const double Slip=FBoard::Ease(0.,.28,Take),Carry=FBoard::Ease(.23,1.,Take);
    const auto ReleasedToe=Sole.TransformPosition(FVector(21.*Slip,0.,-4.*Slip));
    const auto Berth=Waist.TransformPosition(FVector(-32.,Side*18.5,45.));
    const auto Sweep=Waist.TransformVectorNoScale(FVector(-32.,Side*16.,-9.))*FMath::Sin(Carry*PI);
    const auto Hang=Waist.GetRotation()*FRotator(-88.,0.,Side*90.).Quaternion();
    Loose[Id]->SetWorldLocationAndRotation(FMath::Lerp(ReleasedToe,Berth,Carry)+Sweep,FQuat::Slerp(Sole.GetRotation(),Hang,Carry));
}

bool FSkiff::CanWade(const FVector& Point,float Z) const
{
    if(Z>=-91.f)return true;
    if(Z< -126.f || Point.Y> -340. || W.Field->AtRest())return false;
    const double Depth=Chart.Depth(Point.X*.01,Point.Y*.01);
    return Depth>.55 && Depth<1.38;
}

bool FSkiff::SwimStep(float Dt,FVector Walk,bool Down,bool Up)
{
    const auto P=W.GetActorLocation();
    const bool Here=!W.StreamMix || W.Remote.Awake;
    if(DryGardenLogic.Busy() && (!Walk.IsNearlyZero(.09) || Down || Up))DryGardenLogic.Abort();
    if(Knock.Busy() && (!Walk.IsNearlyZero(.09) || Down || Up))Knock.Cancel(W.Field->StoryState().Shift.Ledger);
    if(WardDesk.Busy() && (!Walk.IsNearlyZero(.09) || Down || Up))WardDesk.Cancel();
    if(Copying() && (!Walk.IsNearlyZero(.09) || Down || Up))CancelCopy();
    if(SpareCarry.Busy() && (!Walk.IsNearlyZero(.09) || Down || Up))SpareCarry.Cancel();
    if(Knock.Busy() || WardDesk.Busy() || Copying() || SpareCarry.Busy())
    {
        // The feet stay planted until the hand clears the desk or rack.
        // Suppress drift as well as input while CourtStep is suspended.
        Walk=FVector::ZeroVector;Down=Up=false;Swimmer.Rest();
    }
    if(SpareCarry.Occupied())Down=Up=false;
    const bool Wade=!Swimming() && ToBoat && FarSide && Walk.IsNearlyZero(.13);
    if(Wade)
    {
        // Round the launch it gets too deep to walk. Let the water take over.
        const auto Way=Homing.Toward(.01*P.X,.01*P.Y);Walk=FVector(Way.X,Way.Y,0.);
    }
    if(!Swimming())
    {
        if(!Here || (ToBoat && !Wade) || P.Y> -340. || W.Ground> -91.f || W.Field->AtRest() || Walk.IsNearlyZero(.05))return false;
        const double Depth=Chart.Depth(P.X*.01,P.Y*.01);
        if(Depth<1.071 && W.Ground> -109.f)return false;
        const double Level=Wave(P.X*.01,P.Y*.01,W.GetWorld()->GetTimeSeconds());
        if(!Swimmer.Enter(P.X*.01,P.Y*.01,W.Eye.Z*.01,Depth,false,Level))return false;
        W.Field->StopSteering();W.Touring=false;TrimYaw=W.Aim.Yaw;Aquatic=0.;Rising.Stop();W.Shift=FVector::ZeroVector;
        if(Wade){ToLadder=SwimLook=true;LastGaze=W.Aim;Walk=FVector::ZeroVector;}
        W.Pace=0.f;W.FlatVelocity=FVector::ZeroVector;
        UE_LOG(LogTemp,Display,TEXT("LEMURIA lifted from the sand %.3f m"),Depth);
    }
    W.Crouch=0.f;
    if(!Here)return true;
    auto& S=Swimmer;
    const bool Before=S.Wet;
    const double Now=W.GetWorld()->GetTimeSeconds();
    if(!Walk.IsNearlyZero(.09))ToRail=ToReef=ToLadder=false;
    if(ToLadder)
    {
        const auto Stroke=Homing.Toward(S.X,S.Y);
        Walk=FVector(Stroke.X,Stroke.Y,0.);Up=true;
        if(!W.Aim.Equals(LastGaze,.01))SwimLook=false;
        if(SwimLook && !Stroke.Arrived)
        {
            W.Aim.Yaw+=FMath::Clamp(FMath::FindDeltaAngleDegrees(W.Aim.Yaw,Walk.Rotation().Yaw)*3.1,-74.,74.)*Dt;
            W.Aim.Pitch+=FMath::Clamp((-9.-W.Aim.Pitch)*3.2,-71.,71.)*Dt;
            LastGaze=W.Aim;
        }
    }
    if(ToRail || ToReef)
    {
        const auto Stroke=Lemuria::FTow::Line(Crew.Hull,S.X,S.Y,ToRail,Lemuria::FCleaning::ReefX,Lemuria::FCleaning::ReefY);
        Walk=FVector(Stroke.X,Stroke.Y,0.);
        const auto ToPort=Lemuria::FTow::Local(Crew.Hull,S.X,S.Y);
        const bool ComeUp=ToRail && FMath::Abs(ToPort.X+.52)<1.9 && FMath::Abs(ToPort.Y+2.01)<2.1;
        if(ToRail)Up=true;
        // A look at passing fish releases the gaze only. Leave the line
        // pulling until the swimmer takes over propulsion or reaches it.
        if(!W.Aim.Equals(LastGaze,.01))SwimLook=false;
        if(SwimLook && (ComeUp || !Stroke.Arrived))
        {
            const double TargetYaw=ComeUp?FMath::RadiansToDegrees(Crew.Hull.Yaw)+90.:Walk.Rotation().Yaw;
            // Lead with the eyes but give the loaded shoulders a moment
            // to swing under the harness, particularly facing the rungs.
            const double TurnRate=ToRail && S.Equipped?(ComeUp?50.:55.):85.;
            W.Aim.Yaw+=FMath::Clamp(FMath::FindDeltaAngleDegrees(W.Aim.Yaw,TargetYaw)*4.2,-TurnRate,TurnRate)*Dt;
            const double TargetPitch=ComeUp?12.:(ToReef && S.Wet?-5.:-9.);
            W.Aim.Pitch+=FMath::Clamp((TargetPitch-W.Aim.Pitch)*3.2,-71.,71.)*Dt;
            LastGaze=W.Aim;
        }
        if(Stroke.Arrived && (!ToRail || (!S.Wet && (!SwimLook || Faces(FVector(-52.,-111.,65.),.89)))))ToRail=ToReef=false;
    }
    const auto Bay=[this,&S](double X,double Y,double Eye)
    {
        // Never derive a dive limit from the colour of the water. Stay
        // outside the hull, outboard and ladder until grabbing the rail.
        if(!Lemuria::FTow::Open(Crew.Hull,S.X,S.Y,X,Y))return -1.;
        if(!Allows(FVector(X,Y,Eye)*100.))return -1.;
        return FMath::Min(Chart.SwimDepth(S.X,S.Y,X,Y,S.Wet),Garden.Depth(Chart,X,Y));
    };
    // On the way to the ladder, stay afloat until the rest is a clear wade.
    S.ShoreFooting=Chart.Sand(S.X,S.Y)<.92 && (!ToLadder || Homing.Near(S.X,S.Y));
    if(Court.Inside || Court.Following() || Lemuria::FRefuge::Near(S))
    {
        const double PreviousHead=Court.Gate.Head;
        const auto* PC=Cast<APlayerController>(W.Controller);
        W.Hurried=W.Remote.Is(FSurveyInput::Brisk) || (PC && PC->IsInputKeyDown(EKeys::LeftShift));
        Court.Hurry=W.Hurried && !SpareCarry.Occupied() && Walk.SizeSquared()>.36 &&
            FVector::DotProduct(Walk.GetSafeNormal2D(),FRotator(0.,W.Aim.Yaw,0.).Vector())>.35;
        const auto Line=Court.Step(S,Shelf,Chart,Wave,Crew.Hull,Now-Dt,Dt,Walk.X,Walk.Y,Down,Up,Here,MaskLift>0.);
        if(W.Sound && (PreviousHead<.5)!=(Court.Gate.Head<.5))W.Sound->Seal(5);
        if(!W.Aim.Equals(LastGaze,.01))SwimLook=false;
        if(SwimLook && Line.Follow)
        {
            W.Aim.Yaw+=FMath::Clamp(FMath::FindDeltaAngleDegrees(W.Aim.Yaw,Line.Yaw)*4.4,-61.,61.)*Dt;
            W.Aim.Pitch+=FMath::Clamp((Line.Pitch-W.Aim.Pitch)*3.94,-47.,47.)*Dt;
            LastGaze=W.Aim;
        }
        if(Court.Home){Court.Home=false;ToRail=true;}
    }
    else S.Move(Bay,Wave,Now-Dt,Dt,Walk.X,Walk.Y,Down?1.:0.,Up?1.:0.,Here);
    if(!S.Active)
    {
        float Z=0.f;FVector Ground(S.X*100.,S.Y*100.,S.Ground*100.);
        if(W.GroundAt(Ground,Z) && Z>=-111.f && Z<=-32.f)
        {
            Ground.Z=Z;W.SetActorLocation(Ground);W.Ground=Z;W.Pace=0.f;W.Stride=0.f;
            for(auto& Foot:W.Feet)Foot=ABeachWalker::FFoot();
            HideGrips();Fins(false);StandShadow();DiveOff();ToRail=ToReef=false;GetUp(W.Eye);
            if(ToLadder){ToLadder=false;ToBoat=true;OffHold=0.;}
            UE_LOG(LogTemp,Display,TEXT("LEMURIA found the sand %.3f m"),-.01*Z);
            return true;
        }
        S.Active=true;
    }
    if(Before!=S.Wet && W.Sound)W.Sound->Skiff(S.Wet?6:7);
    if(Before!=S.Wet)
    {
        UE_LOG(LogTemp,Display,TEXT("LEMURIA eye across surface %d after %.2f m"),int(S.Wet),S.Distance);
    }
    // The pawn's root follows the swimmer, including its vertical travel.
    // The floor is a separate constraint, never substituted for the eye.
    Aquatic=FBoard::Ease(0.,.85,S.Time);
    const double RootZ=FMath::Max(S.Ground,S.Z-FMath::Lerp(1.59,.48,Aquatic*(1.-Court.Support)));
    W.SetActorLocation(FVector(S.X,S.Y,RootZ)*100.);
    W.Ground=100.*S.Ground;
    // At speed a kick carries the loaded hips down the line even when
    // looking sideways. Sculling in place frees the shoulders to turn.
    const double Offset=FMath::FindDeltaAngleDegrees(TrimYaw,W.Aim.Yaw);
    if(Court.OnPull() || DryGardenLogic.Busy() || Knock.Busy() || WardDesk.Busy() || Copying() || SpareCarry.Busy())return true; // eyes are free; keep the loaded shoulder at the handle
    if(S.Equipped)
    {
        const double Limit=FMath::Lerp(85.,25.,FBoard::Ease(.24,1.21,FMath::Sqrt(S.U*S.U+S.V*S.V)));
        TrimYaw+=FMath::Clamp(4.8*Offset,-Limit,Limit)*Dt;
    }
    else TrimYaw+=FMath::Clamp(Offset,-95.*Dt,95.*Dt);
    CourtStep(Dt);
    return true;
}

void FSkiff::SwimPose(float Dt)
{
    HideGrips();const auto& S=Swimmer;
    const bool Wearing=Crew.Kit.Worn() && S.Equipped;
    const double Weight=OnStair?Court.Support:0.;
    Fins(Wearing);
    const double Phase=S.Stroke;
    const double Pull=S.Effort;
    const auto Level=FRotator(0.,TrimYaw,0.).Quaternion();
    const auto Ahead=Level.GetAxisX(),Across=Level.GetAxisY(),Up=FVector::UpVector;
    const FVector Mid(S.X*100.,S.Y*100.,S.Z*100.);
    const double Free=FBoard::Ease(.56,1.21,S.Clear);
    const double Drive=Aquatic*(.29+.71*Pull)*(1.-Weight);
    // At the surface the shoulders hang from the buoyancy cell. Tilt
    // forward into trim as the mask goes down. A horizontal diver with a
    // dry face would carry almost the whole cylinder above the waterline.
    const double Float=FBoard::Ease(1.29,1.72,S.Clear)*(1.-FBoard::Ease(.03,2.4,S.Surface-S.Z));
    const double Wanted=FMath::Lerp(FMath::Lerp(84.,50.+26.*Pull,Free),8.+15.*Pull,Float);
    // The cell and cylinder roll into a kick together. Do not interpolate
    // the bottle attachment itself, or a tight turn can tear the LP joint.
    if(!Wearing || CastOff>=.80 || S.Clear<1.24)TrimPitch=Wanted;
    else if(!W.StreamMix || W.Remote.Awake)
        TrimPitch+=FMath::Clamp((Wanted-TrimPitch)*(1.-FMath::Exp(-8.*Dt)),-57.*Dt,57.*Dt);
    const double Pitch=FMath::Lerp(TrimPitch,3.+1.2*Pull,Weight);
    const double Bob=FMath::Sin(2.*Phase+.35);
    const double Roll=FMath::Lerp(Aquatic*FMath::Sin(Phase)*(.82+2.25*Pull),1.16*Pull*FMath::Sin(DryStep),Weight);
    W.Eye=Mid+Ahead*(FMath::Lerp(10.,17.,Aquatic))+Across*(Drive*1.25*FMath::Sin(Phase));
    W.View=W.Aim;W.View.Roll+=W.Amount*(Roll*.57+W.Lean*.42);
    W.View.Pitch+=W.Amount*(.44*Drive*Bob+.22*FMath::Sin(Phase)*(1.-Weight));
    W.Height=W.Eye.Z-W.GetActorLocation().Z;
    const auto Prone=FRotator(-Pitch,TrimYaw,Roll).Quaternion();
    // Shoulders stay below the surface with the face clear. Keep the
    // unloaded legs behind the pelvis; the knee floats during recovery.
    const FVector Neck=W.Eye-Ahead*17.-Up*(FMath::Lerp(24.,15.,Aquatic)+12.*Float);
    const double Release=FBoard::Ease(.0,.81,CastOff);
    FQuat Torso=Prone;
    FVector Pelvis=Neck-Prone.GetAxisZ()*46.;
    if(Weight>0.)
    {
        // The lower foot sets the maximum reachable hip. Do not put that
        // entire vertical correction into the view; the neck articulates.
        const auto A=Lemuria::FWeir::Local(S.X,S.Y);
        const double HipHeight=Mid.Z-Lemuria::FWeir::Level*100.-71.;
        const double Support=QuayGait.SupportHeight(A.X*100.,A.Y*100.,TrimYaw-Lemuria::FWeir::Heading,HipHeight);
        Pelvis=FMath::Lerp(Pelvis,FVector(Mid.X,Mid.Y,Lemuria::FWeir::Level*100.+Support),Weight);
        const double Bow=FBoard::Ease(26.,81.,-W.Aim.Pitch);
        // Looking straight down carries the head past the wet shirt hem.
        // Keep planted ankles and the support-limited hip in world space.
        W.Eye+=Weight*(Ahead*(17.*Bow-7.)+Up*(.93*Pull*FMath::Sin(DryStep*2.)-4.*Bow));
        W.Height=W.Eye.Z-W.GetActorLocation().Z;
    }
    if(Release>0.)
    {
        Torso=FQuat::Slerp(Prone,FreeHip.GetRotation(),Release);
        Pelvis=FMath::Lerp(Pelvis,FreeHip.GetLocation(),Release);
        if(!W.StreamMix || W.Remote.Awake)CastOff=FMath::Max(0.,CastOff-Dt);
    }
    W.Body[6]->SetWorldLocationAndRotation(Pelvis,Torso);
    W.Body[7]->SetWorldLocationAndRotation(Pelvis,Torso);
    // The full walking bust includes a rigid neck. With the chest prone
    // it puts a second head *ahead* of the camera. The linen already casts
    // the trunk; keep the cranium at the pupil, independent of body pitch.
    W.Body[7]->SetCastShadow(false);
    FaceShadow->SetWorldLocationAndRotation(W.Eye,W.View.Quaternion());
    FaceShadow->SetCastShadow(true);
    if(T.Belt)T.Waist->SetWorldTransform(W.Body[6]->GetComponentTransform());
    for(int32 I=0;I<2;++I)
    {
        const double Side=I?1.:-1.;const double L=Phase+I*PI;
        const double A=FMath::Sin(L),B=FMath::Cos(L);
        const FVector Socket=Pelvis+Across*(10.1*Side);
        const double Kick=FMath::Sin(2.*Phase+I*PI-.81);
        const double Flex=.5+.5*FMath::Cos(2.*Phase+I*PI);
        // As the bed rises a vertical flutter becomes a flatter frog kick.
        // Turn the knee out, not through the bed behind the ankle.
        const double KneeRoom=FBoard::Ease(.54,.98,S.Clear);
        const double SweepDive=FMath::Lerp(4.+5.8*Kick,-15.-17.*(1.-Pull)+Kick*(5.+11.*Pull),KneeRoom);
        const double Rake=FMath::DegreesToRadians(FMath::Lerp(SweepDive,-58.+19.*Pull+8.*Kick,Float));
        double Length=81.-(3.+6.*Pull)*Flex;
        FVector Axis=-Ahead*FMath::Cos(Rake)+Up*FMath::Sin(Rake)+Across*(.07*Side);
        FVector Ankle=Socket+Axis.GetSafeNormal()*Length;
        const double Bed=Court.Inside?S.Ground*100.:-100.*Garden.Depth(Chart,Ankle.X*.01,Ankle.Y*.01);
        Ankle.Z=FMath::Max(Ankle.Z,Bed+22.);
        Axis=(Socket-Ankle).GetSafeNormal();Ankle=Socket-Axis*Length;
        if(Release>0.)
        {
            Ankle=FMath::Lerp(Ankle,FreeShoe[I].TransformPosition(FVector(0,0,10.)),Release);
            Axis=(Socket-Ankle).GetSafeNormal();Length=FVector::Distance(Ankle,Socket);
        }

        // Clear the whole blade, 52 cm beyond the instep. Tuck it toward
        // the surface as the shoal rises, without changing ankle height.
        const double FootPitch=Wearing?-183.+17.*KneeRoom+(4.+5.*KneeRoom)*Kick:
            -174.+19.*KneeRoom+(6.+6.*KneeRoom)*Kick;
        auto Shoe=FRotator(FMath::Lerp(FootPitch,-99.+12.*Kick,Float),TrimYaw-Side*4.,Side*6.).Quaternion();
        if(Release>0.)Shoe=FQuat::Slerp(Shoe,FreeShoe[I].GetRotation(),Release);
        double TreadLift=0.;bool Planted=false;
        if(OnStair)
        {
            QuayFoot(I,Ankle,Shoe,TreadLift,Planted);
            // While the first boot is still floating, the stroke and
            // walking hip origins differ. Keep the unloaded ankle within
            // the actual shin/thigh span, never slide a planted sole.
            if(!Planted)Ankle=Socket+(Ankle-Socket).GetClampedToMaxSize(82.74);
            Length=FVector::Distance(Ankle,Socket);Axis=(Socket-Ankle).GetSafeNormal();
        }
        const double Reach=(39.*39.-44.*44.+Length*Length)/(2.*FMath::Max(1.,Length));
        const auto Tuck=-Up*(.32+.68*KneeRoom)+Across*Side*(1.-.76*KneeRoom);
        const FVector Pole=FVector::VectorPlaneProject(FMath::Lerp(Tuck,Ahead+Across*Side*.12,Weight),Axis).GetSafeNormal();
        const auto Knee=Ankle+Reach*Axis+Pole*FMath::Sqrt(FMath::Max(0.,39.*39.-Reach*Reach));
        const auto Shin=FRotationMatrix::MakeFromZY(Knee-Ankle,Across).ToQuat();
        const auto Thigh=FRotationMatrix::MakeFromZY(Socket-Knee,Across).ToQuat();
        auto& Foot=W.Feet[I];Foot.Down=Ankle-Shoe.GetAxisZ()*10.;Foot.Yaw=Planted?Shoe.Rotator().Yaw:TrimYaw;Foot.Swing=Planted?0.f:1.f;
        Foot.Clearance=Foot.Lift=TreadLift;Foot.Placed=Planted;Foot.Seated=0;Foot.Soft=false;Foot.Span=Length;
        W.Banks[I]->SetVisibility(false);
        W.Body[3*I]->SetWorldLocationAndRotation(Foot.Down,Shoe);
        if(Wearing)Blade[I]->SetWorldTransform(FTransform(Shoe,Foot.Down));
        if(Stowage>0.)FinClip(I,FTransform(Shoe,Foot.Down),W.Body[6]->GetComponentTransform());
        W.Body[3*I+1]->SetWorldLocationAndRotation(Knee-Shin.GetAxisZ()*49.,Shin);
        W.Body[3*I+2]->SetWorldLocationAndRotation(Socket-Thigh.GetAxisZ()*93.,Thigh);
        W.UpdateWaterContact(I,Dt,Ankle,Knee,Socket);
        // A quiet scull opens into alternating pulls. Let the whole palm
        // cup the water instead of straightening the climbing fingers.
        FVector Shoulder=Pelvis+Torso.RotateVector(FVector(.4,Side*19.67,48.1));
        const double Extension=FMath::Lerp(28.,38.+17.*A,Drive);
        const double Out=Side*(3.+(8.+9.*Drive)*B);
        FVector Wrist=Shoulder+Extension*Ahead+Across*Out-Up*(11.+5.*B+2.*A+4.*(1.-Pull));
        const auto Sweep=Wrist+Ahead*13.;
        const double PalmFloor=Court.Inside?S.Ground*100.:-100.*Garden.Depth(Chart,Sweep.X*.01,Sweep.Y*.01);
        Wrist.Z=FMath::Max(Wrist.Z,PalmFloor+19.);
        if(Weight>0.)Wrist=FMath::Lerp(Wrist,Shoulder+Ahead*(8.-Side*9.*Pull*FMath::Sin(DryStep))+Across*(Side*6.8)-Up*52.,Weight);
        Wrist=Shoulder+(Wrist-Shoulder).GetClampedToMaxSize(57.5);
        // Let the catch be led by the elbow, the hand trailing on recovery.
        // Keep the entire stroke in the swimmer's frame, not the boat's.
        auto Hinge=Across*Side-Up*(.20+.49*Free)-Ahead*.39;
        const auto ForearmAxis=(Wrist-AtJoint(Wrist,Shoulder,Hinge,27.5,32.4)).GetSafeNormal();
        const auto SweepAxis=(Ahead*(1.-.32*Pull)+Across*(Side*(.40*B-.33))-Up*(.08+.39*Flex)).GetSafeNormal();
        const auto Finger=FMath::Lerp(ForearmAxis,SweepAxis,.39+.10*A).GetSafeNormal();
        auto Hand=FRotationMatrix::MakeFromZX(Finger,-Up+Across*(Side*(.12+.42*B))).ToQuat();
        if(Weight>0.)Hand=FQuat::Slerp(Hand,FRotationMatrix::MakeFromZX(-Up+Ahead*.26,-Across*Side).ToQuat(),Weight);
        Uncurl[I]=0.;
        if(!I && (Court.GripTime>0. || DryGardenLogic.Busy()))GateHand(Wrist,Hand,Shoulder);
        if(!I && (Knock.Busy() || WardDesk.Busy() || Copying()))DeskArm(Shoulder,Wrist,Hand,Hinge);
        if(SpareCarry.Occupied())BearArm(I,Shoulder,Wrist,Hand,Hinge);
        else if(!I && Wearing && MaskLift>0. && MaskLift<1.)Unseal(Shoulder,Wrist,Hand,Hinge);
        else if(Wearing && (!I || DrawLamp>0.))DiveArm(I,Shoulder,Wrist,Hand,Hinge);
        else Sleeve(I,Scull[I],Shoulder,FTransform(Hand,Wrist,FVector(1.,Side,1.)),Hinge,Hand.GetAxisY());
        if(S.Surface-S.Z<.47 && !Court.Standing())
        {
            Foot.Press=T.Arms[I].Forearm->GetComponentLocation();Foot.Press.Z=FMath::Max(Foot.Press.Z,S.Surface*100.-46.);
            Foot.Surface=S.Surface*100.;
        }
    }
    W.UpdateWake(Dt);
}

void FSkiff::Visor(double Above)
{
    // The mask itself is nearer than the near plane once it is on. Its rim
    // is all the wearer sees of it, and all there is to say that it is on.
    // Above is how far up the brow it still is, as the slope of a sight line.
    if(!W.Visor)return;
    const bool In=Above<2.1;
    if(In!=VisorIn)
    {
        VisorIn=In;
        if(In)W.Lens->AddOrUpdateBlendable(W.Visor.Get(),1.f);
        else W.Lens->RemoveBlendable(W.Visor.Get());
    }
    if(!In)return;
    // Looking closer is attention, not a longer lens: the rim leaves sight.
    W.Visor->SetScalarParameterValue(TEXT("Above"),float(Above));
    W.Visor->SetScalarParameterValue(TEXT("Reach"),float(FMath::Tan(FMath::DegreesToRadians(.5*W.Lens->FieldOfView))/FMath::Tan(FMath::DegreesToRadians(44.))));
}

void FSkiff::WaterLens(bool Active)
{
    if(!W.WetPlate)return;
    const FVector Here=W.Eye*.01;
    const double World=W.GetWorld()->GetTimeSeconds();
    const auto P=Lemuria::FWeir::Local(Here.X,Here.Y);
    const bool Under=Active && (Court.Inside || (InPreview && SeaCheck>97 && P.X>=-3.));
    const double Shade=Under?FBoard::Ease(-3.,8.,P.X):0.;
    // Both passages are below sea level. The surface above the market
    // cannot submerge this eye, even on the way back towards the coast.
    const bool Pool=Under && (P.X>72. || Lemuria::FGlassRow::Beside(P.X,P.Y));
    const double Zone=Active?1.-FBoard::Ease(37.,53.,FMath::Sqrt(P.X*P.X+P.Y*P.Y)):0.;
    const auto Level=[this,World,Pool](double X,double Y)
    {
        if(!Pool)return Wave(X,Y,World);
        const auto Local=Lemuria::FWeir::Local(X,Y);
        return Lemuria::FRefuge::Surface(Local.X,Local.Y,World);
    };
    const double Z=Active?Level(Here.X,Here.Y):0.;
    const double Depth=Z-Here.Z;
    const bool In=Active && Depth>-.116;
    W.LowView.Watch(Active && Swimming() && !Court.Inside,-Depth);
    WaterAudio=Active?FBoard::Ease(-.062,.034,Depth):0.;
    if(In!=LensIn)
    {
        LensIn=In;
        if(In)W.Lens->AddOrUpdateBlendable(W.WetPlate.Get(),1.f);
        else W.Lens->RemoveBlendable(W.WetPlate.Get());
    }
    if(!In)return;
    const double SX=(Level(Here.X+.08,Here.Y)-Level(Here.X-.08,Here.Y))/.16;
    const double SY=(Level(Here.X,Here.Y+.08)-Level(Here.X,Here.Y-.08))/.16;
    auto* M=W.WetPlate.Get();
    const auto Solar=-FRotator(-W.DayAngle,86,0).Vector();
    const float Power=FMath::Min(1.32f,FMath::Pow(FMath::Sin(FMath::DegreesToRadians(W.DayAngle))/FMath::Sin(FMath::DegreesToRadians(11.4f)),.84f));
    M->SetVectorParameterValue(TEXT("LensPosition"),FLinearColor(FVector3f(Here)));
    M->SetVectorParameterValue(TEXT("Sunward"),FLinearColor(FVector3f(Solar)));
    M->SetScalarParameterValue(TEXT("SkyPower"),Power);
    M->SetVectorParameterValue(TEXT("WakeLevel"),FLinearColor(Z,SX,SY,1.f));
    M->SetVectorParameterValue(TEXT("Optical"),FLinearColor(FMath::Cos(FMath::DegreesToRadians(Beam->OuterConeAngle)),1,float(LampOutput()),1));
    M->SetVectorParameterValue(TEXT("Enclosure"),FLinearColor(Shade,Pool?1.:0.,Zone,1.));
    if(LampPower>0.)
    {
        M->SetVectorParameterValue(TEXT("LampRay"),FLinearColor(FVector3f(Beam->GetForwardVector())));
        M->SetVectorParameterValue(TEXT("LampStart"),FLinearColor(FVector3f(Beam->GetComponentLocation()*.01)));
    }
}

void FSkiff::Sounding(FString& Rows,int32 Frame) const
{
    const auto& S=Swimmer;
    Rows+=FString::Printf(TEXT("%d,%d,%d,%d,%.5f,%.6f,%.6f,%.6f,%.6f,%.6f,%.5f,%.5f,%d,%.6f,%.6f"),
        Frame,int(S.Active),int(S.Wet),int(LensIn),WaterAudio,S.Surface-S.Z,S.Clear,S.Reserve,S.Distance,S.Stroke,
        S.Surface,S.Ground,int(Grip),ArmSpan,HeadGap);
    const bool Open=S.Active && !Scull[0]->bHiddenInGame && !Scull[1]->bHiddenInGame;
    Rows+=FString::Printf(TEXT(",%.7f,%.7f,%d"),Uncurl[0],Uncurl[1],int(Open));
    const auto Append=[&Rows](FVector V){Rows+=FString::Printf(TEXT(",%.7f,%.7f,%.7f"),V.X,V.Y,V.Z);};
    for(int32 I=0;I<2;++I)
    {
        auto& Arm=T.Arms[I];
        const auto* Palm=S.Active?(!I && !CrankGrip->bHiddenInGame?CrankGrip:I && !TorchHand->bHiddenInGame?TorchHand:!Scull[I]->bHiddenInGame?Scull[I]:!TabGrip[I]->bHiddenInGame?TabGrip[I]:Arm.Palm):Arm.Palm;
        if(!I && S.Active)for(auto* Skin:Folding)if(!Skin->bHiddenInGame)Palm=Skin;
        const auto* Sole=Stowage>0.?Boot[I]:W.Body[3*I].Get();
        const UStaticMeshComponent* Parts[]={Palm,Arm.Forearm,Arm.Sleeve,Sole,W.Body[3*I+1],W.Body[3*I+2]};
        for(const auto* Part:Parts)
        {
            const auto& P=Part->GetComponentTransform();Append(P.GetLocation());
            for(const auto Ax:{EAxis::X,EAxis::Y,EAxis::Z})Append(P.GetScaledAxis(Ax));
        }
    }
    const auto& Turtle=Animals[Lemuria::FVisitors::Turtle]->GetComponentTransform();
    for(auto* Paddle:Paddles)
    {
        const auto& P=Paddle->GetComponentTransform();Append(Turtle.InverseTransformPosition(P.GetLocation()));
        for(const auto Ax:{EAxis::X,EAxis::Y,EAxis::Z})Append(Turtle.InverseTransformVector(P.GetScaledAxis(Ax)));
    }
    const bool Blades=!Blade[0]->bHiddenInGame && !Blade[1]->bHiddenInGame && W.Body[0]->bHiddenInGame && W.Body[3]->bHiddenInGame;
    Rows+=FString::Printf(TEXT(",%d\n"),int(Blades));
}
