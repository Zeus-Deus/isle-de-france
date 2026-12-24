#include "Skiff.h"
#include "BeachWalker.h"
#include "Fieldwork.h"
#include "Downwind.h"
#include "Spur.h"
#include "ShoreSound.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Math/RotationMatrix.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RHITypes.h"

namespace
{
    using FWash=Lemuria::FWheelwash;
    struct FShipUpload
    {
        FUpdateTextureRegion2D Box{0,0,0,0,FWash::N,FWash::N};
        FColor Texel[FWash::Cells];
    };
}

bool FSkiff::Plant()
{
    const FString Root=FPaths::ProjectContentDir()/TEXT("Field");
    if(!W.Water || !W.BodyLoaded || !FFileHelper::LoadFileToArray(Bottom,*(Root/TEXT("Slip.hgt"))) ||
       !FFileHelper::LoadFileToArray(Surface,*(Root/TEXT("Cap.hgt"))) || !Chart.Bind(Bottom.GetData(),Bottom.Num()) ||
       !Wave.Bind(Surface.GetData(),Surface.Num()) || !FFileHelper::LoadFileToArray(Inlet,*(Root/TEXT("Rocks.hgt"))) ||
       !Chart.BindRocks(Inlet.GetData(),Inlet.Num()))return false;
    TArray<FColor> Flat;Flat.Init(FColor(128,128,128,0),FWash::Cells);
    Image=UTexture2D::CreateTransient(FWash::N,FWash::N,PF_B8G8R8A8,NAME_None,
        MakeArrayView(reinterpret_cast<const uint8*>(Flat.GetData()),int64(Flat.Num())*sizeof(FColor)));
    if(!Image.IsValid())return false;
    Image->SRGB=false;Image->NeverStream=true;Image->Filter=TF_Bilinear;
    Image->AddressX=Image->AddressY=TA_Clamp;Image->UpdateResource();
    W.Water->SetTextureParameterValue(TEXT("VesselSea"),Image.Get());
    // Marks the way aboard from the water. Nothing depends on it.
    Buoy=T.Piece(TEXT("SM_LadderRing"));if(Buoy)Buoy->SetHiddenInGame(false);
    Shell=T.Piece(TEXT("SM_Launch"));Rack=T.Piece(TEXT("SM_LaunchRack"));
    Bottle=T.Piece(TEXT("SM_LaunchBottle"));Demand=T.Piece(TEXT("SM_LaunchReg"));Mask=T.Piece(TEXT("SM_LaunchMask"));
    BottleGrip=T.Piece(TEXT("SM_BrakeHand"));if(!BottleGrip)return false;
    for(auto& Hand:TabGrip){Hand=T.Piece(TEXT("SM_BrakeHand"));if(!Hand)return false;}
    auto* Hose=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/LeMorne/Materials/M_Demand.M_Demand"));
    if(!Hose || !Demand)return false;
    HoseSkin=Demand->CreateDynamicMaterialInstance(0,Hose);if(!HoseSkin)return false;
    Demand->SetBoundsScale(2.f);
    Lift=T.Piece(TEXT("SM_LaunchLift"));Motor=T.Piece(TEXT("SM_LaunchLagoonGear"));Prop=T.Piece(TEXT("SM_LaunchScrew"));
    Wheel=T.Piece(TEXT("SM_LaunchWheel"));Throttle=T.Piece(TEXT("SM_LaunchThrottle"));Compass=T.Piece(TEXT("SM_LaunchCompass"));
    for(int32 I=0;I<3;++I)Dials[I]=T.Piece(FString::Printf(TEXT("SM_LaunchNeedle%d"),I));
    Board=T.Piece(TEXT("SM_RunningBoard"));Arrow=T.Piece(TEXT("SM_Telltale"));Slate=T.Piece(TEXT("SM_LegCard"));
    Box=T.Piece(TEXT("SM_CaseBody"));Lid=T.Piece(TEXT("SM_CaseLid"));
    Camera=T.Piece(TEXT("SM_RecoveredCamera"));Dial=T.Piece(TEXT("SM_CaseDisk"));
    for(int32 I=0;I<2;++I){Tongues[I]=T.Piece(TEXT("SM_CaseTongue"));Rail[I]=T.Piece(TEXT("SM_RailHand"));}
    HelmHand=T.Piece(TEXT("SM_HelmHand"));
    Cradle=T.Piece(TEXT("SM_DialHand"));
    Spent=T.Piece(TEXT("SM_SailSpent"));Cords=T.Piece(TEXT("SM_SailCords"));
    if(!HelmHand || !Rail[0] || !Rail[1] || !Cradle || !Spent || !Cords || !PrepareSwim())return false;
    if(!PrepareReef() || !PrepareCourt())return false;
    for(auto* Component:{Shell,Rack,Bottle,Demand,Mask,Lift,Motor,Prop,Wheel,Throttle,Compass,Dials[0],Dials[1],Dials[2],
                         Board,Arrow,Slate,Box,Lid,Camera,Dial,Tongues[0],Tongues[1]})
    {
        if(!Component)return false;
        Component->SetHiddenInGame(false);
    }
    Reset();
    UE_LOG(LogTemp,Display,TEXT("LEMURIA crew launch %.3f m at port, %.3f skeg clearance"),Crew.PortDepth(Chart),Crew.Pass.Clearance(Crew.Hull,Chart));
    return true;
}

void FSkiff::Reset()
{
    Court=Lemuria::FRefuge();OnStair=false;MaskLift=DryStep=0.;HandleGap=-1.;SetWorks(false);
    DryGardenLogic.Restore(W.Field?W.Field->StoryState().GardenState():Lemuria::EDryGardenState::Closed);
    Shelf.Branch.LowWater=DryGardenLogic.LowWater();
    GardenWet=DryGardenLogic.Flow();GardenCrust=DryGardenLogic.State()==Lemuria::EDryGardenState::Salted?1.:0.;
    GardenVisibility(false);
    ResetIntake();
    Receiver={};ResponseFrame=-1;
    if(W.Sound)W.Sound->EndResponse();
    Swimmer=Lemuria::FSwimmer();Aquatic=WaterAudio=0.;Rising.Stop();W.Shift=FVector::ZeroVector;WaterLens(false);Visor(9.);
    ToRail=ToReef=ToLadder=false;AirLeft=1.;LookTime=0.;Fins(false);StandShadow();DiveOff();
    Crew=FDriver();ToBoat=InPreview=Released=WasAboard=Sent=false;SeaCheck=DeckFoot=0;
    OffHold=Roof=Grip=Pencil=Film=Card=Telltale=Turn=TrailPeak=Lifting=0.;PreviousYaw=Crew.Hull.Yaw;Wash.Reset();
    Stance=90.;CastOff=0.;Uploaded=0;
    for(auto* Cloth:{Spent,Cords})Cloth->SetWorldLocationAndRotation(FVector(3860.,612.,30.),FRotator(0.,90.,0.));
    Spent->SetHiddenInGame(true);Cords->SetHiddenInGame(true);
    DeckGait=Lemuria::FFooting();
    DeckGait.Place(-52.,-30.,90.);
    W.Water->SetVectorParameterValue(TEXT("VesselOrigin"),FLinearColor::Black);
    HideGrips();Mechanism();
}
void FSkiff::Suspend(){Cancel();Crew.Suspend();Swimmer.Rest();CheckDepth(false);}
void FSkiff::Cancel()
{
    ToBoat=ToRail=ToReef=false;ToLadder=FarSide=false;LookTime=0.;Crew.Cancel();Court.Cancel();DryGardenLogic.Abort();
    if(W.Field)Knock.Cancel(W.Field->StoryState().Shift.Ledger);
    WardDesk.Cancel();CancelCopy();SpareCarry.Cancel();
}
bool FSkiff::Readable() const {return !On() && !Swimming();}
void FSkiff::RehearseLanding(){Released=true;}

void FSkiff::Prewarm(int32 At)
{
    // Stream and rehearsal only. No action, position, journal or case change.
    SeaCheck=At>=122 && At<SettleAt-2?At-121:0;
    if(At==122)UE_LOG(LogTemp,Display,TEXT("LEMURIA off-clock port and helm"));
    if(At==SettleAt-2)
    {
        WaterLens(false);Visor(9.);
        InPreview=false;HideGrips();DiveOff();Spent->SetHiddenInGame(!Released);Cords->SetHiddenInGame(!Released);
    }
}
FTransform FSkiff::Waterline() const
{
    const auto& H=Crew.Hull;
    return FTransform(FRotator(0,FMath::RadiansToDegrees(H.Yaw),0),FVector(100.*H.X,100.*H.Y,0.));
}
FTransform FSkiff::FrameAtSea() const
{
    const auto& H=Crew.Hull;
    return FTransform(FRotator(FMath::RadiansToDegrees(H.Pitch),FMath::RadiansToDegrees(H.Yaw),-FMath::RadiansToDegrees(H.Roll)),
                      FVector(100.*H.X,100.*H.Y,100.*H.Z));
}
bool FSkiff::Near() const
{
    if(On())return true;
    const auto To=W.GetActorLocation()-Waterline().GetLocation();
    return To.SizeSquared2D()<FMath::Square(2450.) && FMath::Abs(To.Z)<175.;
}
bool FSkiff::Allows(const FVector& Point) const
{
    // Port toe room is not the same as the outboard's swept volume.
    const auto P=Waterline().InverseTransformPosition(Point);
    if(P.X< -273. || P.X>405. || FMath::Abs(P.Y)>155.)return true;
    if(P.X< -199.)return FMath::Abs(P.Y)>52.;
    const double Width=121.-FMath::Square(FMath::Clamp((P.X-116.)/287.,0.,1.))*94.;
    return FMath::Abs(P.Y)>Width && !(P.Y<0. && FMath::Abs(P.X+52.)<58. && P.Y> -150.);
}
bool FSkiff::Floor(const FVector& Point,float& Z,FVector* Normal,bool* IsSand) const
{
    // The survey continues past the collision shell. Never use a sounding
    // to invent footing inland or to close a hole in a climbing surface.
    if(Point.Y> -340.)return false;
    const double X=Point.X*.01,Y=Point.Y*.01;
    const double Wet=Chart.Depth(X,Y);
    if(Wet<.08 || Wet>1.45)return false;
    Z=-100.*Wet;
    if(IsSand)*IsSand=Wet>=Chart.Sand(X,Y)-.005;
    if(Normal)*Normal=FVector(Chart.Depth(X+.19,Y)-Chart.Depth(X-.19,Y),Chart.Depth(X,Y+.19)-Chart.Depth(X,Y-.19),.38).GetSafeNormal();
    return true;
}
bool FSkiff::Faces(const FVector& Target,double Dot) const
{
    const auto To=FrameAtSea().TransformPosition(Target)-W.Eye;
    return W.Aim.Vector().Dot(To.GetSafeNormal())>Dot;
}
bool FSkiff::ClearDrop() const
{
    if(!Crew.ClearRail(Chart))return false;
    // The sonar sees sand. Reject the transfer if the fins would instead
    // meet a coral head. Check the swept port side, not just the skeg.
    const auto Sea=Waterline();
    for(double Y:{-160.,-201.,-243.})for(double X:{-78.,-52.,-26.})
    {
        const auto Point=Sea.TransformPosition(FVector(X,Y,0.))*.01;
        if(Garden.Depth(Chart,Point.X,Point.Y)<1.72)return false;
    }
    return true;
}
void FSkiff::ChangeTrim()
{
    FreeHip=W.Body[7]->GetComponentTransform();
    for(int32 I=0;I<2;++I)FreeShoe[I]=W.Body[3*I]->GetComponentTransform();
}
bool FSkiff::Plunge()
{
    const auto Sea=Waterline();
    const auto P=Sea.TransformPosition(FVector(-52.,Lemuria::FChannel::Pickup,0.))*.01;
    const double Level=Wave(P.X,P.Y,W.GetWorld()->GetTimeSeconds());
    if(!Swimmer.Enter(P.X,P.Y,Level+.01*Lemuria::FChannel::Eye,Garden.Depth(Chart,P.X,P.Y),Crew.Kit.Worn(),Level))return false;
    if(Swimmer.Equipped)Swimmer.Reserve=AirLeft;
    ChangeTrim();CastOff=.81;
    Swimmer.Time=1.;Aquatic=1.;Rising.Stop();W.Shift=FVector::ZeroVector;TrimYaw=Sea.Rotator().Yaw+90.;
    W.SetActorLocation(FVector(P.X,P.Y,Swimmer.Z-.48)*100.);
    W.Ground=Swimmer.Ground*100.;W.Pace=0.f;W.FlatVelocity=FVector::ZeroVector;
    if(W.Sound)W.Sound->Skiff(6);
    return true;
}
FString FSkiff::Use()
{
    if(Swimming() && Court.Inside)
    {
        const auto A=Lemuria::FWeir::Local(Swimmer.X,Swimmer.Y);
        if(Lemuria::FGlassRow::Here(A.X,A.Y,Swimmer.Z-Lemuria::FWeir::Level))return UseOven();
        if(Court.Standing() && Lemuria::FGardenPlan::Beyond(A.X,A.Y) && Shelf.Branch.Available)
        {
            if(Shelf.Branch.Street && A.X>103.68)return UseIntake();
            if(UseGarden())
            {
                CheckDepth(false);Swimmer.Rest();Court.Cancel();
                return {};
            }
            return UTF8_TO_TCHAR(DryGardenLogic.LastRefusal());
        }
        if(!CanWind() || !Court.Use(Swimmer,W.Aim.Yaw,W.Aim.Pitch))return TEXT("out_of_reach");
        CheckDepth(false);Swimmer.Rest();
        if(W.Sound)W.Sound->Seal(4);
        UE_LOG(LogTemp,Display,TEXT("LEMURIA drew return %d"),Court.Touch+1);
        return {};
    }
    const auto Here=Waterline().InverseTransformPosition(W.GetActorLocation());
    if(!On())
    {
        if(W.Field->AtRest() || (W.Crouch>.25f && !Rising.Busy()) || !Faces(FVector(-52.,-111.,65.),.45))return TEXT("out_of_reach");
        if(Swimming())
        {
            if(Swimmer.Wet || !ClearDrop() || !Crew.ComeAboard(Chart,Here.X,Here.Y,100.*(Swimmer.Z-Swimmer.Surface)))return TEXT("out_of_reach");
            if(Swimmer.Equipped)AirLeft=Swimmer.Reserve;
            ChangeTrim();CastOff=0.;
            Swimmer.Active=false;Swimmer.Rest();Fins(false);StandShadow();DiveOff();WaterLens(false);
        }
        else if(!Crew.Board(Here.X,Here.Y,Here.Z))return TEXT("out_of_reach");
        W.Field->StopSteering();W.Touring=false;OffHold=0.;
        Enter=W.Aim;RestEye=W.Eye;
        for(int32 I=0;I<2;++I)
        {
            FirstSole[I]=W.Feet[I].Down;FirstYaw[I]=W.Feet[I].Yaw;
        }
        Stance=90.;
        W.FlatVelocity=FVector::ZeroVector;PreviousYaw=Crew.Hull.Yaw;
        UE_LOG(LogTemp,Display,TEXT("LEMURIA on port rail %.3f"),Crew.Sand);
        return {};
    }
    if(Crew.Running())
    {
        Crew.Stop();UE_LOG(LogTemp,Display,TEXT("LEMURIA throttle cut"));return {};
    }
    if(Crew.State!=EState::Deck)return TEXT("under_load");
    if(Crew.Kit.Busy())return TEXT("under_load");
    if(Crew.Dressed() && Lead().Deck()==Lemuria::FLaunchLead::ENext::Rail)
        return Crew.Destination==EStop::Rail?FString():Follow(TEXT("rail"));
    if(Faces(FVector(-80.2,43.,86.),.48) && Crew.Dress())
    {
        Enter=W.Aim;UE_LOG(LogTemp,Display,TEXT("LEMURIA cylinder change %.2f"),Crew.Kit.Aim);return {};
    }
    if(Crew.Reading() || (Crew.AtCase() && Faces(FVector(174.5,-39.4,39.),.44)))
    {
        if(!Crew.ReadCase(W.Field->Log().Count()))return TEXT("busy");
        Enter=W.Aim;UE_LOG(LogTemp,Display,TEXT("LEMURIA case 26 phase %.2f"),Crew.CaseTarget);return {};
    }
    if(Faces(FVector(48.,29.,118.),.41) && Crew.Start())
    {
        Enter=W.Aim;UE_LOG(LogTemp,Display,TEXT("LEMURIA secured for passage"));return {};
    }
    if(Faces(FVector(-52.,-106.,86.),.48) && (Crew.Ashore(Chart) || (ClearDrop() && Crew.Leave(Chart))))
    {
        FromDeck=DeckGait;TurnFrom=Stance;
        Enter=W.Aim;RestEye=W.Eye;return {};
    }
    return TEXT("out_of_reach");
}
double FSkiff::LadderX() const {return Waterline().TransformPosition(FVector(-52.,-181.,0.)).X;}
Lemuria::FLaunchLead FSkiff::Lead() const
{
    using FRoute=Lemuria::FPassage;
    const auto& H=Crew.Hull;Lemuria::FLaunchLead L;
    L.Prints=W.Field->Log().Count();L.Charted=Crew.Bearing;L.DialSeen=Film>0.;L.Sent=Sent;
    L.AtCut=std::hypot(H.X-FRoute::CutX,H.Y-FRoute::CutY)<8.;
    L.AtBerth=std::hypot(H.X-FRoute::HomeX,H.Y-FRoute::HomeY)<5.;
    // A little inside the limits the swimmer is held to, who drops to port.
    using FReef=Lemuria::FCleaning;
    const auto Mark=Lemuria::FWeir::Berth(),From=Lemuria::FWeir::Local(H.X,H.Y);
    L.AtDive=std::hypot(H.X-Mark.X,H.Y-Mark.Y)<5.;
    L.InReach=(From.X> -45. && From.X<10. && std::abs(From.Y)<29.) || std::hypot(H.X-FReef::ReefX,H.Y-FReef::ReefY)<80.;
    L.Worn=Crew.Kit.Worn();
    return L;
}
FString FSkiff::Follow(const FString& Target)
{
    using ENext=Lemuria::FLaunchLead::ENext;
    const bool Back=Target==TEXT("shore");
    if(Swimming())
    {
        const bool Home=Back || Target==TEXT("rail") || Target==TEXT("boat");
        if(SpareCarry.Occupied())return TEXT("under_load");
        if(DryGardenLogic.Busy() || Knock.Busy() || WardDesk.Busy() || Copying())return TEXT("busy");
        if(!Home && Target!=TEXT("reef") && Target!=TEXT("inland"))return TEXT("unknown_target");
        if((Home || Target==TEXT("inland")) && !Swimmer.Equipped && Lead().AtBerth && !ClearDrop())
        {
            // At her mooring the ladder stands on the sand. Swim until there
            // is footing by it, and wade the rest.
            if(!Homing.Ready(Crew.Hull))Homing.Plan(Chart,Crew.Hull);
            Cancel();ToLadder=true;SwimLook=true;LastGaze=W.Aim;return {};
        }
        if(Home && !ClearDrop())return TEXT("shallow");
        if(Lemuria::FRefuge::Near(Swimmer) && Target!=TEXT("reef") &&
           (!Home || Court.Inside || Lemuria::FWeir::Local(Swimmer.X,Swimmer.Y).X> -14.))
        {
            if(Swimmer.Equipped && Court.Guide(Swimmer,Home,Shelf.Branch))
            {
                ToRail=ToReef=false;SwimLook=true;LastGaze=W.Aim;return {};
            }
            // In open water the ladder is still there: for the kit, or for air.
            const bool Open=!Court.Inside && Lemuria::FWeir::Local(Swimmer.X,Swimmer.Y).X< -14.;
            if(Target!=TEXT("inland") || !Open || !ClearDrop())return Swimmer.Equipped?TEXT("out_of_reach"):TEXT("no_kit");
            Cancel();ToRail=true;SwimLook=true;LastGaze=W.Aim;return {};
        }
        if(Target==TEXT("inland") && !Lead().InReach && ClearDrop())
        {
            Cancel();ToRail=true;SwimLook=true;LastGaze=W.Aim;return {};
        }
        if(!Home && FMath::Square(Swimmer.X-Lemuria::FCleaning::ReefX)+FMath::Square(Swimmer.Y-Lemuria::FCleaning::ReefY)>FMath::Square(85.))return TEXT("out_of_reach");
        Cancel();ToRail=Home;ToReef=!Home;SwimLook=true;LastGaze=W.Aim;return {};
    }
    if(!On())
    {
        if(Target!=TEXT("boat") && Target!=TEXT("inland"))return TEXT("unknown_target");
        const auto Point=W.GetActorLocation();
        if(Point.Y>1760. || FVector::Dist2D(Point,Waterline().GetLocation())>6350.)return TEXT("out_of_reach");
        W.Field->StopSteering();W.Touring=false;ToBoat=true;OffHold=0.;
        FarSide=Behind(Point);
        if(FarSide && !Homing.Ready(Crew.Hull))Homing.Plan(Chart,Crew.Hull);
        return {};
    }
    if(Crew.Operating())
    {
        if(Target==TEXT("reef"))
        {
            if(!Crew.Running())return TEXT("busy");
            Crew.Pass.Station(Crew.Hull);return {};
        }
        if(!Back && Target!=TEXT("inland") && Target!=TEXT("pass"))return TEXT("unknown_target");
        // The second course can only be read from the paired negatives
        // and the disk inside the case. Leave the first approach intact.
        if(!Back && Target==TEXT("inland") && Crew.Running() && Crew.Bearing && Crew.Pass.Sound(Crew.Hull))return {};
        if(!Back && Target==TEXT("inland") && Crew.Running())
        {
            const auto To=Lead().Helm();
            if(To==ENext::Stop)return Crew.Stop()?FString():FString(TEXT("busy"));
            if(To==ENext::Home){Sent=true;return Crew.Guide(false)?FString():FString(TEXT("busy"));}
        }
        return Crew.Guide(!Back)?FString():FString(TEXT("busy"));
    }
    EStop Next=EStop::None;
    if(Back || Target==TEXT("rail"))Next=EStop::Rail;
    if(Target==TEXT("wheel"))Next=EStop::Wheel;
    if(Target==TEXT("case"))Next=EStop::Case;
    if(Target==TEXT("bottle"))Next=EStop::Bottle;
    if(Target==TEXT("inland"))
    {
        const auto To=Lead().Deck();
        Next=To==ENext::Kit?EStop::Bottle:To==ENext::Rail?EStop::Rail:To==ENext::Wheel?EStop::Wheel:EStop::Case;
    }
    if(Next==EStop::None)return TEXT("unknown_target");
    if(Crew.Reading()?!Crew.Shut(Next):!Crew.Seek(Next))return TEXT("busy");
    AlignTo=Next;LookTime=0.;return {};
}
FString FSkiff::Route() const
{
    if(ToBoat || ToLadder)return TEXT("boat");
    if(ToRail)return TEXT("rail");
    if(ToReef)return TEXT("reef");
    if(Court.Following())return Court.Reverse?TEXT("return"):TEXT("line");
    if(Crew.Pass.Guided && Crew.Pass.Cleaning)return TEXT("reef");
    if(Crew.Pass.Guided && Crew.Pass.Sounding)return TEXT("sounding");
    if(Crew.Pass.Guided)return Crew.Pass.Outbound?TEXT("pass"):TEXT("shore");
    switch(LookTime>0.?AlignTo:Crew.Walking()?Crew.Destination:Crew.After)
    {
        case EStop::Wheel:return TEXT("wheel");
        case EStop::Case:return TEXT("case");
        case EStop::Rail:return TEXT("rail");
        case EStop::Bottle:return TEXT("bottle");
        default:return {};
    }
}
bool FSkiff::Behind(const FVector& Point) const
{
    if(Point.Y> -340. || !Lead().AtBerth)return false;
    const auto Foot=Waterline().TransformPosition(FVector(-52.,-181.,0.));
    const auto Way=FVector(Foot.X-Point.X,Foot.Y-Point.Y,0.);
    const int32 Steps=FMath::CeilToInt(Way.Size()/9.);
    for(int32 I=1;I<Steps;++I)if(!Allows(Point+Way*(double(I)/Steps)))return true;
    return false;
}
bool FSkiff::PilotOnFoot(float Dt,const FVector& Walk)
{
    if(!ToBoat)return false;
    if(!Walk.IsNearlyZero(.13)){Cancel();return false;}
    const auto Sea=Waterline();const auto P=W.GetActorLocation();
    auto Target=Sea.TransformPosition(FVector(-52.,-181.,0.));
    // From the grove, stay on the berm until abreast of the motor.
    if(FMath::Abs(P.X-Target.X)>255. && P.Y> -80.)Target=FVector(Target.X,286.,0.);
    if(FarSide && Homing.Near(.01*P.X,.01*P.Y))FarSide=false;
    if(FarSide)
    {
        const auto Way=Homing.Toward(.01*P.X,.01*P.Y);
        Target=FVector(P.X+120.*Way.X,P.Y+120.*Way.Y,0.);
    }
    const FVector Delta=Target-P;const double Gap=Delta.Size2D();
    const bool End=Target.Y< -140. && !FarSide;
    const double Align=End?1.-FMath::SmoothStep(33.,219.,Gap):0.;
    const double Heading=Delta.Rotation().Yaw;
    const double Yaw=Gap<35. && End?Sea.Rotator().Yaw+90.:Heading+FMath::FindDeltaAngleDegrees(Heading,Sea.Rotator().Yaw+90.)*Align;
    W.Aim.Yaw+=FMath::FindDeltaAngleDegrees(W.Aim.Yaw,Yaw)*FMath::Min(1.f,Dt*4.8f);
    W.Aim.Pitch=FMath::FInterpTo(W.Aim.Pitch,End?-6.: -9.,Dt,4.2f);
    const auto Intent=Delta.GetSafeNormal2D()*FMath::Min(1.,Gap/39.);
    W.Move(Dt,Gap<5.?FVector::ZeroVector:Intent);
    OffHold=FVector::Dist2D(P,W.GetActorLocation())<Dt*4.?OffHold+Dt:0.;
    if((Gap<7. && End) || OffHold>1.55)Cancel();
    return true;
}
void FSkiff::GetUp(const FVector& Head)
{
    // The head stays where the swim left it. Shoulders, hips and shoes are
    // placed under it, and all of them come back over the root together.
    const auto Root=W.GetActorLocation();
    const double Bow=FMath::SmoothStep(26.,81.,-W.Aim.Pitch);
    Rising.Start(Head.Z-Root.Z+3.*Bow);W.Crouch=float(Rising.Crouch());
    const auto Pose=FRotator(0.,W.Aim.Yaw,0.).Vector()*(9.+21.*W.Crouch+15.*Bow);
    RiseShift=FVector(Head.X-Root.X-Pose.X,Head.Y-Root.Y-Pose.Y,0.).GetClampedToMaxSize2D(45.);
    W.Shift=Rising.Busy()?RiseShift:FVector::ZeroVector;
    const auto Keep=[&Head](const USceneComponent* Part)
    {
        auto Pose=Part->GetComponentTransform();Pose.AddToTranslation(-Head);return Pose;
    };
    LowHip=Keep(W.Body[6]);LowYaw=TrimYaw;
    for(int32 I=0;I<2;++I)
    {
        LowShoe[I]=Keep(W.Body[3*I]);LowHand[I]=Keep(Scull[I]);
        // Which way the joints were bent, for the same two-link solves.
        const auto Shin=Keep(W.Body[3*I+1]),Upper=Keep(T.Arms[I].Sleeve);
        const auto Ankle=LowShoe[I].TransformPosition(FVector(0.,0.,10.));
        const auto Socket=LowHip.GetLocation()+FRotator(0.,LowYaw,0.).Quaternion().GetAxisY()*(I?10.1:-10.1);
        LowKnee[I]=(Shin.TransformPosition(FVector(0.,0.,49.))-.5*(Ankle+Socket)).GetSafeNormal();
        LowElbow[I]=(Upper.TransformPosition(FVector(0.,0.,-32.4))-.5*(Upper.GetLocation()+LowHand[I].GetLocation())).GetSafeNormal();
    }
}
void FSkiff::RisePose()
{
    // Afloat again, or aboard: those poses own the arms already.
    if(On() || Swimming()){RiseArms=false;return;}
    const double Low=Rising.Busy()?Rising.Limbs():0.;
    if(Low<=0.)
    {
        if(!RiseArms)return;
        RiseArms=false;
        for(int32 I=0;I<2;++I)
            for(auto* Part:{T.Arms[I].Forearm,T.Arms[I].Sleeve,Scull[I]})Part->SetHiddenInGame(true);
        return;
    }
    // The walk has just placed the standing body. Come to it from the last
    // stroke, hip first, and solve both limbs again on the way.
    const double K=1.-Low;
    TrimYaw=LowYaw+K*FMath::FindDeltaAngleDegrees(LowYaw,W.Aim.Yaw);
    const auto Level=FRotator(0.,TrimYaw,0.).Quaternion();
    const auto Ahead=Level.GetAxisX(),Across=Level.GetAxisY();
    const auto Stand=W.Body[6]->GetComponentTransform();
    const auto Hip=FMath::Lerp(W.Eye+LowHip.GetLocation(),Stand.GetLocation(),K);
    const auto Chest=FQuat::Slerp(LowHip.GetRotation(),W.Body[7]->GetComponentQuat(),K);
    W.Body[6]->SetWorldLocationAndRotation(Hip,FQuat::Slerp(LowHip.GetRotation(),Stand.GetRotation(),K));
    RiseArms=true;
    for(int32 I=0;I<2;++I)
    {
        const double Side=I?1.:-1.;
        const FVector Joint(0.,0.,10.);
        const auto Planted=W.Body[3*I]->GetComponentTransform();
        const auto Shoe=FQuat::Slerp(LowShoe[I].GetRotation(),Planted.GetRotation(),K);
        const auto Socket=Hip+Across*(10.1*Side);
        auto Ankle=FMath::Lerp(W.Eye+LowShoe[I].TransformPosition(Joint),Planted.TransformPosition(Joint),K);
        Ankle.Z=FMath::Max(Ankle.Z,FMath::Min(double(W.Ground)+10.,Planted.TransformPosition(Joint).Z));
        Ankle=Socket+(Ankle-Socket).GetClampedToMaxSize(82.84);
        const auto Knee=AtJoint(Ankle,Socket,FMath::Lerp(LowKnee[I],Ahead+Across*(.06*Side),K),39.,44.);
        const auto Shin=FRotationMatrix::MakeFromZY(Knee-Ankle,Across).ToQuat();
        const auto Thigh=FRotationMatrix::MakeFromZY(Socket-Knee,Across).ToQuat();
        W.Body[3*I]->SetWorldLocationAndRotation(Ankle-Shoe.RotateVector(Joint),Shoe);
        W.Body[3*I+1]->SetWorldLocationAndRotation(Knee-Shin.GetAxisZ()*49.,Shin);
        W.Body[3*I+2]->SetWorldLocationAndRotation(Socket-Thigh.GetAxisZ()*93.,Thigh);
        // Hidden by now if the notebook is already in the hands.
        if(W.Body[8+I]->bHiddenInGame)
        {
            for(auto* Part:{T.Arms[I].Forearm,T.Arms[I].Sleeve,Scull[I]})Part->SetHiddenInGame(true);
            continue;
        }
        // The walking arm is one piece: its wrist and the run of its fingers.
        const auto Hanging=W.Body[8+I]->GetComponentTransform();
        const auto Shoulder=Hip+Chest.RotateVector(FVector(.4,19.67*Side,48.1));
        const auto Rest=Hanging.TransformPosition(FVector(6.4,0.,-51.5));
        const auto Fingers=Hanging.TransformVector(FVector(7.4,-2.4,-16.)).GetSafeNormal();
        auto Wrist=FMath::Lerp(W.Eye+LowHand[I].GetLocation(),Rest,K);
        Wrist=Shoulder+(Wrist-Shoulder).GetClampedToMaxSize(57.5);
        const auto Hand=FQuat::Slerp(LowHand[I].GetRotation(),FRotationMatrix::MakeFromZX(Fingers,-Across*Side).ToQuat(),K);
        Sleeve(I,Scull[I],Shoulder,FTransform(Hand,Wrist,FVector(1.,Side,1.)),FMath::Lerp(LowElbow[I],-Ahead+Across*(.1*Side),K),Hand.GetAxisY());
    }
}
void FSkiff::Rise(float Dt)
{
    if(!Rising.Busy())return;
    if(On() || Swimming())Rising.Stop();
    else
    {
        Rising.Tick(Dt);
        W.Crouch=FMath::Max(W.Crouch*(Rising.Busy()?0.f:1.f),float(Rising.Crouch()));
    }
    W.Shift=RiseShift*Rising.Share();
}
bool FSkiff::Step(float Dt,const FVector& Walk,bool Sink,bool Up)
{
    Rise(Dt);
    if(!On() && SwimStep(Dt,Walk,Sink,Up))return true;
    if(!On())return PilotOnFoot(Dt,Walk);
    const bool Here=!W.StreamMix || W.Remote.Awake;
    const auto Old=Crew.State;const auto Stop=LookTime>0.?AlignTo:Crew.Destination;
    const int32 Ticks=Crew.Landings;const auto Sea=Waterline();
    const auto Keys=Crew.Operating()?FRotator(0,W.Aim.Yaw,0).UnrotateVector(Walk):Sea.InverseTransformVector(Walk);
    const double Time=W.GetWorld()->GetTimeSeconds()-Dt;
    const double Before=Crew.Age,Catches[2]={Crew.Catch(0),Crew.Catch(1)};
    const double OutfitBefore=Crew.Kit.Time;
    Crew.Tick(Chart,Wave,Time,Dt,Keys.X,Keys.Y,Here);
    if(Crew.State!=EState::Deck || Crew.Kit.Busy() || Crew.Reading() || !Walk.IsNearlyZero(.1))LookTime=0.;
    else if(Here)
    {
        // The last step from the rack to the rail is too short to face
        // through a half turn. Settle the look before announcing arrival.
        if(!Crew.Walking() && (Stop==EStop::Bottle || Stop==EStop::Rail))
        {
            if(LookTime<=0.)LookTime=1.53;
            LookTime=FMath::Max(0.,LookTime-Dt);
            const double Target=Sea.Rotator().Yaw+(Stop==EStop::Bottle?90.:-90.);
            if(FMath::Abs(FMath::FindDeltaAngleDegrees(W.Aim.Yaw,Target))<2.5 && FMath::Abs(W.Aim.Pitch-(Stop==EStop::Bottle?-55.:-42.))<3.)LookTime=0.;
        }
    }
    if(W.Sound && Here)
    {
        if(Ticks!=Crew.Landings)W.Sound->Skiff(Crew.Touch<7?2:3+(Crew.Touch&1));
        if(Old==EState::Start && Before<1.53 && Crew.Age>=1.53)W.Sound->Skiff(0);
        if(Old==EState::Stop && Before==0.)W.Sound->Skiff(1);
        for(double At:{.77,3.8,5.08,9.21})
            if((OutfitBefore<At)!=(Crew.Kit.Time<At))W.Sound->Skiff(At<4.?4:5);
        for(int32 I=0;I<2;++I)
            if((Catches[I]<.55)!=(Crew.Catch(I)<.55))W.Sound->Skiff(5);
    }
    W.Aim.Yaw+=FMath::RadiansToDegrees(Crew.Hull.Yaw-PreviousYaw);PreviousYaw=Crew.Hull.Yaw;
    W.Steps+=Crew.Landings-Ticks;
    if(!On())
    {
        if(Crew.OpenWater)
        {
            if(!Plunge())
            {
                // A failed entry leaves the hands on the ladder; never
                // invent a supporting surface halfway down the water column.
                Crew.State=EState::Ladder;Crew.Up=true;Crew.Age=.74;Crew.FromX=Crew.X;Crew.FromY=Crew.Y;
            }
            WasAboard=false;return true;
        }
        const auto Exit=Sea.TransformPosition(FVector(-52.,-169.,Crew.Sand));
        W.SetActorLocation(Exit);W.Ground=Exit.Z;W.Pace=0.f;W.FlatVelocity=FVector::ZeroVector;
        for(auto& Foot:W.Feet)Foot=ABeachWalker::FFoot();
        HideGrips();WasAboard=false;return true;
    }
    if(Crew.Draw>=1.)Film=1.;
    const bool Ladder=Crew.State==EState::Ladder;
    const auto Hold=FrameAtSea();
    FVector At=Hold.TransformPosition(FVector(Crew.X,Crew.Y,Crew.Z));
    if(Ladder)At=FMath::Lerp(Sea.TransformPosition(FVector(Crew.X,Crew.Y,Crew.Z)),At,Crew.Hull.Rider);
    W.SetActorLocation(At);W.Ground=At.Z;
    W.FlatVelocity=FVector::ZeroVector;W.Pace=FMath::Clamp(float(Crew.Walk/108.),0.f,1.f);
    W.Stride+=Crew.Walk*Dt*PI/43.;
    if(Crew.Operating() || Ladder)W.Crouch=0;
    if(!Here)return true;
    // Ease towards a selected station during the approach only. Once
    // planted, a look over the shoulder never turns the boat or the shoes.
    auto Face=[&](double Course,double Pitch,double Speed)
    {
        const double TurnTo=FMath::FindDeltaAngleDegrees(W.Aim.Yaw,Sea.Rotator().Yaw+Course)*FMath::Min(1.,Speed*Dt);
        const double Tip=(Pitch-W.Aim.Pitch)*FMath::Min(1.,Speed*Dt);
        const bool AtRack=Crew.Kit.Busy() || Stop==EStop::Bottle || Stop==EStop::Rail || Crew.OpenWater;
        W.Aim.Yaw+=AtRack?FMath::Clamp(TurnTo,-127.*Dt,127.*Dt):TurnTo;
        W.Aim.Pitch+=AtRack?FMath::Clamp(Tip,-122.*Dt,122.*Dt):Tip;
    };
    if(Ladder && Crew.Age<(Crew.Up?.74:1.75))Face(90.,Crew.Up?-7.:-41.,5.7);
    else if(Ladder && Crew.OpenWater && !Crew.Up && Crew.Tread<2.8)Face(90.,9.,3.8);
    else if(Ladder && Crew.OpenWater && Crew.Up && Crew.Tread>.98 && Crew.Tread<5.55)
    {
        // Check the yellow handholds during the pull, then look back onto
        // the deck. Looking level from water height loses both grips.
        const double Glance=FBoard::Ease(1.,2.55,Crew.Tread)*(1.-FBoard::Ease(4.,5.46,Crew.Tread));
        Face(90.,-6.-52.*Glance,7.2);
    }
    else if(Crew.Kit.Busy())
    {
        const auto& K=Crew.Kit;
        const double Raise=K.Phase(.78,2.84)-K.Phase(3.61,4.97);
        const double FollowHand=K.Phase(5.39,7.12)-K.Phase(8.06,9.8);
        const double Straighten=K.Phase(5.33,7.39);
        Face(90.+47.*FollowHand,-66.+81.*Raise+55.*Straighten,7.4);
    }
    else if(Stop!=EStop::None && Crew.State==EState::Deck && Walk.IsNearlyZero(.1))
    {
        const bool RailStop=Stop==EStop::Rail;
        if(Stop==EStop::Bottle)Face(90.,-55.,6.5);
        else Face(RailStop?-90.:0.,RailStop?-42.:Stop==EStop::Case?-53.:-24.,5.6);
    }
    else if(Crew.State==EState::Start && Crew.Age<.67)Face(0.,-15.,5.4);
    else if(Crew.Reading() && Crew.CaseTarget>Crew.CaseTime)
    {
        // Follow each mechanism only while it moves. The reader can turn
        // away freely while holding the lid or studying the loose plate.
        const double Open=FBoard::Ease(1.1,1.66,Crew.CaseTime);
        const double Lifted=FBoard::Ease(2.31,2.77,Crew.CaseTime);
        Face(-5.4*Lifted,-74.+19.*Open+4.8*Lifted,8.7);
    }
    if(Crew.State!=Old)UE_LOG(LogTemp,Display,TEXT("LEMURIA skiff %s %.2f %.2f"),PhaseName(),Crew.Hull.X,Crew.Hull.Y);
    WasAboard=true;return true;
}

void FSkiff::Camera26(const FTransform& Craft)
{
    const auto Root=FTransform(FVector(174.5,-39.4,16.5))*Craft;
    const FVector Axis=FVector::RightVector;
    Box->SetWorldTransform(Root);
    const auto Top=FTransform(FQuat(Axis,FMath::DegreesToRadians(107.*Crew.Lid)),FVector(18.4,0.,15.75))*Root;
    Lid->SetWorldTransform(Top);
    for(int32 I=0;I<2;++I)
    {
        const double Latch=Crew.Catch(I);
        Tongues[I]->SetWorldTransform(FTransform(FQuat(Axis,FMath::DegreesToRadians(-70.*Latch)),FVector(-19.3,I?14.6:-14.6,10.4))*Root);
    }
    // The disk lies face down in the lid. Pull it along the socket until
    // clear of its retainer, then turn the two red strokes towards the eye.
    const auto Pull=FTransform(FQuat(Axis,PI),FVector(-18.4,0.,1.85-8.*Crew.Draw))*Top;
    const double Show=FBoard::Ease(2.38,2.96,Crew.CaseTime);
    const auto Read=FTransform(FQuat(Axis,-.71),FVector(-2.2,-3.3,73.))*Root;
    FTransform Disc;Disc.Blend(Pull,Read,Show);
    // Lift above the sprung lid before rotating to face the enamel.
    Disc.AddToTranslation(Craft.TransformVector(FVector(-4.3,0.,4.7))*FMath::Sin(PI*Show));
    Dial->SetWorldTransform(Disc);
    Camera->SetWorldTransform(FTransform(FQuat(Axis,-PI*.5),FVector(0,0,7.8))*Root);
}

void FSkiff::Mechanism()
{
    const auto& H=Crew.Hull;const auto Craft=FrameAtSea();
    for(auto* Element:{Shell,Rack,Buoy})if(Element)Element->SetWorldTransform(Craft);
    auto Attach=[&](UStaticMeshComponent* Part,FVector At,FQuat Q=FQuat::Identity)
    {
        Part->SetWorldTransform(FTransform(Q,At)*Craft);
    };
    const FVector X=FVector::ForwardVector,Y=FVector::RightVector,Z=FVector::UpVector;
    RackPose(Craft);
    Attach(Lift,FVector(-52.,-125.5,11.5),FQuat(X,-PI*Crew.Fold));
    Attach(Motor,FVector(-190.3,0.,42.),FQuat(Z,-.31*H.Wheel));
    Prop->SetWorldTransform(FTransform(FQuat(X,H.Prop),FVector(-50.1,0.,-70.8))*Motor->GetComponentTransform());
    Attach(Compass,FVector(96.6,27.8,141.7),FQuat(Z,-H.Yaw));
    const auto Axle=FVector(-.88294759,0.,.46947156).GetSafeNormal();
    const double Speed=FMath::Abs(H.Surge);
    Attach(Wheel,FVector(48.4,29.2,113.2),FQuat(Axle,H.Wheel*.594));
    Attach(Throttle,FVector(63.,62.8,102.),FQuat(Y,H.Throttle*.414));
    Attach(Dials[0],FVector(74.917113,19.1,125.262969),FQuat(Axle,-2.16+4.32*FMath::Min(1.,H.Revs/5400.)));
    Attach(Dials[1],FVector(75.057954,30.9,125.527853),FQuat(Axle,-2.16+4.32*FMath::Min(1.,Speed/11.)));
    Attach(Dials[2],FVector(75.057954,40.8,125.527853),FQuat(Axle,.43-H.Distance*.000042));
    Attach(Board,FVector(75.2,2.5,155.8));
    Attach(Arrow,FVector(75.2,2.5,155.8),FQuat(FVector(-.90949987,.27806201,.30901699).GetSafeNormal(),Telltale));
    Attach(Slate,FVector(69.677023,3.142852,138.966300),FQuat(FVector(.29237170,.95630476,0.).GetSafeNormal(),PI*Card));
    Camera26(Craft);
}

void FSkiff::Flood(float Dt)
{
    const auto& H=Crew.Hull;
    const double C=FMath::Cos(H.Yaw),S=FMath::Sin(H.Yaw);
    W.Water->SetVectorParameterValue(TEXT("HullPlace"),FLinearColor(H.X,H.Y,1,1));
    W.Water->SetVectorParameterValue(TEXT("HullAxis"),FLinearColor(C,S,H.Surge/8.6,1));
    W.Water->SetVectorParameterValue(TEXT("HullTrim"),FLinearColor(H.Z,H.Pitch,H.Roll,1));
    const bool HadWake=Wash.Alive();
    Wash.Step(H.X,H.Y,H.Yaw,H.Surge,H.Throttle,H.Slam,Dt);
    TrailPeak=0.;
    if(!Wash.Alive())
    {
        if(HadWake)W.Water->SetVectorParameterValue(TEXT("VesselOrigin"),FLinearColor::Black);
        return;
    }
    if(!Image.IsValid())return;
    auto* Copy=new FShipUpload;
    const auto Tape=[](float X){return uint8(FMath::Clamp(FMath::RoundToInt(X)+128,1,255));};
    const auto* Field=Wash.Water.data();
    constexpr int N=FWash::N;
    constexpr float Slope=187.f/(2.f*FWash::Dx);
    for(int32 I=0;I<N;++I)
    {
        const FColor Flat(128,128,128,0);
        Copy->Texel[I]=Copy->Texel[N*(N-1)+I]=Copy->Texel[N*I]=Copy->Texel[N*I+N-1]=Flat;
    }
    for(int32 J=1;J<N-1;++J)for(int32 I=1;I<N-1;++I)
    {
        const int32 K=J*N+I;
        const auto& F=Field[K];
        TrailPeak=FMath::Max(TrailPeak,double(FMath::Abs(F.Height)));
        Copy->Texel[K]=FColor(Tape(F.Height*512.f),Tape(Slope*(Field[K+1].Height-Field[K-1].Height)),
            Tape(Slope*(Field[K+N].Height-Field[K-N].Height)),uint8(FMath::Clamp(FMath::RoundToInt(F.Foam*255.f),0,255)));
    }
    Image->UpdateTextureRegions(0,1,&Copy->Box,N*4,4,reinterpret_cast<uint8*>(Copy->Texel),
        [Copy](uint8*,const FUpdateTextureRegion2D*){delete Copy;});
    W.Water->SetVectorParameterValue(TEXT("VesselOrigin"),FLinearColor(Wash.X0*FWash::Dx,Wash.Y0*FWash::Dx,1,1));
    ++Uploaded;
}

void FSkiff::Pose(float Dt)
{
    const auto& H=Crew.Hull;
    if(!On())Crew.Tick(Chart,Wave,W.GetWorld()->GetTimeSeconds()-Dt,Dt,0.,0.,true);
    if(W.Sail && W.Sail->Landed())Released=true;
    Spent->SetHiddenInGame(!Released && SeaCheck==0);Cords->SetHiddenInGame(!Released && SeaCheck==0);
    const double Cue=Crew.Bearing?Crew.Pass.Bearing:0.;
    Telltale+=FMath::UnwindRadians(Cue-Telltale)*(1.-FMath::Exp(-5.*Dt));
    Card=FMath::FInterpConstantTo(Card,Crew.Bearing?1.:0.,Dt,1.28);
    Mechanism();Flood(Dt);
    if(SeaCheck>0)
    {
        InPreview=true;
        if(SeaCheck>=162 && Shelf.Branch.Street){WarmIntake(SeaCheck-162);return;}
        if(SeaCheck>=158){WarmCleaner();return;}
        if(SeaCheck>97){WarmCourt(SeaCheck-98);return;}
        if(SeaCheck>73)
        {
            // From just above the wave, the grove and low sand ridge switch
            // to a different detail mix than is visible from deck height.
            struct FInletView { FVector From; FRotator Towards; };
            static const FInletView InletReturn[]={
                {{0.,-4870.,-69.},{-28.,-88.,0.}},{{-42200.,-58000.,-220.},{68.,-88.,0.}},
                {{-42200.,-58000.,-220.},{-19.,-88.,0.}},{{0.,-2100.,14.},{-11.,90.,0.}},
                {{0.,-1252.,76.},{-14.,90.,0.}},{{0.,-992.,88.},{-14.,90.,0.}}};
            const auto& Eye=InletReturn[FMath::Min<int32>((SeaCheck-74)/4,UE_ARRAY_COUNT(InletReturn)-1)];
            W.Eye=Eye.From;W.View=Eye.Towards;
            HideGrips();
            if(SeaCheck>=82 && SeaCheck<86)PrewarmDive();
            else DiveOff();
            if(SeaCheck>=78 && SeaCheck<82)
            {
                const auto PortView=W.View.Quaternion();
                for(int32 I=0;I<2;++I)
                {
                    Blade[I]->SetWorldTransform(FTransform(PortView,W.Eye+PortView.RotateVector(FVector(78.,I?20.:-20.,-14.))));
                    Blade[I]->SetHiddenInGame(false);
                }
            }
            else Fins(false);
            if(SeaCheck<78)
            {
                const auto Q=FRotator(0.,W.View.Yaw,0.).Quaternion();
                for(int32 I=0;I<2;++I)
                {
                    const double Side=I?1.:-1.;
                    const auto Palm=FRotationMatrix::MakeFromZX(FVector(.97,.03*Side,-.23),FVector(0.,Side*.13,-1.)).ToQuat();
                    Scull[I]->SetWorldTransform(FTransform(Q*Palm,W.Eye+Q.RotateVector(FVector(35.,Side*19.,-16.)),FVector(1.,Side,1.)));
                    Scull[I]->SetHiddenInGame(false);
                }
            }
            ReefPose(Dt);WaterLens(W.Eye.Z<0.);Visor(0.);return;
        }
        const auto Craft=FrameAtSea();
        // Off-clock detail views cover both hand materials, hull and dial.
        HideGrips();
        const bool Port=SeaCheck<7;
        const FVector Viewpoint=Port?FVector(-52.,-155.,139.):SeaCheck<13?FVector(-8.5,29.2,175.5):SeaCheck<19?FVector(132.,-39.,103.):FVector(-415.,-510.,210.);
        W.Eye=Craft.TransformPosition(Viewpoint);
        const auto Aim=Port?FVector(-52.,-106.,95.):SeaCheck<13?FVector(48.,29.,118.):SeaCheck<19?FVector(174.,-39.,28.):FVector(0.,0.,71.);
        W.View=(Craft.TransformPosition(Aim)-W.Eye).Rotation();
        for(int32 I=0;I<2;++I)
        {
            Rail[I]->SetHiddenInGame(!Port);
            Rail[I]->SetWorldTransform(FTransform(FRotator(-6.,I?0.:-180.,I?180.:-180.),FVector(I?-82.164726:-21.835274,I?-106.:-107.,99.263235),FVector(1.,I?1.:-1.,1.))*Craft);
            if(Port)
            {
                const double Side=I?1.:-1.;
                const FVector Shoulder=Craft.TransformPosition(FVector(-52.-19.67*Side,-144.,120.));
                if(SeaCheck<=3)
                {
                    Rail[I]->SetHiddenInGame(true);
                    const auto Palm=FTransform(FRotator(-49.,90.,64.*Side),FVector(-52.-16.*Side,-118.,94.),FVector(1.,Side,1.))*Craft;
                    Sleeve(I,T.Arms[I].Palm,Shoulder,Palm,-FVector::UpVector,Craft.GetUnitAxis(EAxis::X));
                }
                else Sleeve(I,Rail[I],Shoulder,Rail[I]->GetComponentTransform(),FVector::UpVector,Craft.GetUnitAxis(EAxis::Y));
            }
        }
        HelmHand->SetHiddenInGame(Port || SeaCheck>=13);
        if(SeaCheck>=19 && SeaCheck<24)
        {
            W.Eye=Craft.TransformPosition(FVector(-80.2,2.,155.));
            W.View=(Craft.TransformPosition(FVector(-80.2,45.,94.))-W.Eye).Rotation();
            BottleGrip->SetWorldTransform(FTransform(FRotator(-86.,90.,0.),FVector(-80.2,44.,106.))*Craft);
            BottleGrip->SetHiddenInGame(false);
        }
        HelmHand->SetWorldTransform(FTransform(FRotator(-4.42253,-117.817602,114.622492),FVector(-2.131009,21.600044,7.855333))*Wheel->GetComponentTransform());
        if(SeaCheck>=13 && SeaCheck<19)
        {
            Dial->SetWorldTransform(FTransform(FQuat(FVector::RightVector,-.71),FVector(172.3,-42.7,89.5))*Craft);
            Cradle->SetHiddenInGame(false);Cradle->SetWorldTransform(DialSeat());
            W.Eye=Craft.TransformPosition(FVector(138.,-39.,124.));
            W.View=(Dial->GetComponentLocation()-W.Eye).Rotation();
        }
        if(SeaCheck>=24){W.Eye=FVector(4277.,460.,169.);W.View=FRotator(-32.,159.,0.);}
        // The reciprocal view from a low, seaward eye has a different
        // projection and distance mix from the flight and summit. Include
        // the turn from the bow to the wheel, and both sides of the drop.
        if(SeaCheck>=30)
        {
            struct FSurveyView {double X,Y,Z,Heading,Elevation;};
            static constexpr FSurveyView ApproachViews[]={
                {4028.,-1137.,171.,161.,-29.}, {4028.,-1137.,171.,132.,-19.},
                {4028.,-1137.,171.,90.,-6.}, {4080.,-1184.,174.,61.,-4.},
                {4100.,-1200.,174.,181.,-15.}, {3641.,-2391.,178.,47.,-7.},
                {2100.,-6400.,181.,60.,-9.}, {-12500.,-23200.,175.,67.,-3.},
                {-42200.,-58000.,175.,60.,0.}, {-44500.,-76100.,174.,57.,2.},
                {-44500.,-76100.,181.,-90.,-8.}};
            const auto& V=ApproachViews[FMath::Min<int32>((SeaCheck-30)/4,UE_ARRAY_COUNT(ApproachViews)-1)];
            W.Eye=FVector(V.X,V.Y,V.Z);W.View=FRotator(V.Elevation,V.Heading,0.);
        }
        return;
    }
    CourtPose(!W.StreamMix || W.Remote.Awake?Dt:0.);
    GardenPose(!W.StreamMix || W.Remote.Awake?Dt:0.);
    if(On())Body(Dt);
    if(Swimming())
    {
        DivePose(!W.StreamMix || W.Remote.Awake?Dt:0.);
        SwimPose(Dt);
        ReadBars(!W.StreamMix || W.Remote.Awake?Dt:0.);
    }
    // The walk smooths its eye height, which would trail the chest here.
    if(!Swimming() && Rising.Busy())W.Eye.Z=W.GetActorLocation().Z+W.Height-3.*FMath::SmoothStep(26.,81.,-W.Aim.Pitch);
    RisePose();
    OutfitPose();ReefPose(Dt);WaterLens(Swimming());
    // The same two pulls that move the mask itself: down from the brow at
    // the rack, and back up on to it in the dry court.
    Visor(5.2*(1.-Crew.Kit.Phase(3.47,3.95))+3.4*FBoard::Ease(.18,.76,MaskLift));
    if(Shelf.Branch.Street)IntakePose(Dt);
    if(W.Sound)
    {
        const FVector MotorRay=Motor->GetComponentLocation()-W.Eye;
        const auto Right=FRotator(0,W.View.Yaw,0.).Quaternion().GetAxisY();
        const float Side=FVector::DotProduct(Right,MotorRay.GetSafeNormal2D());
        W.Sound->Ocean(On()?0.f:float(MotorRay.Size()*.01),H.Rider,H.Throttle,H.Revs,FMath::Abs(H.Surge),H.Slam,Side,WaterAudio,MaskLift<.5 && (Crew.Kit.Time>=9.97 || (Swimming() && Swimmer.Equipped)));
        CourtSound();
    }
}

const TCHAR* FSkiff::PhaseName() const
{
    if(Court.Standing())return TEXT("court");
    if(Swimming())return TEXT("swim");
    switch(Crew.State)
    {
        case EState::Ladder:return Crew.Up?TEXT("boarding"):Crew.OpenWater?TEXT("overboard"):TEXT("ashore");
        case EState::Deck:return TEXT("deck");
        case EState::Start:return TEXT("start");
        case EState::Helm:return TEXT("helm");
        case EState::Stop:return TEXT("stop");
        default:return TEXT("foot");
    }
}

void FSkiff::Describe(FJsonObject& Out) const
{
    const auto& H=Crew.Hull;
    Out.SetStringField(TEXT("launch"),PhaseName());
    Out.SetBoolField(TEXT("by_boat"),Near());Out.SetBoolField(TEXT("afloat"),On());
    Out.SetBoolField(TEXT("swim"),Swimming());Out.SetBoolField(TEXT("immersed"),Swimming() && Swimmer.Wet);
    Out.SetBoolField(TEXT("equipped"),Crew.Kit.Worn());Out.SetBoolField(TEXT("fitting"),Crew.Kit.Busy());
    Out.SetBoolField(TEXT("lamp"),LightOn);Out.SetNumberField(TEXT("lamp_power"),LampPower);
    Out.SetNumberField(TEXT("dial_m"),DepthM);Out.SetNumberField(TEXT("wrist"),LiftGauge);
    Out.SetBoolField(TEXT("deep_rail"),ClearDrop());Out.SetNumberField(TEXT("port_depth"),Crew.PortDepth(Chart));
    Out.SetNumberField(TEXT("handle"),Crew.Kit.Time);
    Out.SetNumberField(TEXT("depth"),Swimming()?Swimmer.Surface-Swimmer.Z:0.);
    Out.SetNumberField(TEXT("reserve"),Swimmer.Reserve);Out.SetNumberField(TEXT("swum"),Swimmer.Distance);
    Out.SetNumberField(TEXT("eye_z"),W.Eye.Z);Out.SetNumberField(TEXT("wet_mix"),WaterAudio);
    DescribeCourt(Out);
    DescribeIntake(Out);
    DescribeReef(Out);
    if(!Near())return;
    Out.SetNumberField(TEXT("boat_x"),H.X);Out.SetNumberField(TEXT("boat_y"),H.Y);
    Out.SetNumberField(TEXT("boat_yaw"),FMath::UnwindDegrees(FMath::RadiansToDegrees(H.Yaw)));
    Out.SetNumberField(TEXT("way"),H.Surge);Out.SetNumberField(TEXT("throttle"),H.Throttle);
    Out.SetNumberField(TEXT("rudder"),H.Wheel);Out.SetNumberField(TEXT("boat_distance"),H.Distance);
    Out.SetBoolField(TEXT("charted"),Crew.Bearing);Out.SetBoolField(TEXT("course"),Crew.Pass.Guided);
    Out.SetNumberField(TEXT("lid"),Crew.Lid);Out.SetNumberField(TEXT("dial"),Crew.Draw);
    Out.SetNumberField(TEXT("deck_x"),Crew.X);Out.SetNumberField(TEXT("deck_y"),Crew.Y);
    Out.SetNumberField(TEXT("rung"),Crew.Tread);Out.SetNumberField(TEXT("fold"),Crew.Fold);
    Out.SetNumberField(TEXT("clear_cm"),100.*Crew.Pass.Clearance(H,Chart));Out.SetBoolField(TEXT("grounded"),Crew.Pass.Struck);
    Out.SetNumberField(TEXT("sounder"),Chart.Depth(H.X,H.Y));Out.SetNumberField(TEXT("wake_cm"),100.*TrailPeak);
    Out.SetNumberField(TEXT("wash_pages"),Uploaded);
}

void FSkiff::Record(FString& Rows,int32 Frame) const
{
    const auto& H=Crew.Hull;
    Rows+=FString::Printf(TEXT("%d,%s,%.6f,%.6f,%.6f,%.7f,%.7f,%.7f,%.6f,%.6f,%.6f,%.6f,%.5f,%.5f,%.6f,%.6f,%.5f,%.5f,"),
        Frame,PhaseName(),H.X,H.Y,H.Z,H.Yaw,H.Pitch,H.Roll,H.Surge,H.Throttle,H.Revs,H.Wheel,H.Distance,Crew.Tread,Crew.Fold,H.Rider,Crew.X,Crew.Y);
    Rows+=FString::Printf(TEXT("%.6f,%.6f,%.6f,%d,%d,%.6f,%.6f,%d,%d,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,"),
        Crew.Latches,Crew.Lid,Crew.Draw,int(Crew.Bearing),int(Crew.Pass.Guided),Crew.Pass.Clearance(H,Chart),TrailPeak,int(Crew.Pass.Struck),int(Grip),
        ArmSpan,HeadGap,LocalSole[0].X,LocalSole[0].Y,LocalSole[0].Z,LocalSole[1].X,LocalSole[1].Y,LocalSole[1].Z);
    const auto Unswivel=W.View.Quaternion().Inverse();
    const auto DiscCentre=Unswivel.RotateVector(Dial->GetComponentLocation()-W.Eye);
    const auto Face=Unswivel.RotateVector(Dial->GetComponentQuat().GetAxisZ());
    const auto Seated=DialSeat();
    const double Error=FVector::Distance(Seated.GetLocation(),Cradle->GetComponentLocation());
    Rows+=FString::Printf(TEXT("%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.5f,%d,%.5f,"),DiscCentre.X,DiscCentre.Y,DiscCentre.Z,
        Face.X,Face.Y,Face.Z,Crew.CaseTime,W.Lens->FieldOfView,int(!Cradle->bHiddenInGame),Error);
    Rows+=FString::Printf(TEXT("%d,%d,%.6f,%.6f,%.6f,%.6f,%.6f"),int(!Rail[0]->bHiddenInGame),int(!Rail[1]->bHiddenInGame),RailGap,
        Crew.Catch(0),Crew.Catch(1),CatchGap[0],CatchGap[1]);
    Rows+=FString::Printf(TEXT(",%.7f,%.7f"),Uncurl[0],Uncurl[1]);
    // Sample the applied signed component axes, including the reflected
    // palm. A kinematic target alone cannot prove clearance on a moving hull.
    const auto Craft=FrameAtSea();
    const UStaticMeshComponent* Parts[]={W.Body[1],W.Body[2],W.Body[4],W.Body[5],T.Arms[0].Palm,T.Arms[1].Palm,Tongues[0],Tongues[1]};
    for(const auto* Part:Parts)
    {
        const auto& PoseAtSea=Part->GetComponentTransform();
        const auto Append=[&Rows](FVector V){Rows+=FString::Printf(TEXT(",%.7f,%.7f,%.7f"),V.X,V.Y,V.Z);};
        Append(Craft.InverseTransformPosition(PoseAtSea.GetLocation()));
        for(const auto Ax:{EAxis::X,EAxis::Y,EAxis::Z})Append(Craft.InverseTransformVector(PoseAtSea.GetScaledAxis(Ax)));
    }
    Rows+=TEXT("\n");
}
