#include "Skiff.h"
#include "BeachWalker.h"
#include "Spur.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Math/RotationMatrix.h"

namespace
{
    using FOutfit=Lemuria::FOutfit;
    FVector Vector(FOutfit::FPoint P){return FVector(P.X,P.Y,P.Z);}
    FTransform Plate(const FOutfit& Kit)
    {
        // Clear the forks before the mask turns. Slip the band over the
        // crown on the long axis, then pull the seal down over the eyes.
        const double Height=78.+36.*Kit.Phase(.78,1.26)+62.5*Kit.Phase(1.70,2.43)-19.3*Kit.Phase(3.47,3.95);
        const double Reach=38.7-17.4*Kit.Phase(1.70,2.43)-17.*Kit.Phase(3.08,3.47);
        const auto Turn=FQuat(FVector(0,1,1).GetSafeNormal(),PI*Kit.Phase(2.43,3.08));
        return FTransform(Turn*FRotator(90.,-90.,0.).Quaternion(),FVector(-80.2,Reach,Height));
    }
}

void FSkiff::RackPose(const FTransform& Craft)
{
    const auto& K=Crew.Kit;
    if(K.Time<8.93)
    {
        if(!SocketShift.IsZero())
        {
            SocketShift=FVector::ZeroVector;
            HoseSkin->SetVectorParameterValue(TEXT("SocketShift"),FLinearColor::Black);
        }
        Demand->SetOwnerNoSee(false);
    }
    if(K.Worn() && !K.Busy())return;
    const auto P=Vector(K.Action().Pickup);
    Bottle->SetWorldTransform(FTransform(P+FVector(80.2,-59.1,0.))*Craft);
    // Roll through 257 degrees, not the short arc through the cylinder.
    // Once the forearm clears the hose, turn about the line to the bite.
    const double Roll=FMath::Lerp(103.,360.,K.Phase(7.49,8.40));
    const auto Settle=FQuat(FVector(5.8,53.5,2.2).GetSafeNormal(),FMath::DegreesToRadians(-43.*K.Phase(10.03,10.64)));
    Demand->SetWorldTransform(FTransform(Settle*FRotator(0.,0.,Roll).Quaternion(),P+FVector(-5.8,-11.5,91.7))*Craft);
    Mask->SetWorldTransform(Plate(K)*Craft);
    Mask->SetHiddenInGame(K.Time>=3.95);
}

void FSkiff::OutfitPose()
{
    const auto& K=Crew.Kit;
    if(K.Time<3.95)return;
    // Only the wearer's near eye is inside the skirt. The mask is the same
    // component all the way back to its cradle, not a second HUD image.
    if(MaskLift>0.)WornMask();
    else {Mask->SetWorldLocationAndRotation(W.Eye,W.View.Quaternion());Mask->SetHiddenInGame(true);}
    if(K.Time<8.93)return;
    // At bite distance the opaque purge face is closer than the player's
    // near plane. Keep its world pose and shadows, not a floating disc.
    Demand->SetOwnerNoSee(true);
    const auto Waist=W.Body[7]->GetComponentTransform();
    const auto Back=FTransform(FRotator(0.,-90.,0.).Quaternion(),FVector(-26.7,0.,-29.))*Waist;
    // Interpolate the actual bottle centre, not the baked hull origin.
    const auto Craft=FrameAtSea();
    const auto Free=K.Phase(9.54,10.77);
    const auto Frame=FQuat::Slerp(Craft.GetRotation(),Back.GetRotation(),Free);
    const auto Axis=FMath::Lerp(Craft.TransformPosition(Vector(K.Action().Pickup)),Back.GetLocation(),Free);
    const auto Seat=FTransform(Frame,Axis);
    Bottle->SetWorldTransform(FTransform(FVector(80.2,-59.1,0.))*Seat);
    const FVector Bite(5.8,53.5,2.2);
    const auto Settle=FQuat(Bite.GetSafeNormal(),FMath::DegreesToRadians(-43.*K.Phase(10.03,10.64)));
    const auto Swivel=Seat.TransformPosition(FVector(-5.8,-11.5,91.7));
    const auto Mouth=W.Eye+W.View.RotateVector(FVector(-.5,0.,-8.8));
    const auto Carry=Frame*Settle;
    const auto InletPoint=FMath::Lerp(Swivel,Mouth-Carry.RotateVector(Bite),K.Phase(9.06,9.54));
    Demand->SetWorldTransform(FTransform(Carry,InletPoint));
    SocketShift=Swivel-InletPoint;
    HoseSkin->SetVectorParameterValue(TEXT("Swivel"),FLinearColor(FVector3f(InletPoint)));
    HoseSkin->SetVectorParameterValue(TEXT("SocketShift"),FLinearColor(FVector3f(SocketShift)));
}

void FSkiff::FittingArm(int32 Id,const FVector& Shoulder,const FTransform& Craft)
{
    const auto& K=Crew.Kit;
    const auto Pose=K.Action();
    const double Side=Id?1.:-1.;
    const FVector Origin=Craft.InverseTransformPosition(Shoulder);
    const FVector Rest=Origin+FVector(-Side*5.,17.,-38.);
    const FVector Outside(-Side*1.1,-.28,-.38);
    auto* Skin=T.Arms[Id].Palm;
    FVector Wrist=Rest,Pole=Outside;
    FVector Ear=FVector::ZeroVector;
    auto Q=FRotator(-42.,90.,Side*77.).Quaternion();
    Uncurl[Id]=.74;
    // Approach the cheek pieces rather than grasping the glass. Slide to
    // the opposite buckle as the band rotates over the crown.
    if(K.Time<4.64)
    {
        const double Hold=K.Phase(.19+.08*Id,.71+.055*Id)*(1.-K.Phase(3.97,4.62));
        auto Frame=Plate(K);
        if(K.Time>=3.95)Frame=FTransform(FRotator(0.,90.,0.),Craft.InverseTransformPosition(W.Eye));
        const double Flip=K.Phase(2.43,3.08);
        // Take the rubber side barrels, not a point beside the glass. As
        // they exchange sides, the first thumb rolls onto the bridge while
        // the second hand is still loaded. Then reverse the roles.
        const double RollOn=Id?FBoard::Ease(.33,.67,Flip):FBoard::Ease(.06,.30,Flip);
        const double Across=Id?0.:FBoard::Ease(.70,.94,Flip);
        const double Change=4.*(RollOn*(1.-RollOn)+Across*(1.-Across));
        const FVector Start(.3,-7.3*Side,.4),End(.3,7.3*Side,.4),Bridge(-6.3,8.3,.8);
        const auto GripPoint=Id?FMath::Lerp(Start,End,RollOn):FMath::Lerp(FMath::Lerp(Start,Bridge,RollOn),End,Across);
        Ear=Frame.TransformPosition(Id?(RollOn>.5?End:Start):(Across>.5?End:RollOn>.5?Bridge:Start));
        const auto Edge=Frame.TransformPosition(GripPoint)+FVector(-Side*8.,0.,1.4)*Change;
        const auto Along=(Edge-Origin).GetSafeNormal();
        const auto Thumb=FRotationMatrix::MakeFromZX(Along,FVector(Side,0.,0.)).ToQuat();
        const auto Target=Edge-Thumb.RotateVector(FVector(3.4,0.,7.7));
        Wrist=FMath::Lerp(Rest,Target,Hold);
        Q=FQuat::Slerp(Q,Thumb,Hold);
        Uncurl[Id]=.85-.73*K.Phase(.55,.75)*(1.-K.Phase(3.93,4.14))*(1.-Change);
        if(Hold>.999 && Change<.001)Skin=TabGrip[Id];
    }
    else if(Id==1)
    {
        const double TakeHandle=K.Phase(4.64,5.08);
        const FQuat Carry=FQuat(FVector::ForwardVector,FMath::DegreesToRadians(Pose.Turn))*FRotator(-90.,90.,0.).Quaternion();
        const auto At=Vector(Pose.Pickup)+FVector(0.,-7.,103.)-Carry.RotateVector(FVector(3.4,0.,7.7));
        Q=FQuat::Slerp(Q,Carry,TakeHandle);Pole=FMath::Lerp(Outside,Vector(Pose.Pole),TakeHandle);
        Wrist=FMath::Lerp(Rest,At,TakeHandle);
        Uncurl[Id]=.77-.69*K.Phase(4.91,5.08);
        if(K.Time>=5.08 && K.Time<=9.06)Skin=BottleGrip;
        if(K.Time>9.06)
        {
            struct FRelease {FVector At,Pole;};
            static const FRelease Withdraw[]={
                {{-73.5,-18.858136,180.08564},{-.73,.17,.66}},{{-75.,-16.4,183.},{-.8,.24,.68}},
                {{-79.8,-12.1,183.2},{-.84,.4,.45}},{{-85.,-6.9,180.1},{-1.,.46,.18}},
                {{-89.5,2.1,176.9},{-1.,.15,-.1}},{{-91.5,14.1,173.},{-1.,-.36,-.4}},
                {{-92.5,25.6,160.6},{-1.,-.65,-.66}},{{-94.5,27.1,144.6},{-1.,-.75,-1.}},
                {{-94.,25.1,128.6},{-.54,-1.,-1.}}};
            const double Progress=8.*K.Phase(9.06,10.03);
            const int32 Slot=FMath::Min(7,int32(Progress));
            Wrist=FMath::Lerp(Withdraw[Slot].At,Withdraw[Slot+1].At,Progress-Slot);
            Pole=FMath::Lerp(Withdraw[Slot].Pole,Withdraw[Slot+1].Pole,Progress-Slot);
            const double Drop=K.Phase(10.03,10.71);
            Wrist=FMath::Lerp(Wrist,Rest,Drop);Pole=FMath::Lerp(Pole,Outside,Drop);
            Q=FQuat::Slerp(Carry,FRotator(-42.,90.,77.).Quaternion(),K.Phase(9.17,10.15));
            Uncurl[Id]=.08+.69*K.Phase(9.06,9.23);
        }
    }
    if(Skin!=BottleGrip)Wrist=Origin+(Wrist-Origin).GetClampedToMaxSize(59.3);
    Sleeve(Id,Skin,Shoulder,FTransform(Q,Wrist,FVector(1.,Side,1.))*Craft,Craft.TransformVector(Pole),Craft.TransformVector(Q.GetAxisY()));
    if(K.Time<3.95)
    {
        const auto Pad=Skin->GetComponentTransform().TransformPosition(FVector(3.4,0.,7.7));
        BuckleGap[Id]=FVector::Dist(Pad,Craft.TransformPosition(Ear));
    }
}

void FSkiff::RecordKit(FString& Rows,int32 Frame) const
{
    Rows+=FString::Printf(TEXT("%d,%.7f,%d,%d,%d,%.7f,%.7f"),Frame,Crew.Kit.Time,int(Crew.Kit.Worn()),
        int(!BottleGrip->bHiddenInGame),int(Crew.Operating()),ArmSpan,HeadGap);
    const auto Craft=FrameAtSea();
    for(auto* Component:{Bottle,Demand,Mask,BottleGrip})
    {
        const auto Pose=Component->GetComponentTransform();
        const auto Put=[&Rows](const FVector& V){Rows+=FString::Printf(TEXT(",%.7f,%.7f,%.7f"),V.X,V.Y,V.Z);};
        Put(Craft.InverseTransformPosition(Pose.GetLocation()));
        for(const auto A:{EAxis::X,EAxis::Y,EAxis::Z})Put(Craft.InverseTransformVector(Pose.GetScaledAxis(A)));
    }
    const auto At=Craft.InverseTransformVector(SocketShift);
    Rows+=FString::Printf(TEXT(",%d,%.7f,%.7f,%.7f,%.7f,%.7f\n"),int(!Demand->bOwnerNoSee),At.X,At.Y,At.Z,BuckleGap[0],BuckleGap[1]);
}
