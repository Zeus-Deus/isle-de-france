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
    FTransform GardenSpindle(int32 Id,double Roll)
    {
        using G=Lemuria::FGardenPlan;
        return FTransform(FRotator(0.,FWeir::Heading+180.,Roll),AtWeir(G::GripX,G::GripY(Id),G::GripZ));
    }
    FTransform Suspension(double Rise)
    {
        const double Foot=2.55+Rise;
        return FTransform(FRotator(0.,FWeir::Heading,0.),AtWeir(0.,0.,Foot),FVector(1.,1.,5.48-Foot));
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
    // Both openings are cut into the preceding room. A failed mount must
    // leave a real surface behind the arch, independent of the missing kit.
    // Use the stop already required by the two submerged locks.
    const auto ShutPort=[&Mount](double X,double Y,double Yaw)
    {
        const FTransform Closed(FRotator(0.,FWeir::Heading+Yaw,0.),AtWeir(X,Y,0.));
        return Mount(TEXT("SM_Sluice"),Closed)!=nullptr;
    };
    if(PrepareGarden())
    {
        // Cool spill from the upper race; a smaller, warmer return from
        // the repaired clay liners. Neither light follows the player.
        Bounce(98.39,1.38,4.61,6350,802,77,Air,true);
        Bounce(97.73,-5.27,3.38,3130,635,55,Clay,true);
        Bounce(101.61,-2.14,3.08,1830,468,49,Air,true);
        Shelf.Branch.Street=PrepareIntake();
        if(Shelf.Branch.Street)
        {
            // Light returned from the still under the ridge, then long
            // intervals of shade. Keep the near page out of the hot spot.
            // One lamp does the work over the scale. A hand's breadth across,
            // so the lips, wet edges and tools have a shadow side.
            Bounce(104.14,-5.61,4.17,2450,686,71,Air,true);
            Bounce(104.58,-6.36,3.02,5200,640,8,FLinearColor(1.f,.79,.55),true);
            Bounce(106.31,-2.11,4.08,2490,593,52,Clay,true);
            Bounce(104.96,2.44,4.39,3310,642,88,Air,true);
            Bounce(106.44,7.96,3.24,1570,526,51,Clay,true);
            if(Shelf.Branch.Freight)
            {
                // Cool light from the turn, then reflected heat under the
                // drying hoods. Keep the slab between the two light paths.
                Bounce(109.16,7.86,2.52,935,457,36,Air,true);
                Bounce(109.71,2.34,.08,1040,423,25,Clay,true);
                Bounce(107.19,-2.41,-1.49,1170,496,41,Air,true);
                Bounce(104.17,-6.34,-1.66,722,415,28,Clay,true);
                Bounce(104.89,2.25,-1.52,780,427,33,Air,true);
                Bounce(105.41,6.78,-1.53,921,433,24,Clay,true);
            }
        }
        else if(!ShutPort(102.59,-6.32,0.) || !ShutPort(102.59,-2.,0.))return false;
    }
    else if(!ShutPort(98.25,3.54,-90.))return false;
    return true;
}

bool FSkiff::PrepareGarden()
{
    // Fail closed as a unit. The original stair and listening route do not
    // depend on this branch, even on an installation missing a package.
    Shelf.Branch={};
    GardenBody=T.Piece(TEXT("SM_DryGardenBody"));
    GardenTools=T.Piece(TEXT("SM_DryGardenTools"));
    GardenChannel=T.Piece(TEXT("SM_DryGardenChannel"));
    GardenFlow=T.Piece(TEXT("SM_DryGardenFlow"));
    GardenSalt=T.Piece(TEXT("SM_DryGardenSalt"));
    GardenStreet=T.Piece(TEXT("SM_DryGardenStreet"));
    GardenShutter=T.Piece(TEXT("SM_DryGardenShutter"));
    GardenLift=T.Piece(TEXT("SM_DryGardenLift"));
    for(auto& Part:GardenHandle)Part=T.Piece(TEXT("SM_DryGardenHandle"));
    const auto Abandon=[this]()
    {
        for(auto** Slot:{&GardenBody,&GardenTools,&GardenChannel,&GardenFlow,&GardenSalt,
                         &GardenStreet,&GardenShutter,&GardenLift,&GardenHandle[0],&GardenHandle[1]})
        {
            if(*Slot)(*Slot)->DestroyComponent();
            *Slot=nullptr;
        }
        GardenMaterial=nullptr;
        UE_LOG(LogTemp,Warning,TEXT("LEMURIA dry garden assets unavailable; return remains playable"));
        return false;
    };
    for(auto* Part:{GardenBody,GardenTools,GardenShutter,GardenLift,GardenHandle[0],GardenHandle[1]})
        if(!Part || !Part->GetMaterial(0) || Part->GetMaterial(0)->GetName()!=TEXT("M_Spillway"))return Abandon();
    for(auto* Part:{GardenChannel,GardenFlow,GardenStreet,GardenSalt})
        if(!Part || !Part->GetMaterial(0) || Part->GetMaterial(0)->GetName()!=TEXT("M_DryGarden"))return Abandon();
    GardenMaterial=GardenChannel->CreateDynamicMaterialInstance(0);
    float Initial=0.f;
    if(!GardenMaterial || !GardenMaterial->GetScalarParameterValue(TEXT("Flow"),Initial) ||
       !GardenMaterial->GetScalarParameterValue(TEXT("Salt"),Initial))return Abandon();
    for(auto* Part:{GardenFlow,GardenStreet,GardenSalt})Part->SetMaterial(0,GardenMaterial);
    for(auto* Part:{GardenFlow,GardenStreet})Part->SetCastShadow(false);
    for(auto* Part:{GardenBody,GardenTools,GardenChannel,GardenFlow,GardenSalt,GardenStreet,GardenShutter})
        Part->SetWorldTransform(SeatAt(0.,0.,0.));
    for(int32 I=0;I<2;++I)GardenHandle[I]->SetWorldTransform(GardenSpindle(I,0.));
    GardenLift->SetWorldTransform(Suspension(0.));
    Shelf.Branch.Available=true;
    return true;
}

void FSkiff::GardenVisibility(bool Show)
{
    if(!Shelf.Branch.Available || Show==GardenShown)return;
    GardenShown=Show;
    for(auto* Part:{GardenBody,GardenTools,GardenChannel,GardenShutter,GardenLift,GardenStreet,GardenFlow,GardenSalt,
                    GardenHandle[0],GardenHandle[1]})Part->SetHiddenInGame(!Show);
}

bool FSkiff::UseGarden()
{
    const auto P=FWeir::Local(Swimmer.X,Swimmer.Y);
    const int32 Id=FMath::Abs(P.Y-Lemuria::FGardenPlan::GripY(0))<FMath::Abs(P.Y-Lemuria::FGardenPlan::GripY(1))?0:1;
    const auto& Pull=GardenHandle[Id]->GetComponentTransform();
    const FVector To=Pull.GetLocation()-W.Eye;
    const double Facing=FVector::DotProduct(W.View.Vector(),To.GetSafeNormal());
    const FVector Shoulder=T.Arms[0].Sleeve->GetComponentLocation();
    const double Span=FVector::Distance(Shoulder,Pull.TransformPosition(CrankWrist));
    const bool Contact=HasTools() && GardenShown && MaskLift==1. && !Swimmer.Wet &&
        !Court.Following() && Swimmer.Effort<.24 && Span>25. && Span<62. &&
        Pull.InverseTransformPosition(W.Eye).X< -8.;
    return DryGardenLogic.Begin(Lemuria::EDryGardenHandle(Id),float(To.Size()*.01),float(Facing),Contact);
}

void FSkiff::GardenPose(double Dt)
{
    if(!Shelf.Branch.Available)return;
    const bool Show=InWorks && Swimming() && Court.Inside && FWeir::Local(Swimmer.X,Swimmer.Y).X>64.;
    const bool First=Show && !GardenShown;
    GardenVisibility(Show);
    if(!Show)return;
    // Read the previous draw's applied finger transforms BEFORE advancing
    // the barrel. Grip samples straddle the load by one maximum player tick.
    const bool Winding=DryGardenLogic.Busy();
    const double Gap=Winding?GripGap():-1.;
    const auto Was=DryGardenLogic.State();
    const double Before=DryGardenLogic.Age();
    const double Height=DryGardenLogic.Lift();
    DryGardenLogic.Tick(Dt,Gap>=0. && Gap<.12);
    if(W.Sound && Before<Lemuria::FPullHand::Wind && DryGardenLogic.Age()>=Lemuria::FPullHand::Wind)
        W.Sound->Rill.Trip();
    if(Was!=DryGardenLogic.State() && W.Field)
    {
        W.Field->StoryState().SetGardenState(DryGardenLogic.State());
        W.Field->PersistStory();
    }
    for(int32 I=0;I<2;++I)
    {
        const auto Id=Lemuria::EDryGardenHandle(I);
        const double Current=GardenHandle[I]->GetComponentRotation().Roll;
        const double Next=First?DryGardenLogic.Angle(Id):DryGardenLogic.Spindle(Id,Current,Dt);
        if(!FMath::IsNearlyEqual(Current,Next,.00001))
            GardenHandle[I]->SetWorldTransform(GardenSpindle(I,Next));
    }
    const double Drained=DryGardenLogic.Drawdown();
    if(First || Height!=DryGardenLogic.Lift() || (!Shelf.Branch.LowWater && Drained>0.))
    {
        GardenShutter->SetWorldTransform(SeatAt(0.,0.,DryGardenLogic.Lift()));
        GardenLift->SetWorldTransform(Suspension(DryGardenLogic.Lift()));
        GardenStreet->SetWorldTransform(SeatAt(0.,0.,-Drained));
        GardenStreet->SetHiddenInGame(Drained>.23);
        Shelf.Branch.LowWater=DryGardenLogic.LowWater();
    }
    const double PriorWet=GardenWet,PriorCrust=GardenCrust;
    GardenWet=FMath::FInterpConstantTo(GardenWet,double(DryGardenLogic.Flow()),Dt,.47);
    GardenCrust=FMath::FInterpConstantTo(GardenCrust,DryGardenLogic.State()==Lemuria::EDryGardenState::Salted?1.:0.,Dt,.20);
    if(First || PriorWet!=GardenWet)
    {
        GardenMaterial->SetScalarParameterValue(TEXT("Flow"),float(GardenWet));
        GardenFlow->SetWorldTransform(SeatAt(0.,0.,-.024*(1.-FMath::Min(1.,GardenWet/.62))));
        GardenFlow->SetHiddenInGame(GardenWet<=.01);
    }
    if(First || PriorCrust!=GardenCrust)
    {
        GardenMaterial->SetScalarParameterValue(TEXT("Salt"),float(GardenCrust));
        GardenSalt->SetWorldTransform(SeatAt(0.,0.,-.075*(1.-GardenCrust)));
        GardenSalt->SetHiddenInGame(GardenCrust<=.01);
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
        {87.9,-2.1,1.94,68.,-10.},{100.03,5.62,1.94,27.,-13.},{85.9,-2.1,1.64,182.,-18.},
        {98.25,4.27,1.94,-90.,-10.},{98.17,1.24,1.94,157.,-38.},{98.54,-3.04,1.94,-144.,-23.}};
    const auto& P=Places[FMath::Clamp(At/4,0,int32(UE_ARRAY_COUNT(Places))-1)];
    SetWorks(true);GardenVisibility(At>=48);HideGrips();Fins(false);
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
    if(!Court.Inside || (A.X<80.36 && !Lemuria::FGlassRow::Beside(A.X,A.Y)))
    {OnStair=false;DryStep=0.;return;}
    if(!OnStair){QuayGait=Lemuria::FQuay();OnStair=true;}
    const double U=FWeir::Cos*S.U+FWeir::Sin*S.V;
    const double V=FWeir::Cos*S.V-FWeir::Sin*S.U;
    const double Speed=100.*FMath::Sqrt(U*U+V*V),Course=TrimYaw-FWeir::Heading,EyeUp=100.*(S.Z-FWeir::Level);
    int32 Landing;
    const double Went=QuayGait.Loaded?FMath::Sqrt(FMath::Square(100.*A.X-QuayGait.LastX)+FMath::Square(100.*A.Y-QuayGait.LastY)):0.;
    const double Covered=Dash.Cover(Went,Dt);
    if(QuayGait.Loaded && Court.Hurry && Court.Standing() && Dt>0. && Lemuria::FSprint::Wanted(Dash.On,FMath::Min(Speed,Covered)))
    {
        const double X=100.*A.X,Y=100.*A.Y,Dx=100.*U/Speed,Dy=100.*V/Speed,Side=FMath::DegreesToRadians(Course);
        const auto* Shoe=QuayGait.Boot;
        if(!Dash.On)Dash.Start(Shoe[0].X,Shoe[0].Y,Shoe[1].X,Shoe[1].Y,Dx,Dy,Speed);
        Landing=Dash.Step(X,Y,Dx,Dy,-FMath::Sin(Side),FMath::Cos(Side),Went,Speed,Dt);
        QuayGait.Run(Dash,X,Y,Course,Dt,EyeUp);
    }
    else
    {
        Dash.Rest(Dt);QuayGait.Heel[0]=QuayGait.Heel[1]=0.;
        Landing=QuayGait.Tick(100.*A.X,100.*A.Y,Course,100.*U,100.*V,Dt,EyeUp);
    }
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
    const FQuat Q=FRotator(-QuayGait.Heel[Id],FWeir::Heading+Foot.Yaw,0.).Quaternion();
    const auto At=AtWeir(.01*Foot.X,.01*Foot.Y,.01*Foot.Z)+Q.GetAxisZ()*10.;
    Ankle=FMath::Lerp(Ankle,At,Court.Support);
    Shoe=FQuat::Slerp(Shoe,Q,Court.Support);
    Planted=Court.Support>=1. && !Foot.Moving;
    TreadLift=Court.Support*FMath::Max(0.,Foot.Z-QuayGait.Ground(Foot.X,Foot.Y));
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

const UStaticMeshComponent* FSkiff::LoadedHandle() const
{
    if(DryGardenLogic.Busy())return GardenHandle[int(DryGardenLogic.Handle())];
    return Court.Touch>=0 && Court.GripTime>0.?Toggle[Court.Touch]:nullptr;
}

void FSkiff::GateHand(FVector& Wrist,FQuat& Hand,FVector& Shoulder)
{
    const auto* Lever=LoadedHandle();if(!Lever)return;
    using FHand=Lemuria::FPullHand;
    const double Age=DryGardenLogic.Busy()?DryGardenLogic.Age():FHand::End-Court.GripTime;
    const auto Beat=FHand::Pose(Age);
    const double Reach=FBoard::Ease(0.,FHand::Arrive,Age)*(1.-FBoard::Ease(FHand::Free,FHand::End,Age));
    const auto Pull=Lever->GetComponentTransform();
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
    const auto* Lever=LoadedHandle();
    if(!Clasped || !Lever || (W.VisibleArms && CrankGrip->bHiddenInGame))return -1.;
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
    const auto& Pull=Lever->GetComponentTransform();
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
    const bool Row=Court.Inside && Lemuria::FGlassRow::Here(A.X,A.Y,P.Z-FWeir::Level);
    const bool InPool=Swimming() && Court.Inside && !Row && A.X>71. && A.X<89.;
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
    const bool Clear=Court.Inside && !Court.Resealing && (Row || A.X>73.1) && !Swimmer.Wet && P.Z>Swimmer.Surface+.072;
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
    const bool Row=Lemuria::FGlassRow::Here(A.X,A.Y,P.Z-FWeir::Level);
    const double Air=Inside*(Row?1.:FBoard::Ease(72.,74.,A.X))*(1.-WaterAudio);
    const double Pipes=FBoard::Ease(-14.,3.,A.X)*(1.-FBoard::Ease(42.,79.,A.X))*(1.-FBoard::Ease(4.,19.,FMath::Abs(A.Y)));
    const FVector Offset=(AtWeir(A.X<0.?-10.:34.,4.7,-1.75)-W.Eye).GetSafeNormal();
    const double Bias=FVector::DotProduct(W.View.Quaternion().GetAxisY(),Offset);
    W.Sound->Refuge(Fall,Pipes*WaterAudio,Inside,Air,Bias);
    const bool Working=GardenShown && !Row && Air>0.;
    const FVector Spill=AtWeir(97.29,FMath::Clamp(A.Y,-5.62,2.38),.69)-W.Eye;
    const FVector Outlet=AtWeir(99.93,-2.,.40)-W.Eye;
    const double Drain=Working && DryGardenLogic.Lift()<2.49?DryGardenLogic.Drawdown()/.27:0.;
    const double D=Working?1.-FBoard::Ease(3.2,8.2,Spill.Size()*.01):0.;
    const double Side=FVector::DotProduct(W.View.Quaternion().GetAxisY(),(Drain>.22?Outlet:Spill).GetSafeNormal());
    W.Sound->Rill.Aim(float(GardenWet*D),float(Drain/(1.+.004*Outlet.Size())),float(Side));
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
    const auto Place=FWeir::Local(Swimmer.X,Swimmer.Y);
    if(Court.Standing() && Shelf.Branch.OpenRow() && Lemuria::FGlassRow::Here(Place.X,Place.Y,Swimmer.Z-FWeir::Level))
    {
        Out.SetBoolField(TEXT("glass_row"),true);
        Out.SetNumberField(TEXT("local_x"),Place.X);Out.SetNumberField(TEXT("local_y"),Place.Y);
        Out.SetBoolField(TEXT("booted"),OnStair && Stowage==1. && !Boot[0]->bHiddenInGame && !Boot[1]->bHiddenInGame);
        Out.SetStringField(TEXT("objective"),Place.X>102.22?TEXT("The stair doubles back above the wash."):
                           Place.X>95.?TEXT("Flour has settled in the joints between the stones."):
                           Place.X>57.6?TEXT("The middle arch has worn through two sets of flags."):
                           TEXT("There is a way through to the other side of the counters."));
        return;
    }
    const bool GardenZone=Court.Standing() && Lemuria::FGardenPlan::Beyond(Place.X,Place.Y);
    if(Court.Standing() && Place.X>96.)
    {
        Out.SetBoolField(TEXT("garden"),GardenZone);
        Out.SetBoolField(TEXT("garden_available"),Shelf.Branch.Available);
        Out.SetNumberField(TEXT("local_x"),Place.X);Out.SetNumberField(TEXT("local_y"),Place.Y);
        Out.SetStringField(TEXT("garden_state"),UTF8_TO_TCHAR(DryGardenLogic.StateName()));
        Out.SetStringField(TEXT("garden_objective"),UTF8_TO_TCHAR(DryGardenLogic.Objective()));
        Out.SetNumberField(TEXT("garden_flow"),DryGardenLogic.Flow());
        Out.SetNumberField(TEXT("garden_progress"),DryGardenLogic.Progress());
        Out.SetBoolField(TEXT("garden_busy"),DryGardenLogic.Busy());
        Out.SetStringField(TEXT("garden_handle"),DryGardenLogic.Busy()?DryGardenLogic.Handle()==Lemuria::EDryGardenHandle::Bypass?TEXT("bypass"):TEXT("sluice"):TEXT(""));
        Out.SetStringField(TEXT("garden_refusal"),UTF8_TO_TCHAR(DryGardenLogic.LastRefusal()));
        if(Shelf.Branch.Available)
        {
            const auto* Lever=GardenHandle[int(DryGardenLogic.Handle())];
            const double Gap=DryGardenLogic.Busy()?GripGap():-1.;
            Out.SetBoolField(TEXT("garden_held"),Gap>=0.);
            Out.SetNumberField(TEXT("garden_gap_mm"),Gap<0.?-1.:10.*Gap);
            Out.SetNumberField(TEXT("garden_angle"),Lever->GetComponentRotation().Roll);
            Out.SetBoolField(TEXT("garden_crossing"),Shelf.Branch.LowWater);
            Out.SetNumberField(TEXT("garden_lift"),GardenShutter->GetComponentLocation().Z*.01-FWeir::Level);
            Out.SetNumberField(TEXT("garden_span"),GardenLift->GetComponentScale().Z);
            Out.SetNumberField(TEXT("garden_water"),.518+GardenStreet->GetComponentLocation().Z*.01-FWeir::Level);
            Out.SetNumberField(TEXT("garden_wet"),GardenMaterial->K2_GetScalarParameterValue(TEXT("Flow")));
            Out.SetNumberField(TEXT("garden_crust"),GardenMaterial->K2_GetScalarParameterValue(TEXT("Salt")));
        }
        Out.SetBoolField(TEXT("answered"),Receiver.Heard);
        Out.SetNumberField(TEXT("vane"),Lemuria::FContactDial::Angle(ResponseFrame));
    }
    const bool Return=Court.Standing() && Place.X>96. && !GardenZone;
    Out.SetStringField(TEXT("objective"),GardenZone?UTF8_TO_TCHAR(DryGardenLogic.Objective()):
        Return && !Shelf.Branch.Available?TEXT("Dry Garden package unavailable; the return remains playable."):
        Return && Receiver.Heard?TEXT("The answer came from behind you. Look for three cuts on the arch."):Court.Standing()?TEXT("Listen at the far return."):Court.Inside?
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

bool FSkiff::RehearseCity(double X,double Y,double Yaw,double Level)
{
    // Recorder and test map only: a start on dry paving, already through both gates. The
    // shift is mid-morning, not waiting for a visitor. Nothing is saved,
    // answered or witnessed here; walk on with the ordinary controls.
    if(!Shelf.Branch.OpenRow())return false;
    const auto B=FWeir::Berth();
    Crew.Hull.X=B.X-.83;Crew.Hull.Y=B.Y+.49;Crew.Hull.Yaw=-2.71;Crew.Bearing=true;
    PreviousYaw=Crew.Hull.Yaw;
    Crew.Kit.Time=Crew.Kit.Aim=Lemuria::FOutfit::Length;
    Court.Gate.Phase=Lemuria::FSluice::EPhase::Inner;Court.Gate.Raise[1]=1.;
    Court.Gate.Head=1.;Court.Gate.Downstream=true;
    const double Eye=Lemuria::FOverhang::WalkEye(X,Y,Level);
    if(!Shelf.Free(X,Y,Eye,true,Court.Gate))return false;
    const auto P=FWeir::World(X,Y);
    const double Ground=FWeir::Level+Lemuria::FOverhang::Floor(X,Y,Eye);
    if(!Swimmer.Enter(P.X,P.Y,FWeir::Level+Eye,-Ground,true,Lemuria::FRefuge::Surface(X,Y,0.)))return false;
    Court.Inside=true;Court.Support=1.;
    Swimmer.Time=Swimmer.Trim=1.;Aquatic=1.;MaskLift=1.;TrimYaw=FWeir::Heading+Yaw;
    W.Field->StoryState().Shift.Tick(41.,DryGardenLogic.State(),true);
    W.SetActorLocation(FVector(P.X,P.Y,Ground)*100.);W.Ground=100.*Ground;
    W.Eye=FVector(P.X,P.Y,FWeir::Level+Eye)*100.;W.Aim=W.View=FRotator(-7.,TrimYaw,0.);
    W.FlatVelocity=FVector::ZeroVector;W.Pace=W.Stride=W.Crouch=0.;
    return true;
}
