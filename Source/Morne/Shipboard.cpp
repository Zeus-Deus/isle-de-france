#include "Skiff.h"
#include "BeachWalker.h"
#include "ShoreSound.h"
#include "Spur.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Math/RotationMatrix.h"

FVector FSkiff::AtJoint(const FVector& A,const FVector& B,const FVector& Pole,double Lower,double Upper)
{
    const FVector Axis=(B-A).GetSafeNormal();
    const double Span=FMath::Max(1.,FVector::Distance(A,B));
    const double Along=FMath::Clamp((Lower*Lower-Upper*Upper+Span*Span)/(2.*Span),-Lower,Lower);
    const double Bend=FMath::Sqrt(FMath::Max(0.,Lower*Lower-Along*Along));
    return A+Axis*Along+FVector::VectorPlaneProject(Pole,Axis).GetSafeNormal()*Bend;
}

FTransform FSkiff::DialSeat() const
{
    // The thumb rests on the bezel. The other pads support the back of
    // the enamel, leaving both grease strokes and the three bores clear.
    return FTransform(FRotator(60.,48.,-180.),FVector(-12.9139204393,-12.9973327605,1.),FVector(1.,-1.,1.))*Dial->GetComponentTransform();
}

void FSkiff::HideGrips()
{
    HideBearHands();
    Clasped=false;PullSkin=0;
    for(auto* Component:Folding)Component->SetHiddenInGame(true);
    for(auto* Component:{HelmHand,Rail[0],Rail[1],Cradle,Scull[0],Scull[1],BottleGrip,TabGrip[0],TabGrip[1],CrankGrip})Component->SetHiddenInGame(true);
    BuckleGap[0]=BuckleGap[1]=-1.;
    for(int32 I=0;I<2;++I)
    {
        auto& Arm=T.Arms[I];
        for(auto* Part:{Arm.Forearm,Arm.Sleeve,Arm.Palm})Part->SetHiddenInGame(true);
        W.Body[8+I]->SetHiddenInGame(!W.VisibleArms);
    }
    Grip=ArmSpan=0.;HeadGap=1000.;
    CatchGap[0]=CatchGap[1]=1000.;RailGap=0.;
    Uncurl[0]=Uncurl[1]=.65;
}

void FSkiff::Sleeve(int32 Id,UStaticMeshComponent* Hand,const FVector& Shoulder,const FTransform& Target,const FVector& Pole,const FVector& Y)
{
    auto& Arm=T.Arms[Id];
    const FVector Wrist=Target.GetLocation();
    const double Span=FVector::Distance(Shoulder,Wrist);
    W.Body[8+Id]->SetHiddenInGame(true);
    for(auto* Part:{Arm.Forearm,Arm.Sleeve,Hand})Part->SetHiddenInGame(!W.VisibleArms);
    Hand->SetWorldTransform(Target);
    const FVector Elbow=AtJoint(Wrist,Shoulder,Pole,27.5,32.4);
    const auto Across=Swimming() || Rising.Busy()?FRotator(0.,TrimYaw,0.).Quaternion().GetAxisY():FrameAtSea().GetUnitAxis(EAxis::Y);
    Arm.Sleeve->SetWorldLocationAndRotation(Shoulder,FRotationMatrix::MakeFromZY(Shoulder-Elbow,Across).ToQuat());
    Arm.Forearm->SetWorldLocationAndRotation(Wrist,FRotationMatrix::MakeFromZY(Wrist-Elbow,Y).ToQuat());
    ArmSpan=FMath::Max(Span,ArmSpan);
    HeadGap=FMath::Min(HeadGap,FMath::Min(FMath::PointDistToSegment(W.Eye,Shoulder,Elbow),FMath::PointDistToSegment(W.Eye,Elbow,Wrist)));
    Grip+=1.;
    if(Hand==Arm.Palm)
    {
        const FQuat Q=Target.GetRotation();
        Arm.Skin->SetVectorParameterValue(TEXT("Knuckle"),FLinearColor(FVector3f(Wrist+Q.RotateVector(FVector(1.,0.,10.8)))));
        Arm.Skin->SetVectorParameterValue(TEXT("Inward"),FLinearColor(FVector3f(Q.GetAxisX())));
        Arm.Skin->SetVectorParameterValue(TEXT("Raised"),FLinearColor(FVector3f(Q.GetAxisZ())));
        Arm.Skin->SetScalarParameterValue(TEXT("Uncurl"),Uncurl[Id]);
    }
}

// Plant in deck coordinates. A shoe must travel with the boat, not with the
// player's head. Move a single foot at a time; stop on the new support.
void FSkiff::Tread(float Dt,double Yaw)
{
    const FVector Now(Crew.X,Crew.Y,16.5);
    const FVector V=(Now-PrevDeck).GetClampedToMaxSize(105.*Dt)/FMath::Max(.001f,Dt);
    PrevDeck=Now;
    const int32 Landing=DeckGait.Walk(Now.X,Now.Y,Yaw,V.X,V.Y,Dt);
    if(Landing>=0)
    {
        ++W.Steps;
        if(W.Sound)W.Sound->Skiff(3+Landing);
    }
}

void FSkiff::Body(float Dt)
{
    HideGrips();
    const auto Craft=FrameAtSea();auto Sea=Waterline();
    const bool Climbing=Crew.State==EState::Ladder;
    if(Climbing && Crew.OpenWater && Crew.Tread<1.6)
    {
        const auto Point=Sea.TransformPosition(FVector(-52.,Lemuria::FChannel::Pickup,0.))*.01;
        const double Level=Wave(Point.X,Point.Y,W.GetWorld()->GetTimeSeconds());
        Sea.AddToTranslation(FVector(0,0,Lemuria::FChannel::Flotation(Crew.Tread,Level)));
    }
    const auto R=Crew.OpenWater?Lemuria::FChannel::Seat(Crew.Tread):FBoard::At(Crew.Tread,Crew.Sand);
    const double Align=FBoard::Ease(0.,.74,Crew.Age);
    const double Read=FBoard::Ease(.0,.56,Crew.CaseTime);
    const double LeanIn=FBoard::Ease(1.11,1.71,Crew.CaseTime)*(1.-FBoard::Ease(2.46,2.96,Crew.CaseTime));
    const double Unfasten=FBoard::Ease(.23,.56,Crew.CaseTime)*(1.-FBoard::Ease(1.14,1.65,Crew.CaseTime));
    const double Helm=Crew.Running()?1.:Crew.State==EState::Start?FBoard::Ease(0.,.74,Crew.Age):Crew.State==EState::Stop?Crew.Fold:0.;
    const double Crouch=FMath::Max(double(W.Crouch),Read)*(1.-Helm);
    const double Head=FMath::UnwindDegrees(W.Aim.Yaw-Sea.Rotator().Yaw);
    const double Bow=FMath::SmoothStep(39.,79.,-W.Aim.Pitch);
    if(Climbing)Stance=Crew.Up?90.:TurnFrom+FMath::FindDeltaAngleDegrees(TurnFrom,90.)*Align;
    else
    {
        const double Want=Crew.Kit.Busy()?90.:Crew.Operating() || Crew.Reading()?0.:Head;
        const double Err=FMath::UnwindDegrees(Want-Stance);
        const double Freedom=Crew.Walk>5. || Crew.Operating() || Crew.Reading() || Crew.Kit.Busy()?0.:39.;
        Stance+=FMath::Clamp(Err-FMath::Clamp(Err,-Freedom,Freedom),-147.*Dt,147.*Dt);
    }
    const FQuat Q=FRotator(0.,Stance,0.).Quaternion();
    const FVector Across=Q.GetAxisY(),Ahead=Q.GetAxisX();
    const FVector Root(Crew.X,Crew.Y,16.5);
    const auto Flat=FRotator(0.,Head,0.).Vector();
    const double Bob=Climbing?0.:W.Pace*FMath::Sin(W.Stride);
    const auto Carry=FRotator(0.,Head,0.).Vector()*(9.+9.*Bow+6.*Crouch)*(1.-Helm);
    FVector Eye=Root+Carry+FVector(5.*Read,0.,159.-51.*Crouch+Bob-.8*Bow);
    FVector Hip=Root+Ahead*(12.1*Helm-11.*Crouch)+FVector(0,0,91.35-45.*Crouch+.48*Bob);
    Eye+=FVector(15.,0.,-9.)*LeanIn;
    Hip+=Ahead*(16.*LeanIn);
    const auto Handling=Crew.Kit.Action();
    const double Fit=Crew.Kit.Busy()?Crew.Kit.Phase(0.,.68)*(1.-Crew.Kit.Phase(10.11,10.80)):0.;
    if(Fit>0.)
    {
        const FVector Spine(Crew.X,Crew.Y,Handling.Waist.Z);
        Eye=FMath::Lerp(Eye,Spine+FRotator(-Handling.Bend,90.,0.).RotateVector(FVector(15.8,0.,73.7)),Fit);
        Hip=FMath::Lerp(Hip,Spine,Fit);
    }
    if(Climbing)
    {
        Eye=FVector(Crew.X,R.EyeY,R.EyeZ)+Flat*(Bow*3.1);
        Hip=FVector(Crew.X,R.HipY,R.HipZ);
    }
    const double Rock=Climbing?R.Load:1.;
    const auto Boat=[&](FVector Point){return FMath::Lerp(Sea.TransformPosition(Point),Craft.TransformPosition(Point),Rock);};
    const auto Horizon=FQuat::Slerp(Sea.GetRotation(),Craft.GetRotation(),Rock);
    const bool Floating=Climbing && Crew.Up && Crew.OpenWater && Align<1.;
    if(Floating)Hip=FMath::Lerp(Sea.InverseTransformPosition(FreeHip.GetLocation()),Hip,Align);
    W.Eye=Boat(Eye);
    if(Climbing && Align<1.)W.Eye=FMath::Lerp(RestEye,W.Eye,Align);
    W.Eye.Z+=.18*FMath::Sin(1.41*W.Clock);
    W.Height=W.Eye.Z-W.Ground;
    const double Angle=FMath::DegreesToRadians(Head);
    const double Roll=-FMath::RadiansToDegrees(Crew.Hull.Roll)*.57*Rock;
    const double Pitch=FMath::RadiansToDegrees(Crew.Hull.Pitch)*.52*Rock;
    W.View=W.Aim;W.View.Roll+=W.Lean+Roll*FMath::Cos(Angle)-Pitch*FMath::Sin(Angle);
    W.View.Pitch+=(Pitch*FMath::Cos(Angle)+Roll*FMath::Sin(Angle))*FMath::Cos(FMath::DegreesToRadians(W.View.Pitch));
    if(!Climbing)Tread(Dt,Stance);
    else {DeckGait.Place(-52.,-30.,90.);PrevDeck=FVector(-52.,-30.,16.5);}
    FVector Ankle[2];FQuat Shoes[2];
    for(int32 I=0;I<2;++I)
    {
        const double Side=I?1.:-1.;auto& Foot=W.Feet[I];const auto& DeckSole=DeckGait.Soles[I];
        const auto Sole=R.Foot[I];
        const FVector ShoeAt=Climbing?FVector(-52.-10.1*Side,Sole.Y,Sole.Z):FVector(DeckSole.X,DeckSole.Y,DeckSole.Z);
        bool Moving=Climbing?Sole.Moving:DeckSole.Moving;
        // A planted foot on the bottom stays in the sand frame. Once it
        // leaves that bed it takes a live rung, rather than a static rest.
        const double Weight=Climbing?(Crew.OpenWater?FBoard::Ease(-114.,-49.,Sole.Z):FBoard::Ease(0.,26.,Sole.Z-Crew.Sand)):1.;
        FVector At=FMath::Lerp(Sea.TransformPosition(ShoeAt),Craft.TransformPosition(ShoeAt),Weight);
        Shoes[I]=FQuat::Slerp(Sea.GetRotation(),Craft.GetRotation(),Weight)*FRotator(0.,DeckSole.Yaw,0.).Quaternion();
        if(Floating)
        {
            // Both knees are free. Blend the ankle centres along with the
            // hips before rotating the shoes, rather than pinning a heel
            // to an imaginary seabed while the other leg straightens.
            const auto Axis=FVector(0,0,10.);
            const auto Centre=FMath::Lerp(FreeShoe[I].TransformPosition(Axis),At+Shoes[I].RotateVector(Axis),Align);
            Shoes[I]=FQuat::Slerp(FreeShoe[I].GetRotation(),Shoes[I],Align);
            At=Centre-Shoes[I].RotateVector(Axis);
        }
        else if(Climbing && !Crew.Up && Align<1.)
        {
            const auto PivotStep=FromDeck.TurnToRail(I,Crew.Age/.74);
            At=Craft.TransformPosition(FVector(PivotStep.X,PivotStep.Y,PivotStep.Z));
            Shoes[I]=Craft.GetRotation()*FRotator(0.,PivotStep.Yaw,0.).Quaternion();
            Moving=PivotStep.Moving;
        }
        else if(Climbing && Align<1.)
        {
            const double Phase=FBoard::Ease(.35*I,.35*I+.39,Crew.Age);
            At=FMath::Lerp(FirstSole[I],At,Phase);At.Z+=4.*FMath::Sin(PI*Phase);
            Shoes[I]=FQuat::Slerp(FRotator(0.,FirstYaw[I],0.).Quaternion(),Shoes[I],Phase);
        }
        LocalSole[I]=Craft.InverseTransformPosition(At);
        Ankle[I]=Horizon.UnrotateVector(At+Shoes[I].GetAxisZ()*10.-Boat(FVector::ZeroVector));
        const auto Diff=Ankle[I]-(Hip+Across*Side*10.1);
        Hip.Z+=FMath::Min(0.,Diff.Z+FMath::Sqrt(FMath::Max(0.,82.74*82.74-Diff.SizeSquared2D())));
        Foot.Down=At;Foot.Yaw=Shoes[I].Rotator().Yaw;Foot.Swing=Moving?1.f:0.f;
        Foot.Clearance=Foot.Lift=Climbing?0.f:FMath::Max(0.,DeckSole.Z-16.5);
        Foot.Seated=0;Foot.Surface=At.Z-Foot.Lift;Foot.Soft=false;Foot.Moving=false;Foot.Placed=true;
        W.Banks[I]->SetVisibility(false);
    }
    const double PitchForward=Climbing?FBoard::Lean(Crew.Tread):FMath::Lerp(2.+25.*Crouch+24.*LeanIn+16.*Unfasten,Handling.Bend,Fit);
    FQuat Torso=Horizon*Q*FRotator(-PitchForward,0.,0.).Quaternion();
    if(Floating)Torso=FQuat::Slerp(FreeHip.GetRotation(),Torso,Align);
    const FVector Waist=Boat(Hip);
    const auto Lower=Floating?FQuat::Slerp(FreeHip.GetRotation(),Horizon*Q,Align):Horizon*Q;
    W.Body[6]->SetWorldLocationAndRotation(Waist,Lower);
    W.Body[7]->SetWorldLocationAndRotation(Waist,Torso);
    if(T.Belt)T.Waist->SetWorldTransform(W.Body[6]->GetComponentTransform());
    for(int32 I=0;I<2;++I)
    {
        const double Side=I?1.:-1.;const FVector Socket=Hip+Across*Side*10.1;
        // The leg must pass outside the next stair, even when the sole is
        // clear. Open the knee on the way up; unwind over the rubber cap.
        const double OpenKnee=Climbing?FBoard::Splay(Crew.Tread):FMath::Atan(.08+.39*Crouch);
        const auto Knee=AtJoint(Ankle[I],Socket,Ahead*FMath::Cos(OpenKnee)+Across*(Side*FMath::Sin(OpenKnee)),39.,44.);
        // While transferring onto the treads, keep exciting the same page.
        // Once both feet have cleared the surface the rings decay in place.
        W.UpdateWaterContact(I,Dt,Boat(Ankle[I]),Boat(Knee),Boat(Socket));
        const auto Shin=Horizon*FRotationMatrix::MakeFromZY(Knee-Ankle[I],Across).ToQuat();
        const auto Thigh=Horizon*FRotationMatrix::MakeFromZY(Socket-Knee,Across).ToQuat();
        W.Feet[I].Span=FVector::Distance(Socket,Ankle[I]);
        W.Body[I*3]->SetWorldLocationAndRotation(W.Feet[I].Down,Shoes[I]);
        W.Body[I*3+1]->SetWorldLocationAndRotation(Boat(Knee)-Shin.GetAxisZ()*49.,Shin);
        W.Body[I*3+2]->SetWorldLocationAndRotation(Boat(Socket)-Thigh.GetAxisZ()*93.,Thigh);
        const auto Shoulder=Waist+Torso.RotateVector(FVector(.4,Side*19.67,48.1));
        W.Body[8+I]->SetWorldLocationAndRotation(Shoulder,Horizon*Q*FRotator(7.+21.*Crouch-5.*Bob*Side,0.,-Side*7.).Quaternion());
        const auto Scale=FVector(1.,Side,1.);
        if(Crew.Kit.Busy())FittingArm(I,Shoulder,Craft);
        else if(Climbing && Crew.Tread<=5.31 && (!Crew.Up || Crew.Age>.32))
        {
            // Lead with the left. The other hand takes the strain while the
            // first is already coming off. Descending reverses those beats.
            const double Transfer=Crew.Up && Crew.Age<.74?(Crew.Age-.74)/FBoard::Period:Crew.Tread;
            const double Close=Crew.OpenWater?1.64+.27*I:.025+.40*I+1.33*FBoard::Ease(76.,89.,-Crew.Sand);
            const double Leave=4.01+.23*I;
            const double Reach=FBoard::Ease(-.81+.29*I,Close,Transfer)*(1.-FBoard::Ease(Leave,5.02+.29*I,Transfer));
            const auto Seat=FTransform(FRotator(-6.,I?0.:-180.,I?180.:-180.),FVector(I?-82.164726:-21.835274,I?-106.:-107.,99.263235),Scale)*Craft;
            const bool Closed=Transfer>=Close && Transfer<=Leave && FVector::Distance(Shoulder,Seat.GetLocation())<59.65;
            Uncurl[I]=.83-.59*FBoard::Ease(.68,1.,Reach);
            const FVector Peel=Craft.TransformVector(FVector(-1.3*Side,-7.,13.));
            const FVector Rest=Shoulder+Horizon.RotateVector(FVector(-7.*Side,19.,-35.));
            const FVector Path=FMath::Lerp(Rest,Seat.GetLocation(),Reach)+Peel*(4.*Reach*(1.-Reach));
            const auto Wrist=Closed?Seat.GetLocation():Shoulder+(Path-Shoulder).GetClampedToMaxSize(59.3);
            const auto Hand=Closed?Seat.GetRotation():FQuat::Slerp(Horizon*FRotator(-43.,90.,64.*Side).Quaternion(),Seat.GetRotation(),Reach);
            // The outside of the elbow follows the rail, not the wrist
            // twist. A pole tied to the palm flips across the eye while
            // the fingers roll onto the grip.
            const FVector Outboard=Horizon.RotateVector(FVector(-.91*Side,-.31,-.62));
            Sleeve(I,Closed?Rail[I]:T.Arms[I].Palm,Shoulder,FTransform(Hand,Wrist,Scale),Outboard,Hand.GetAxisY());
            if(Closed)RailGap=FMath::Max(RailGap,FVector::Dist(Seat.GetLocation(),Rail[I]->GetComponentLocation()));
        }
        else if(Helm>0. && I==1)
        {
            const auto WheelSeat=FTransform(FRotator(-4.42253,-117.817602,114.622492),FVector(-2.131009,21.600044,7.855333))*Wheel->GetComponentTransform();
            const FVector Rest=Shoulder+Horizon.RotateVector(FVector(16.,5.,-38.));
            const FVector Wrist=FMath::Lerp(Rest,WheelSeat.GetLocation(),Helm);
            const auto Hand=FQuat::Slerp(Horizon*FRotator(-39.,0.,-87.).Quaternion(),WheelSeat.GetRotation(),Helm);
            Sleeve(I,Helm>.997?HelmHand:T.Arms[I].Palm,Shoulder,FTransform(Hand,Wrist),Horizon.RotateVector(FVector(0.,1.,.04-.008*34.*Crew.Hull.Wheel)),Hand.GetAxisY());
        }
        else if(Read>.01)
        {
            // Follow the middle pad through the same hinge used by the skin
            // shader. The fingers hook under the tab, then give as it trips.
            const double Catch=Crew.Catch(I);
            const double GripTime=Crew.CaseTime-.21*I;
            const double Tension=FBoard::Ease(.55,.78,GripTime)*(1.-FBoard::Ease(.82,1.08,GripTime));
            const double Release=FBoard::Ease(.61,.97,GripTime)*(1.-FBoard::Ease(1.02,1.18,GripTime));
            Uncurl[I]=.65+.19*FBoard::Ease(.13,.5,GripTime)*(1.-FBoard::Ease(.91,1.14,GripTime))-.51*Tension+.065*Release;
            const double Bend=1.18*Uncurl[I];
            const FVector Pad(1.+6.53312*FMath::Cos(Bend)+.67777*FMath::Sin(Bend),-1.15906,
                10.8+6.53312*FMath::Sin(Bend)-.67777*FMath::Cos(Bend));
            const auto Tab=Tongues[I]->GetComponentTransform();
            const auto Hook=Tab.TransformPosition(FVector(-1.68,0.,7.82));
            const auto Thumb=Craft.GetRotation()*FQuat(FVector::RightVector,FMath::DegreesToRadians(-13.+2.*Catch-4.*Tension))*FQuat(FVector::ForwardVector,PI);
            const auto SeatTab=Hook-Thumb.RotateVector(Pad*Scale);
            const double Pull=FBoard::Ease(.19+.11*I,.58+.16*I,Crew.CaseTime)*(1.-FBoard::Ease(.93+.21*I,1.21+.21*I,Crew.CaseTime));
            const double Take=FBoard::Ease(1.61,1.99,Crew.CaseTime)*(1.-I);
            const auto Portal=Dial->GetComponentTransform();
            const FVector Edge=Portal.TransformPosition(FVector(1.,-7.9,.7));
            const FVector Brace=I?Boat(FVector(159.,-17.5,40.)):Lid->GetComponentTransform().TransformPosition(FVector(-36.4,-14.5,2.4));
            auto Target=FMath::Lerp(Brace,Edge,Take);
            const FVector Tucked=Shoulder+Horizon.RotateVector(FVector(15.,Side*1.6,-40.));
            Target=FMath::Lerp(Tucked,Target,FBoard::Ease(.74,1.15,Crew.CaseTime));
            const auto Aim=Target-Shoulder;
            const auto Dir=Aim.GetSafeNormal();
            const auto At=Shoulder+Dir*FMath::Clamp(Aim.Size()-13.5,19.,57.);
            const auto Hand=FRotationMatrix::MakeFromZX(Dir,-Horizon.GetAxisZ()+Horizon.GetAxisX()*.26).ToQuat();
            // Reach into the retainer with an open hand. Curl fingers under
            // the plate only after its lower edge is free of the case.
            const double Curl=I?0.:FBoard::Ease(2.41,2.69,Crew.CaseTime);
            const auto Seat=DialSeat();
            const auto Desired=FMath::Lerp(FMath::Lerp(At,SeatTab,Pull),Seat.GetLocation(),Curl);
            const auto Wrist=Shoulder+(Desired-Shoulder).GetClampedToMaxSize(59.3);
            const auto RollIntoGrip=FQuat::Slerp(FQuat::Slerp(Hand,Thumb,Pull),Seat.GetRotation(),Curl);
            const auto Outward=-Horizon.GetAxisZ()+Horizon.GetAxisY()*Side*.83;
            const auto Pole=FMath::Lerp(Outward,-RollIntoGrip.GetAxisZ(),Curl);
            Sleeve(I,Curl>.999?Cradle:T.Arms[I].Palm,Shoulder,FTransform(RollIntoGrip,Wrist,Scale),Pole,RollIntoGrip.GetAxisY());
            if(Pull>0.)CatchGap[I]=FVector::Dist(T.Arms[I].Palm->GetComponentTransform().TransformPosition(Pad),
                Tab.TransformPosition(FVector(-1.55,0.,7.82)));
        }
    }
    W.UpdateWake(Dt);
}
