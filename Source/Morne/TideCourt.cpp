#include "Skiff.h"
#include "BeachWalker.h"
#include "Fieldwork.h"
#include "ShoreSound.h"
#include "Spur.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "Math/RotationMatrix.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace
{
    using FWeir=Lemuria::FWeir;
    using FSluice=Lemuria::FSluice;
    FVector AtWeir(double X,double Y,double Z)
    {
        const auto P=FWeir::World(X,Y);
        return FVector(P.X,P.Y,FWeir::Level+Z)*100.;
    }
    FTransform SeatAt(double X,double Y,double Z,double Roll=0.)
    {
        return FTransform(FRotator(0.,FWeir::Heading,Roll),AtWeir(X,Y,Z));
    }
    const FVector CrankWrist(-8.17889627,-.29267013,-.4);
    FQuat PullBasis(const FTransform& Pull)
    {
        const FVector X(.544639035015,.838670567945,0.),Z(.838670567945,-.544639035015,0.);
        return Pull.GetRotation()*FRotationMatrix::MakeFromZX(Z,X).ToQuat();
    }
    const FName WaveKeys[]={TEXT("PassageA"),TEXT("PassageB"),TEXT("PassageC"),TEXT("PassageD")};
    const FVector DialNormal(-.908890790,-.312956196,.275637356);
    FTransform DialAxis()
    {
        return SeatAt(101.230111269,6.276306900,1.581660275);
    }
    FTransform Deflection(int32 Sample)
    {
        const auto Seat=DialAxis();
        const double Angle=Lemuria::FContactDial::Angle(Sample);
        const auto Q=Seat.GetRotation()*FQuat(DialNormal,FMath::DegreesToRadians(Angle));
        return FTransform(Q,Seat.GetLocation());
    }
    FVector GardenHandlePoint(int32 Id)
    {
        const auto P=FWeir::World(Id?115.35:107.55,Id?2.05:-2.05);
        return FVector(P.X,P.Y,FWeir::Level+3.18)*100.;
    }
}

bool FSkiff::PrepareCourt()
{
    if(!FFileHelper::LoadFileToArray(Tongue,*(FPaths::ProjectContentDir()/TEXT("Field/Tongue.cave"))) ||
       !Shelf.Bind(Tongue.GetData(),Tongue.Num()))return false;
    const auto Mount=[this](const TCHAR* Name,const FTransform& Frame)
    {
        auto* Part=T.Piece(Name);if(!Part)return Part;
        Part->SetWorldTransform(Frame);Stone.Add(Part);return Part;
    };
    const auto Bed=SeatAt(0.,0.,0.);
    for(const TCHAR* Form:{TEXT("SM_Invert"),TEXT("SM_Threshold"),TEXT("SM_Flume"),TEXT("SM_Runs"),
        TEXT("SM_Outfalls"),TEXT("SM_SleeveRock"),TEXT("SM_LightTrap"),TEXT("SM_Cistern"),TEXT("SM_Quays"),
        TEXT("SM_Returns"),TEXT("SM_Dresser"),TEXT("SM_Overburden"),TEXT("SM_Scarp"),TEXT("SM_Tongue"),TEXT("SM_AshRamp")})
        if(!Mount(Form,Bed))return false;
    auto* Pool=Mount(TEXT("SM_CourtPool"),Bed);if(!Pool)return false;
    Pool->SetCastShadow(false);Pool->SetVisibleInRayTracing(false);
    StillWater=Pool->CreateDynamicMaterialInstance(0);if(!StillWater)return false;
    Pickup=Mount(TEXT("SM_ReturnPickup"),Bed);
    Vane=Mount(TEXT("SM_ReturnVane"),Deflection(-1));
    if(!Pickup || !Vane)return false;
    for(int32 I=0;I<2;++I)
    {
        const double X=FSluice::Stop(I);
        Slide[I]=Mount(TEXT("SM_Sluice"),SeatAt(X,0.,-3.24));
        Toggle[I]=Mount(TEXT("SM_Toggle"),SeatAt(X-1.32,-2.,-1.54));
        if(!Slide[I] || !Toggle[I])return false;
    }
    // Reflected light in the reveals, hand-set in lumens. The street is
    // much dimmer than the open water; only the hand lamp tracks the eye.
    const auto Bounce=[this](double X,double Y,double Z,float Flux,float Radius,float Source,FLinearColor Tone,bool Shadow)
    {
        auto* L=NewObject<UPointLightComponent>(&W);
        L->SetMobility(EComponentMobility::Movable);L->SetupAttachment(W.GetRootComponent());
        L->SetAbsolute(true,true,true);L->SetWorldLocation(AtWeir(X,Y,Z));
        L->SetUseInverseSquaredFalloff(true);L->SetIntensityUnits(ELightUnits::Lumens);
        L->SetSourceRadius(Source);L->SetSoftSourceRadius(Source);L->SetAttenuationRadius(Radius);
        L->SetLightColor(Tone);L->SetIntensity(Flux);L->SetCastShadows(Shadow);L->SetVisibility(false);
        W.AddInstanceComponent(L);L->RegisterComponent();Returns.Add(L);
    };
    const FLinearColor Sea(.36f,.81f,1.f),Air(.69f,.88f,.98f),Clay(.99f,.71f,.46f);
    Bounce(4.3,1.3,2.4,10900,960,78,Sea,true);
    Bounce(15.,-.96,-.95,1320,590,45,Sea,true);
    Bounce(24.4,-2.8,1.1,2700,850,75,Sea,false);
    Bounce(34.1,3.8,.72,3200,1090,105,Sea,true);
    Bounce(45.65,-4.13,.53,1880,970,78,Sea,false);
    Bounce(56.3,2.84,-.19,2190,810,68,Sea,true);
    Bounce(65.48,-.81,-.98,890,550,43,Air,false);
    Bounce(76.4,-5.24,4.76,15240,1550,96,Air,true);
    Bounce(84.61,4.41,2.65,7800,1260,75,Sea,true);
    Bounce(89.14,-1.7,4.06,7550,951,59,Clay,true);
    Bounce(97.67,6.23,2.9,2870,880,94,Air,true);
    UE_LOG(LogTemp,Display,TEXT("LEMURIA return mounted %d surfaces, %d reveals"),Stone.Num(),Returns.Num());
    PrepareGarden();
    return true;
}

bool FSkiff::PrepareGarden()
{
    GardenBody=T.Piece(TEXT("SM_DryGardenBody"));
    GardenChannel=T.Piece(TEXT("SM_DryGardenChannel"));
    GardenFlow=T.Piece(TEXT("SM_DryGardenFlow"));
    GardenSalt=T.Piece(TEXT("SM_DryGardenSalt"));
    for(int32 I=0;I<2;++I)GardenHandle[I]=T.Piece(TEXT("SM_DryGardenHandle"));
    if(!GardenBody || !GardenChannel || !GardenFlow || !GardenSalt || !GardenHandle[0] || !GardenHandle[1])
    {
        GardenBody=GardenChannel=GardenFlow=GardenSalt=nullptr;GardenHandle[0]=GardenHandle[1]=nullptr;
        GardenFlowMaterial=GardenSaltMaterial=nullptr;
        UE_LOG(LogTemp,Warning,TEXT("LEMURIA dry garden assets unavailable; return remains playable"));
        return false;
    }
    const auto Bed=SeatAt(112.,0.,1.94);
    for(auto* Part:{GardenBody,GardenChannel,GardenFlow,GardenSalt})
    {
        Part->SetWorldTransform(Bed);Part->SetHiddenInGame(true);Part->SetCastShadow(true);
    }
    for(int32 I=0;I<2;++I)
    {
        GardenHandle[I]->SetWorldTransform(SeatAt(I?115.35:107.55,I?2.05:-2.05,1.94));
        GardenHandle[I]->SetHiddenInGame(true);
    }
    GardenFlowMaterial=GardenFlow->CreateDynamicMaterialInstance(0);
    GardenSaltMaterial=GardenSalt->CreateDynamicMaterialInstance(0);
    if(!GardenFlowMaterial || !GardenSaltMaterial)
    {
        GardenBody=GardenChannel=GardenFlow=GardenSalt=nullptr;GardenHandle[0]=GardenHandle[1]=nullptr;
        GardenFlowMaterial=GardenSaltMaterial=nullptr;
        UE_LOG(LogTemp,Warning,TEXT("LEMURIA dry garden material setup failed; return remains playable"));
        return false;
    }
    return true;
}

void FSkiff::GardenVisibility(bool Show)
{
    if(!GardenBody)return;
    for(auto* Part:{GardenBody,GardenChannel,GardenFlow,GardenSalt})Part->SetHiddenInGame(!Show);
    for(auto* Part:GardenHandle)Part->SetHiddenInGame(!Show);
}

bool FSkiff::UseGarden()
{
    int32 Id=-1;double Best=1.e9;
    for(int32 I=0;I<2;++I)
    {
        const double Distance=FVector::Dist2D(W.Eye,GardenHandlePoint(I));
        if(Distance<Best){Best=Distance;Id=I;}
    }
    if(Id<0)return false;
    const FVector To=GardenHandlePoint(Id)-W.Eye;
    const double Facing=FVector::DotProduct(W.View.Vector(),To.GetSafeNormal());
    const bool Contact=Best<=120. && Facing>.62;
    return DryGardenLogic.Begin(Lemuria::EDryGardenHandle(Id),float(Best*.01),float(Facing),Contact);
}

void FSkiff::GardenPose(double Dt)
{
    if(!GardenBody || !Swimming() || !Court.Standing())
    {
        GardenVisibility(false);return;
    }
    const auto A=FWeir::Local(Swimmer.X,Swimmer.Y);
    const bool Near=A.X>99.2;
    GardenVisibility(Near || DryGardenLogic.Busy());
    if(!Near || !GardenFlowMaterial || !GardenSaltMaterial)return;
    if(DryGardenLogic.Busy() && (!W.StreamMix || W.Remote.Awake))
    {
        const bool WasBusy=DryGardenLogic.Busy();DryGardenLogic.Tick(Dt);
        if(WasBusy && !DryGardenLogic.Busy())
        {
            if(W.Field)
            {
                W.Field->StoryState().SetGardenState(DryGardenLogic.State());
                W.Field->PersistStory();
            }
            if(W.Sound)W.Sound->Handle(6+int(DryGardenLogic.State()));
        }
    }
    GardenFlowMaterial->SetScalarParameterValue(TEXT("Flow"),DryGardenLogic.Flow());
    GardenSaltMaterial->SetScalarParameterValue(TEXT("Salt"),DryGardenLogic.State()==Lemuria::EDryGardenState::Salted?1.f:0.f);
    const float Bypass=DryGardenLogic.State()==Lemuria::EDryGardenState::Trickle?1.f:0.f;
    const float Sluice=DryGardenLogic.State()==Lemuria::EDryGardenState::Drained?1.f:
        DryGardenLogic.State()==Lemuria::EDryGardenState::Salted?1.18f:0.f;
    GardenHandle[0]->SetWorldTransform(SeatAt(107.55,-2.05,1.94,Bypass*62.f));
    GardenHandle[1]->SetWorldTransform(SeatAt(115.35,2.05,1.94,Sluice*62.f));
    if(DryGardenLogic.Busy())
    {
        const int32 Id=int(DryGardenLogic.Handle());
        const FVector Shoulder=T.Arms[0].Forearm->GetComponentLocation();
        const FVector HandTarget=GardenHandlePoint(Id)-W.View.Vector()*9.;
        const FQuat Hand=FRotationMatrix::MakeFromZX(-W.View.Vector(),W.View.Quaternion().GetAxisY()).ToQuat();
        Sleeve(0,Scull[0],Shoulder,FTransform(Hand,HandTarget,FVector(1.,-1.,1.)),
            -W.View.Vector(),Hand.GetAxisY());
        const auto Aim=(GardenHandlePoint(Id)-W.Eye).Rotation();
        W.Aim.Yaw=FMath::FInterpTo(W.Aim.Yaw,Aim.Yaw,Dt,8.f);
        W.Aim.Pitch=FMath::FInterpTo(W.Aim.Pitch,Aim.Pitch,Dt,8.f);
    }
}

void FSkiff::SetWorks(bool Show)
{
    if(Show==InWorks)return;
    for(auto* Component:Stone)Component->SetHiddenInGame(!Show);
    for(auto* L:Returns)L->SetVisibility(Show);
    InWorks=Show;
}

void FSkiff::WarmCourt(int32 At)
{
    // Exercise both dry and wet vertex factories on the player camera
    // while no controls, world changes or recording are admitted.
    struct FView {double X,Y,Z,Yaw,Pitch;};
    static constexpr FView Places[]={
        {-22.,.2,9.,12.,-56.},{-16.5,.1,-1.89,16.,-34.},{-5.8,-1.65,-1.45,-3.,-4.},
        {8.,-.25,-1.45,-9.,-6.},{15.5,.5,-1.45,0.,-9.},{35.,.8,-1.45,22.,-7.},
        {62.6,2.7,-1.45,-35.,-6.},{74.,-2.1,-1.45,9.,38.},{76.,-2.1,.14,9.,5.},
        {87.9,-2.1,1.94,68.,-10.},{100.03,5.62,1.94,27.,-13.},{85.9,-2.1,1.64,182.,-18.}};
    const auto& P=Places[FMath::Clamp(At/4,0,int32(UE_ARRAY_COUNT(Places))-1)];
    SetWorks(true);HideGrips();Fins(false);
    W.Eye=AtWeir(P.X,P.Y,P.Z);W.View=FRotator(P.Pitch,FWeir::Heading+P.Yaw,0.);
    PrewarmDive();LampPower=1.;WaterLens(true);
    const auto View=W.View.Quaternion();
    if(At<4)
    {
        CrankGrip->SetWorldTransform(FTransform(View,W.Eye+View.RotateVector(FVector(42.,-13.,-11.)),FVector(1.,-1.,1.)));
        CrankGrip->SetHiddenInGame(false);
        for(int32 I=0;I<3;++I)
        {
            Folding[I]->SetWorldTransform(FTransform(View,W.Eye+View.RotateVector(FVector(65.,-25.+I*23.,8.)),FVector(1.,-1.,1.)));
            Folding[I]->SetHiddenInGame(false);
        }
    }
    if(At>=4 && At<12)for(int32 I=0;I<2;++I)
    {
        auto* Piece=At<8?Boot[I]:Loose[I];
        Piece->SetWorldTransform(FTransform(View,W.Eye+View.RotateVector(FVector(72.,I?16.:-16.,-11.))));
        Piece->SetHiddenInGame(false);
    }
}

void FSkiff::CourtStep(double Dt)
{
    const auto& S=Swimmer;
    const auto A=FWeir::Local(S.X,S.Y);
    if(!Court.Inside || A.X<80.36){OnStair=false;DryStep=0.;return;}
    if(!OnStair){QuayGait=Lemuria::FQuay();OnStair=true;}
    const double U=FWeir::Cos*S.U+FWeir::Sin*S.V;
    const double V=FWeir::Cos*S.V-FWeir::Sin*S.U;
    const int32 Landing=QuayGait.Tick(100.*A.X,100.*A.Y,TrimYaw-FWeir::Heading,100.*U,100.*V,Dt);
    if(Landing>=0 && Court.Standing())
    {
        ++W.Steps;
        if(W.Sound)W.Sound->Handle(6+Landing);
    }
    if(Court.Standing() && A.X>96.)W.Field->ReachTideCourt();
    DryStep=Court.Steps*PI/.45;
}

void FSkiff::QuayFoot(int32 Id,FVector& Ankle,FQuat& Shoe,double& TreadLift,bool& Planted) const
{
    const auto& Foot=QuayGait.Boot[Id];
    const FQuat Q=FRotator(0.,FWeir::Heading+Foot.Yaw,0.).Quaternion();
    const auto At=AtWeir(.01*Foot.X,.01*Foot.Y,.01*Foot.Z)+Q.GetAxisZ()*10.;
    Ankle=FMath::Lerp(Ankle,At,Court.Support);
    Shoe=FQuat::Slerp(Shoe,Q,Court.Support);
    Planted=Court.Support>=1. && !Foot.Moving;
    TreadLift=Court.Support*FMath::Max(0.,Foot.Z-Lemuria::FQuay::Floor(Foot.X,Foot.Y));
}

bool FSkiff::CanWind() const
{
    const auto A=FWeir::Local(Swimmer.X,Swimmer.Y);
    const auto& Pull=Toggle[A.X>15.?1:0]->GetComponentTransform();
    const FVector Shoulder=T.Arms[0].Sleeve->GetComponentLocation();
    const double Span=FVector::Distance(Shoulder,Pull.TransformPosition(CrankWrist));
    // Include a few centimetres of scapular travel, not a lengthening arm.
    return Span>28. && Span<62. && Swimmer.Effort<.38;
}

void FSkiff::GateHand(FVector& Wrist,FQuat& Hand,FVector& Shoulder)
{
    if(Court.Touch<0 || Court.GripTime<=0.)return;
    using FHand=Lemuria::FPullHand;
    const double Age=FHand::End-Court.GripTime;
    const auto Beat=FHand::Pose(Age);
    const double Reach=FBoard::Ease(0.,FHand::Arrive,Age)*(1.-FBoard::Ease(FHand::Free,FHand::End,Age));
    const auto Pull=Toggle[Court.Touch]->GetComponentTransform();
    const auto Seat=Pull.TransformPosition(CrankWrist);
    const auto Grasp=PullBasis(Pull);
    const auto Axis=Seat-Shoulder;
    Shoulder+=Axis.GetSafeNormal()*(Reach*FMath::Clamp(Axis.Size()-58.6,0.,4.6));
    // The thumb has to clear the near shoulder of the ceramic first.
    // Keep each intermediate hand inside its own swept clearance band.
    const auto Target=Seat-Grasp.GetAxisX()*(.1*Beat.Mm+13.*(1.-Reach));
    PullSkin=Beat.Skin;
    Clasped=PullSkin==4;
    Wrist=Shoulder+(FMath::Lerp(Wrist,Target,Reach)-Shoulder).GetClampedToMaxSize(58.8);
    Hand=FQuat::Slerp(Hand,Grasp,Reach+.65*Reach*(1.-Reach));
}

double FSkiff::GripGap() const
{
    if(!Clasped || Court.Touch<0 || CrankGrip->bHiddenInGame)return -1.;
    // Source skin vertices paired with the closest points on the ceramic
    // triangles, in centimetres. Use the actual mirrored hand after IK.
    static const FVector Pads[]={
        {7.5434484,-2.803972,8.2407899},{6.528157,3.3787888,9.4649367},
        {7.6049849,-.6851127,8.159852},{1.5014027,.4873065,6.0228471},
        {7.6304369,1.4112419,8.1975706},{7.8468688,-2.7770191,7.3752023}};
    static const FVector Barrel[]={
        {2.8035403,1.5300804,2.4033461},{3.2963899,.0249373,-3.7790726},
        {2.7928736,1.6307747,.2848466},{-2.3007265,-2.3016941,-.8875422},
        {2.8313794,1.633495,-1.8115876},{2.2677444,2.2619026,2.3767763}};
    const auto& Skin=CrankGrip->GetComponentTransform();
    const auto& Pull=Toggle[Court.Touch]->GetComponentTransform();
    double Gap=0.;
    for(int32 I=0;I<6;++I)Gap=FMath::Max(Gap,FVector::Distance(Skin.TransformPosition(Pads[I]),Pull.TransformPosition(Barrel[I])));
    return Gap;
}

FTransform FSkiff::RaisedMask() const
{
    // Break the seal, draw forward over the nose and let the rim settle
    // on the brow. The band stays on the head. Reverse to dive again.
    const double Free=FBoard::Ease(.18,.76,MaskLift);
    const double Draw=FMath::Sin(PI*Free);
    // Sight through one lens, not through the silicone bridge between
    // the eyes. Draw the lower rim around the brow before letting it go.
    const FVector Offset(2.9*Draw-1.3-.3*Free,-3.2*(1.-Free),12.6*Free+2.*Draw);
    const auto Head=W.View.Quaternion();
    return FTransform(Head*FRotator(24.*Free,0.,-4.*Draw).Quaternion(),W.Eye+Head.RotateVector(Offset));
}

void FSkiff::WornMask()
{
    Mask->SetWorldTransform(RaisedMask());
    // The near plane takes the rim naturally; no mid-lift visibility cut.
    Mask->SetHiddenInGame(false);
}

void FSkiff::Unseal(const FVector& Shoulder,const FVector& Wrist,const FQuat& Hand,const FVector& Hinge)
{
    const double Hold=FBoard::Ease(0.,.18,MaskLift)*(1.-FBoard::Ease(.76,1.,MaskLift));
    const auto Glass=RaisedMask();
    const auto Pad=Glass.TransformPosition(FVector(.3,-7.3,.4));
    const auto Thumb=FRotationMatrix::MakeFromZX(Pad-Shoulder,Glass.GetUnitAxis(EAxis::Y)).ToQuat();
    const auto Target=Shoulder+(Pad-Thumb.RotateVector(FVector(3.4,0.,7.7))-Shoulder).GetClampedToMaxSize(58.8);
    const auto Q=FQuat::Slerp(Hand,Thumb,Hold);
    const auto Pole=FMath::Lerp(Hinge,-Glass.GetUnitAxis(EAxis::Y)-FVector::UpVector*.48,Hold);
    auto* Skin=Hold>.999?TabGrip[0]:T.Arms[0].Palm;
    Uncurl[0]=.78-.66*Hold;
    T.Arms[0].Forearm->SetWorldScale3D(FVector::OneVector);
    Sleeve(0,Skin,Shoulder,FTransform(Q,FMath::Lerp(Wrist,Target,Hold),FVector(1.,-1.,1.)),Pole,Q.GetAxisY());
    SeatPointers(T.Arms[0].Forearm->GetComponentTransform(),Swimmer.Reserve);
    if(Hold>.999)BuckleGap[0]=FVector::Distance(Pad,Skin->GetComponentTransform().TransformPosition(FVector(3.4,0.,7.7)));
}

void FSkiff::CourtPose(double Dt)
{
    // Before SwimPose the ordinary walking eye is still above the pawn's
    // root. It is not the eye that just crossed the inner waterline.
    const auto P=Swimming()?FVector(Swimmer.X,Swimmer.Y,Swimmer.Z):W.Eye*.01;
    HandleGap=-1.;
    const auto A=FWeir::Local(P.X,P.Y);
    const bool NearRock=FMath::Abs(A.Y)<143. && A.X> -126. && A.X<218. && P.Z<91.;
    SetWorks(NearRock);
    const bool InPool=Swimming() && Court.Inside && A.X>71. && A.X<89.;
    if(InPool || Ripples.Joined || Ripples.Next || Ripples.Rings[0].Age>=0.)
    {
        Ripples.Tick(Dt,InPool,A.X,A.Y,P.Z-FWeir::Level);
        for(int32 I=0;I<4;++I)
        {
            const auto& R=Ripples.Rings[I];
            StillWater->SetVectorParameterValue(WaveKeys[I],FLinearColor(float(R.X),float(R.Y),float(R.Age),1.f));
        }
    }
    const auto& Gate=Court.Gate;
    if(InWorks)for(int32 I=0;I<2;++I)
    {
        const double X=FSluice::Stop(I);
        Slide[I]->SetWorldTransform(SeatAt(X,0.,-3.24+FSluice::Lift(Gate.Raise[I])));
        Toggle[I]->SetWorldTransform(SeatAt(X-1.32,-2.,-1.54,22.*FSluice::Ease(Gate.Handle[I])));
    }
    // Let the eye adapt along the scarp, before crossing the sill. The
    // shoulder of the reef and the deck above stay on the beach profile.
    auto& PP=W.Lens->PostProcessSettings;
    const double Approach=Swimming()?FBoard::Ease(-25.,-12.,A.X)*(1.-FBoard::Ease(7.,20.,FMath::Abs(A.Y)))*
        (1.-FBoard::Ease(-3.,8.,A.X))*FBoard::Ease(7.,13.,-P.Z):0.;
    const double Shade=Court.Inside?FBoard::Ease(-3.,8.,A.X):0.;
    const bool Dim=Shade>0. || Approach>0.;
    PP.bOverride_AutoExposureMinBrightness=Dim;PP.bOverride_AutoExposureMaxBrightness=Dim;
    if(Dim)
    {
        PP.AutoExposureMinBrightness=float(12.4-3.32*Approach-6.85*Shade);
        PP.AutoExposureMaxBrightness=float(13.7-2.21*Approach-3.75*Shade);
    }
    const bool Clear=Court.Inside && !Court.Resealing && A.X>73.1 && !Swimmer.Wet && P.Z>FWeir::Level+.072;
    const double Before=MaskLift;
    if(!W.StreamMix || W.Remote.Awake)MaskLift=FMath::Clamp(MaskLift+(Clear?.72:-1.28)*Dt,0.,1.);
    if(W.Sound && Before==0. && MaskLift>0.)W.Sound->Seal(0);
    if(W.Sound && Before==1. && MaskLift<1.)W.Sound->Seal(3);

}

void FSkiff::ReadBars(double Dt)
{
    if(!W.Sound)return;
    const auto P=W.Eye*.01;
    const auto A=FWeir::Local(P.X,P.Y);
    const bool Dry=Court.Standing() && !Swimmer.Wet && MaskLift==1.;
    const FVector ToMeter=AtWeir(101.237129409,6.278723439,1.601378187)-W.Eye;
    const double Aim=FVector::DotProduct(ToMeter.GetSafeNormal(),W.View.Vector());
    // Let the last footfall die away. A passing glance cannot trigger the
    // mechanism. Walk away and come back to hear the comparison again.
    if(Receiver.Settle(Dt,A.X,A.Y,Aim,Dry,!Court.Following() && Swimmer.Effort<.12))
    {
        W.Sound->BeginResponse();
        UE_LOG(LogTemp,Display,TEXT("LEMURIA contact on the return"));
    }
    ResponseFrame=W.Sound->ResponseSample();
    if(InWorks)Vane->SetWorldTransform(Deflection(ResponseFrame));
}

void FSkiff::CourtSound()
{
    const auto P=W.Eye*.01;
    const auto A=FWeir::Local(P.X,P.Y);
    const double Distance=FMath::Sqrt(FMath::Square(A.X+10.)+FMath::Square(A.Y-4.9)+FMath::Square(P.Z+16.));
    const double Fall=(1.-FBoard::Ease(4.,25.,Distance))*WaterAudio;
    const double Inside=Court.Inside?FBoard::Ease(-3.,8.,A.X):0.;
    const double Air=Inside*FBoard::Ease(72.,74.,A.X)*(1.-WaterAudio);
    const double Pipes=FBoard::Ease(-14.,3.,A.X)*(1.-FBoard::Ease(42.,79.,A.X))*(1.-FBoard::Ease(4.,19.,FMath::Abs(A.Y)));
    const FVector Offset=(AtWeir(A.X<0.?-10.:34.,4.7,-1.75)-W.Eye).GetSafeNormal();
    const double Bias=FVector::DotProduct(W.View.Quaternion().GetAxisY(),Offset);
    W.Sound->Refuge(Fall,Pipes*WaterAudio,Inside,Air,Bias);
}

void FSkiff::DescribeCourt(FJsonObject& Out) const
{
    if(!Swimming() && !Crew.Bearing)return;
    const auto P=W.Eye*.01;const auto A=FWeir::Local(P.X,P.Y);
    if(Crew.Bearing && On())Out.SetStringField(TEXT("objective"),TEXT("Follow the second bearing from the dark cut."));
    if(!Swimming() || !Lemuria::FRefuge::Near(Swimmer))return;
    Out.SetBoolField(TEXT("inside"),Court.Inside);Out.SetBoolField(TEXT("standing"),Court.Standing());
    Out.SetNumberField(TEXT("chain"),A.X);Out.SetNumberField(TEXT("across"),A.Y);
    Out.SetNumberField(TEXT("line_stop"),Court.Target);Out.SetNumberField(TEXT("mask_lift"),MaskLift);
    Out.SetNumberField(TEXT("outer"),Court.Gate.Raise[0]);Out.SetNumberField(TEXT("inner"),Court.Gate.Raise[1]);
    Out.SetNumberField(TEXT("head"),Court.Gate.Head);
    const bool GardenZone=Court.Standing() && A.X>99.2;
    if(GardenZone)
    {
        Out.SetBoolField(TEXT("garden"),true);
        Out.SetBoolField(TEXT("garden_available"),GardenBody && GardenFlowMaterial && GardenSaltMaterial);
        Out.SetStringField(TEXT("garden_state"),UTF8_TO_TCHAR(DryGardenLogic.StateName()));
        Out.SetStringField(TEXT("garden_objective"),UTF8_TO_TCHAR(DryGardenLogic.Objective()));
        Out.SetNumberField(TEXT("garden_flow"),DryGardenLogic.Flow());
        Out.SetNumberField(TEXT("garden_progress"),DryGardenLogic.Progress());
        Out.SetBoolField(TEXT("garden_busy"),DryGardenLogic.Busy());
        Out.SetStringField(TEXT("garden_handle"),DryGardenLogic.Busy()?DryGardenLogic.Handle()==Lemuria::EDryGardenHandle::Bypass?TEXT("bypass"):TEXT("sluice"):TEXT(""));
        Out.SetStringField(TEXT("garden_refusal"),UTF8_TO_TCHAR(DryGardenLogic.LastRefusal()));
    }
    if(Court.Standing() && A.X>96.)
    {
        Out.SetBoolField(TEXT("answered"),Receiver.Heard);
        Out.SetNumberField(TEXT("vane"),Lemuria::FContactDial::Angle(ResponseFrame));
    }
    Out.SetStringField(TEXT("objective"),GardenZone && GardenBody?UTF8_TO_TCHAR(DryGardenLogic.Objective()):GardenZone?TEXT("Dry Garden package unavailable; the return remains playable."):Court.Standing()?TEXT("Listen at the far return."):Court.Inside?
        (A.X<21.?TEXT("Check the pale replacements to the left."):TEXT("Follow the paired channels.")):TEXT("Find the change in the falling sand."));
}

void FSkiff::RecordCourt(FString& Rows,int32 Frame) const
{
    const auto& G=Court.Gate;const auto P=W.Eye*.01;
    const auto A=FWeir::Local(P.X,P.Y);
    Rows+=FString::Printf(TEXT("%d,%.5f,%.5f,%.5f,%d,%d,%d,%d,%.6f,%.7f,%.7f,%.7f,%d,%d,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f"),
        Frame,A.X,A.Y,P.Z-FWeir::Level,int(Court.Inside),Court.Target,int(Court.Reverse),int(Court.Standing()),Court.Support,
        G.Raise[0],G.Raise[1],G.Head,int(G.Phase),Court.Touch,Court.GripTime,HandleGap,MaskLift,LampPower,TrimPitch,Court.Pressure(Swimmer));
    Rows+=FString::Printf(TEXT(",%d,%d,%d,%d,%.7f,%.7f"),int(!CrankGrip->bHiddenInGame),
        int(!Boot[0]->bHiddenInGame),int(!Boot[1]->bHiddenInGame),
        int(!Loose[0]->bHiddenInGame)+int(!Loose[1]->bHiddenInGame),GripGap(),Stowage);
    // Read back the applied component, not the requested deflection.
    const auto Seat=DialAxis();const auto& Needle=Vane->GetComponentTransform();
    const auto Rotation=Seat.GetRotation().Inverse()*Needle.GetRotation();
    const double Sine=FVector::DotProduct(FVector(Rotation.X,Rotation.Y,Rotation.Z),DialNormal);
    const double Degrees=FMath::UnwindDegrees(2.*FMath::RadiansToDegrees(FMath::Atan2(Sine,Rotation.W)));
    Rows+=FString::Printf(TEXT(",%d,%d,%.5f,%.6f"),int(!Pickup->bHiddenInGame && !Vane->bHiddenInGame),
        ResponseFrame,Degrees,10.*FVector::Distance(Seat.GetLocation(),Needle.GetLocation()));
    // Sample the applied material, not the swimmer's requested position.
    const auto Ring=StillWater->K2_GetVectorParameterValue(WaveKeys[(Ripples.Next+3)%4]);
    Rows+=FString::Printf(TEXT(",%.6f,%.6f,%.6f"),Ring.R,Ring.G,Ring.B);
    // Verify the visible mesh and the actual seat independently of the
    // easing clock, including the release with the handle already rotated.
    int32 Visible=CrankGrip->bHiddenInGame?0:4;
    for(int32 I=0;I<3;++I)if(!Folding[I]->bHiddenInGame)Visible=Visible?-1:I+1;
    double Roll=0.,Along=0.,Across=0.,Angle=0.;
    if(Court.Touch>=0)
    {
        const auto& Pull=Toggle[Court.Touch]->GetComponentTransform();
        Roll=Pull.Rotator().Roll;
        if(Visible>0)
        {
            const auto& Palm=(Visible==4?CrankGrip:Folding[Visible-1])->GetComponentTransform();
            const auto Basis=PullBasis(Pull);
            const auto Shift=10.*Basis.UnrotateVector(Palm.GetLocation()-Pull.TransformPosition(CrankWrist));
            Along=-Shift.X;Across=FMath::Sqrt(Shift.Y*Shift.Y+Shift.Z*Shift.Z);
            Angle=FMath::RadiansToDegrees(Palm.GetRotation().AngularDistance(Basis));
            if(!Palm.GetScale3D().Equals(FVector(1.,-1.,1.),1.e-5))Visible=-1;
        }
    }
    Rows+=FString::Printf(TEXT(",%d,%.6f,%.6f,%.6f,%.6f"),Visible,Roll,Along,Across,Angle);
}

bool FSkiff::RehearseCourt()
{
    if(!RehearsePass())return false;
    const auto B=FWeir::Berth();
    Crew.Hull.X=B.X-.83;Crew.Hull.Y=B.Y+.49;Crew.Hull.Yaw=-2.71;Crew.Bearing=true;
    PreviousYaw=Crew.Hull.Yaw;
    W.Aim=W.View=FRotator(-24.,FMath::RadiansToDegrees(Crew.Hull.Yaw)+90.,0.);
    const auto Root=FrameAtSea().TransformPosition(FVector(Crew.X,Crew.Y,Crew.Z));
    W.SetActorLocation(Root);W.Ground=Root.Z;W.Eye=Root+FVector(0,0,159.);
    return ClearDrop();
}
