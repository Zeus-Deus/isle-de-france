#include "Skiff.h"
#include "BeachWalker.h"
#include "BeachRecorder.h"
#include "Fieldwork.h"
#include "IntakeCrew.h"
#include "FreightWorks.h"
#include "ShoreSound.h"
#include "Spur.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Math/RotationMatrix.h"

namespace
{
    using FWeir=Lemuria::FWeir;
    using FSight=Lemuria::FRunSight;
    using FTap=Lemuria::FKnock;
    using EPlate=Lemuria::FLedger::EPlate;
    using EShare=Lemuria::EShare;
    constexpr double Mouth[]={-6.197,-5.854,-5.511,-5.168};
    const TCHAR* const Duties[]={TEXT("kitchen"),TEXT("ward"),TEXT("beds"),TEXT("menders")};
    const TCHAR* const Tasks[]={TEXT("sorting"),TEXT("binding"),TEXT("lifting"),TEXT("carrying"),
                                TEXT("unloading"),TEXT("releasing"),TEXT("returning")};
    const TCHAR* const Plates[]={TEXT(""),TEXT("gauge"),TEXT("filter"),TEXT("public"),TEXT("seal")};

    FVector Location(double X,double Y,double Z)
    {
        const auto XY=FWeir::World(X,Y);
        return FVector(XY.X,XY.Y,Z+FWeir::Level)*100.;
    }
    FTransform Placed(double X=0.,double Y=0.,double Z=0.,double Pitch=0.)
    {
        return FTransform(FRotator(Pitch,FWeir::Heading,0.),Location(X,Y,Z));
    }
    FVector Centimetres(FTap::FPoint V){return {V.X,V.Y,V.Z};}
    FTransform Seat(const FTransform& Sheet)
    {
        const auto Q=Sheet.GetRotation()*FRotator(FTap::PadPitch-90.,0.,0.).Quaternion();
        const FVector Mirror(1.,-1.,1.);
        const auto Wrist=Sheet.TransformPosition(Centimetres(FTap::Pin))-Q.RotateVector(Centimetres(FTap::Tip)*Mirror);
        return FTransform(Q,Wrist,Mirror);
    }
}

struct FIntakeWorks
{
    TArray<UStaticMeshComponent*> Fixtures;
    UStaticMeshComponent *Side=nullptr,*Bowl=nullptr,*Reed=nullptr,*Fork=nullptr;
    UStaticMeshComponent *Upper=nullptr,*Straight=nullptr,*Turned=nullptr,*Pools[4]={},*Sheets[2]={};
    UMaterialInstanceDynamic *Ripples[4]={},*Pond=nullptr,*Pages[2]={};
    FIntakeCrew Workers;
    FFreightWorks Freight;
    bool Shown=false,Visited=false,AtScale=false;
    double LastContact=-1.;
    int32 Read=-1;

    void Display(bool Show)
    {
        if(Show==Shown)return;
        Shown=Show;
        for(auto* Part:Fixtures)Part->SetHiddenInGame(!Show);
        if(!Show){Workers.Hide();Freight.Hide();}
    }
    void Set(const Lemuria::FShares& Water,const FTap& Hand,double Lift)
    {
        Side->SetWorldTransform(Placed(0.,1.66*Lift/2.49));
        const double Depth=Water.Bowl();
        Bowl->SetWorldTransform(Placed(0.,0.,-.212*Depth));
        Reed->SetWorldTransform(Placed(0.,0.,-.154*Depth));
        Fork->SetWorldTransform(Placed(105.536,Mouth[3],1.176,Water.Fork()));
        Pond->SetScalarParameterValue(TEXT("Sink"),float(Depth));
        Pond->SetScalarParameterValue(TEXT("Strike"),float(FMath::Max(Water.Flux()*.21,Water.Landed()?Depth:0.)));
        const double Y=Mouth[Water.Index()];
        Upper->SetWorldTransform(Placed(0.,Y));Straight->SetWorldTransform(Placed(0.,Y));
        Upper->SetHiddenInGame(!Water.Flowing());
        Straight->SetHiddenInGame(!Water.Flowing() || Water.Diverting());
        Turned->SetHiddenInGame(!Water.Flowing() || !Water.Diverting());
        for(int32 I=0;I<4;++I)
        {
            Pools[I]->SetWorldTransform(Placed(0.,Mouth[I],Water.Fluid(EShare(I))));
            Ripples[I]->SetScalarParameterValue(TEXT("Strike"),float(Water.Stir(EShare(I))));
        }
        for(int32 I=0;I<2;++I)
        {
            const auto& R=Hand.Roll[I];
            Pages[I]->SetScalarParameterValue(TEXT("Leaf"),float(R.To));
            Pages[I]->SetScalarParameterValue(TEXT("LastLeaf"),float(R.From));
            Pages[I]->SetScalarParameterValue(TEXT("Feed"),float(R.Feed()));
            Pages[I]->SetScalarParameterValue(TEXT("Select"),float(R.Selection()));
        }
    }
};

bool FSkiff::PrepareIntake()
{
    auto Set=MakeShared<FIntakeWorks>();
    const auto Abandon=[&]()
    {
        Set->Workers.Release();
        for(auto* Part:Set->Fixtures)Part->DestroyComponent();
        UE_LOG(LogTemp,Warning,TEXT("LEMURIA incomplete measuring street; return and garden remain available"));
        return false;
    };
    const auto Mount=[&](const TCHAR* Name,const TCHAR* Finish,const FTransform& Frame)
    {
        auto* Part=T.Piece(Name);
        if(Part)
        {
            Set->Fixtures.Add(Part);
            if(!Part->GetMaterial(0) || Part->GetMaterial(0)->GetName()!=Finish)return (UStaticMeshComponent*)nullptr;
            Part->SetWorldTransform(Frame);
        }
        return Part;
    };
    const auto Stonework=[&](const TCHAR* Name){return Mount(Name,TEXT("M_Spillway"),Placed());};
    const auto Water=[&](const TCHAR* Name)
    {
        auto* Part=Mount(Name,TEXT("M_MeterWater"),Placed());
        if(Part)Part->SetCastShadow(false);
        return Part;
    };
    for(auto* Name:{TEXT("SM_MeasureStreet"),TEXT("SM_Headworks"),TEXT("SM_Clockwork")})
        if(!Stonework(Name))return Abandon();
    Set->Side=Stonework(TEXT("SM_SideDraw"));Set->Bowl=Stonework(TEXT("SM_Charge"));
    Set->Reed=Stonework(TEXT("SM_Reed"));Set->Fork=Stonework(TEXT("SM_Flap"));
    Set->Upper=Water(TEXT("SM_Chute"));Set->Straight=Water(TEXT("SM_Runout"));Set->Turned=Water(TEXT("SM_Filch"));
    auto* Pool=Water(TEXT("SM_GaugePond"));
    if(!Pool || !Set->Bowl || !Set->Reed || !Set->Fork || !Set->Side || !Set->Upper || !Set->Straight || !Set->Turned)return Abandon();
    float Initial=0.f;
    Set->Pond=Pool->CreateDynamicMaterialInstance(0);
    if(!Set->Pond || !Set->Pond->GetScalarParameterValue(TEXT("Sink"),Initial) ||
       !Set->Pond->GetScalarParameterValue(TEXT("Strike"),Initial))return Abandon();
    for(int32 I=0;I<4;++I)
    {
        auto* Basin=Water(TEXT("SM_Sump"));if(!Basin)return Abandon();
        Set->Pools[I]=Basin;Set->Ripples[I]=Basin->CreateDynamicMaterialInstance(0);
        if(!Set->Ripples[I] || !Set->Ripples[I]->GetScalarParameterValue(TEXT("Strike"),Initial))return Abandon();
    }
    for(int32 I=0;I<2;++I)
    {
        const auto PageFrame=Placed(FSight::X,FSight::Y(I),FSight::Z,-FSight::Tilt);
        auto* Press=Mount(TEXT("SM_Carbon"),TEXT("M_Carbon"),PageFrame);
        if(!Press || !Mount(TEXT("SM_CarbonStand"),TEXT("M_SurveyMetal"),Placed(FSight::X,FSight::Y(I),FSight::Z)))return Abandon();
        Set->Sheets[I]=Press;
        auto* Page=Press->CreateDynamicMaterialInstance(0);if(!Page)return Abandon();
        for(auto Key:{TEXT("Leaf"),TEXT("LastLeaf"),TEXT("Feed"),TEXT("Select")})
            if(!Page->GetScalarParameterValue(Key,Initial))return Abandon();
        Set->Pages[I]=Page;
    }
    const auto Piece=[this](const TCHAR* Name){return T.Piece(Name);};
    if(!Set->Workers.Mount(W,Piece))return Abandon();
    Shelf.Branch.Freight=Set->Freight.Mount(Piece,Placed());
    if(!Shelf.Branch.Freight)
    {
        if(!Set->Freight.Seal(Piece,Placed()))return Abandon();
        UE_LOG(LogTemp,Warning,TEXT("LEMURIA freight bay sealed; the measuring street remains available"));
    }
    Works=Set;
    return true;
}

void FSkiff::ResetIntake()
{
    Knock={};
    if(W.Sound){W.Sound->Intake={};W.Sound->BrakeSound={};}
    if(!Works)return;
    Works->Display(false);Works->Read=-1;Works->Visited=Works->AtScale=false;Works->LastContact=-1.;
    auto& L=W.Field->StoryState().Shift.Ledger;
    L.BreakContact();L.Meter.Watch(0.,false,false);
}

void FSkiff::WarmIntake(int32 At)
{
    // Draw the real surfaces and vertex factories. Never move a visitor,
    // award a witness or let this demonstration advance the actual clock.
    SetWorks(true);GardenVisibility(true);HideGrips();Fins(false);DiveOff();
    struct FPosition {double X,Y,Yaw,Pitch,Z=1.94;};
    constexpr FPosition Views[]={{101.45,-6.32,2.,-5.},{104.58,-5.6,8.,-32.},{105.,-4.,0.,-37.},
                                 {104.58,-1.62,0.,-15.},{104.38,4.,48.,-9.},{104.75,-1.3,-67.,-13.},
                                 {104.81,5.51,30.,17.},{109.29,8.52,-90.,-24.},
                                 {109.29,-2.22,179.,-7.,-1.90},{104.97,6.09,-5.,-22.,-1.90}};
    const auto& View=Views[FMath::Clamp(At/4,0,Shelf.Branch.Freight?int32(UE_ARRAY_COUNT(Views))-1:5)];
    W.Eye=Location(View.X,View.Y,View.Z);W.View=FRotator(View.Pitch,FWeir::Heading+View.Yaw,0.);
    WaterLens(true);
    Lemuria::FFilterRun Study;
    Study.Tick(At<4?5.:At<12?44.:At<16?31.:At<24?49.:At<36?57.:63.86,Lemuria::EDryGardenState::Closed,true);
    FTap Preview;Preview.Roll[0].Set(3);Preview.Roll[1].Set(9);
    Works->Display(true);Works->Set(Study.Ledger.Meter,Preview,At<20?0.:2.49);
    const auto Hoist=Lemuria::FBrakeRig::Pose(Study.Brake);
    Works->Freight.Draw(Hoist,Placed());
    Works->Workers.Draw(Study,Placed(),W.Eye,false,{},0.,Shelf.Branch.Freight?&Hoist:nullptr);
}

bool FSkiff::DeskReach(int32 Id) const
{
    if(!Works || !Works->Visited || !HasTools() || Inspecting || LiftGauge>.01 || Court.Following() ||
        DryGardenLogic.Busy() || Swimmer.Effort>.12 || MaskLift<1. || Swimmer.Wet)return false;
    const auto SeatAtPage=Seat(Works->Sheets[Id]->GetComponentTransform());
    const auto Shoulder=T.Arms[0].Sleeve->GetComponentLocation();
    const FVector Offset=SeatAtPage.GetLocation()-Shoulder;
    const double Span=Offset.Size();
    if(Span<26. || Span>61.)return false;
    // The two arm segments constrain the forearm to a cone. Don't make
    // a bent wrist or a stretched elbow compensate for bad footing.
    const double D=FMath::Min(Span,58.4);
    const double Cone=FMath::Acos((27.5*27.5-32.4*32.4+D*D)/(55.*D));
    const double Swing=FMath::Acos(FVector::DotProduct(Offset/Span,SeatAtPage.GetUnitAxis(EAxis::Z)));
    return FMath::Abs(Cone-Swing)<.56;
}

FString FSkiff::UseIntake()
{
    if(Knock.Busy() || Court.Following())return TEXT("busy");
    if(Knock.Reading()==EPlate::None)return TEXT("out_of_reach");
    const bool Filter=Knock.Reading()==EPlate::Filter;
    if(!DeskReach(Filter?1:0))return TEXT("out_of_reach");
    auto& Run=W.Field->StoryState().Shift;
    if(Filter && !Run.Present())return TEXT("away");
    if(!Knock.Begin(Run.Ledger,true))return TEXT("not_yet");
    CheckDepth(false);Swimmer.Rest();Court.Cancel();Works->LastContact=-1.;
    return {};
}

void FSkiff::DeskArm(FVector& Shoulder,FVector& Wrist,FQuat& Hand,FVector& Hinge) const
{
    const auto Target=Seat(Works->Sheets[Knock.Filter()?1:0]->GetComponentTransform());
    const auto& End=Target.GetRotation();
    const double Tuck=Knock.Reach();
    const auto Offset=Target.GetLocation()-Shoulder;
    Shoulder+=Offset.GetSafeNormal()*(Tuck*FMath::Clamp(Offset.Size()-58.4,0.,2.6));
    const auto Span=FMath::Lerp(Wrist,Target.GetLocation(),Tuck)-Shoulder;
    Wrist=Shoulder+Span.GetClampedToMaxSize(58.6);
    Hinge=FMath::Lerp(Hinge,-End.GetAxisZ()-.09*End.GetAxisY(),Tuck);
    Hand=FQuat::Slerp(Hand,End,Tuck);
}

double FSkiff::DeskGap() const
{
    if(!Knock.Busy() || (W.VisibleArms && Scull[0]->bHiddenInGame))return -1.;
    const auto& Tip=Scull[0]->GetComponentTransform();
    const auto& Sheet=Works->Sheets[Knock.Filter()?1:0]->GetComponentTransform();
    return 10.*FVector::Distance(Tip.TransformPosition(Centimetres(FTap::Tip)),Sheet.TransformPosition(Centimetres(FTap::Pin)));
}

void FSkiff::IntakePose(double Dt)
{
    const bool Preview=W.Rehearsal || (W.Recorder && !W.Recorder->Capturing());
    const auto P=FWeir::Local(Swimmer.X,Swimmer.Y);
    const bool Show=!Preview && GardenShown;
    const bool Visit=Show && Court.Standing() && P.X>=103.69 && Shelf.Branch.InStreet(P.X,P.Y) &&
                     Swimmer.Z>FWeir::Level+1.12 && MaskLift==1. && !Swimmer.Wet;
    auto& Run=W.Field->StoryState().Shift;
    const auto& Water=Run.Ledger.Meter;
    const auto Before=Water.Completed();
    Works->Visited=Visit;Works->Display(Show);Works->Read=-1;Works->AtScale=false;
    FTap::FView V;V.Visit=Visit;
    if(Visit)
    {
        const auto A=FWeir::Local(W.Eye.X*.01,W.Eye.Y*.01);
        const FSight::FPoint Eye{A.X,A.Y,W.Eye.Z*.01-FWeir::Level};
        const auto Aim=Placed().InverseTransformVectorNoScale(W.View.Vector());
        const auto Clear=[this](FVector Point)
        {
            return W.InFrame(Point) && !W.GetWorld()->LineTraceTestByChannel(W.Eye,Point,ECC_Visibility,
                FCollisionQueryParams(SCENE_QUERY_STAT(Weighing),true,&W));
        };
        V.See=LiftGauge<.07 && !Inspecting;
        V.Still=!Court.Following() && Swimmer.Effort<.12 && FMath::Square(Swimmer.U)+FMath::Square(Swimmer.V)<.012;
        // Bounded ray corridors were checked against the actual non-colliding
        // stone, paddle and spout. A centre dot alone cannot see both ends.
        if(Lemuria::FRunSight::AtWeighing(Eye))
        {
            V.Rim=Clear(Location(105.601,-5.168,1.37));
            V.Cut=Clear(Location(105.501,-5.52,1.161));
            V.Heel=Clear(Location(105.592,-5.86,.947));
            Works->AtScale=V.Rim && V.Cut && V.Heel && V.See;
        }
        const auto Face=Lemuria::FRunSight::Read(Eye,{Aim.X,Aim.Y,Aim.Z},false);
        if(Face!=EPlate::None && V.See)
        {
            const int32 Id=Face==EPlate::Filter?1:0;
            if(Clear(Works->Sheets[Id]->GetComponentLocation()))
            {
                Works->Read=Id;
                V.Face=Lemuria::FRunSight::Read(Eye,{Aim.X,Aim.Y,Aim.Z},Run.Ledger.Offered());
            }
        }
        if(Beam->IsVisible() && Beam->Intensity>1.f && Eye.X<=105.38 && Eye.Y>=-6.24 && Eye.Y<=-4.58)
        {
            const auto Eyes=Works->Workers.Eyes(0);
            const auto Ray=Eyes-Beam->GetComponentLocation();
            V.Lit=Ray.Size()<362. && Clear(Eyes) && FVector::DotProduct(Ray.GetSafeNormal(),Beam->GetForwardVector())>
                FMath::Cos(FMath::DegreesToRadians(double(Beam->OuterConeAngle)*.68));
        }
    }
    const auto Gap=DeskGap();
    const auto Event=Knock.Tick(Run,DryGardenLogic.State(),Preview?0.:Dt,V,Gap);
    if(Event.Changed)W.Field->PersistStory();
    if(Event.Hit)Works->LastContact=Gap;
    if(!Show)
    {
        // A departure can skip the distance falloff (e.g. a reset near
        // the arch). Kill the excitation, let the existing short tails ring.
        if(W.Sound){W.Sound->Intake.Aim(16.f,0.f,0.f,false);W.Sound->BrakeSound.Leave();}
        return;
    }
    Works->Set(Water,Knock,DryGardenLogic.Lift());
    const auto Hoist=Lemuria::FBrakeRig::Pose(Run.Brake);
    Works->Freight.Draw(Hoist,Placed());
    Works->Workers.Draw(Run,Placed(),W.Eye,Visit,Event,Dt,Shelf.Branch.Freight?&Hoist:nullptr);
    if(W.Sound)
    {
        const auto Right=W.View.Quaternion().GetAxisY();
        const auto Fall=Location(105.595,Mouth[int(Water.Destination())],.96)-W.Eye;
        const float Side=float(FVector::DotProduct(Right,Fall.GetSafeNormal()));
        // Give the sound a longer, occluded way round the garden threshold.
        const float Path=float(Fall.Size()*.01+FBoard::Ease(0.,4.,103.69-P.X)*5.+
                               FBoard::Ease(0.,2.85,FWeir::Level+1.94-Swimmer.Z)*13.);
        W.Sound->Intake.Aim(Path,Side,float(Water.Flux()),Water.Diverting());
        if(Before!=Water.Completed())W.Sound->Intake.Land(Water.Diverting());
        if(Shelf.Branch.Freight)
        {
            // Sound reaches the other floor up the open rope chase. A
            // walker in the return stair hears it around the stone pier.
            const auto Pulley=Location(Hoist.Tray.X,Hoist.Tray.Y,Hoist.Tray.Z)-W.Eye;
            const double Upper=FBoard::Ease(-1.32,.42,Swimmer.Z-FWeir::Level);
            const double HighLoad=FBoard::Ease(-1.32,.42,Hoist.Tray.Z);
            const double Bend=4.2*FMath::Abs(Upper-HighLoad)+5.7*FBoard::Ease(107.41,109.04,P.X);
            W.Sound->BrakeSound.Track(Run.Brake,Dt,float(Pulley.Size()*.01+Bend),
                float(FVector::DotProduct(Right,Pulley.GetSafeNormal())));
        }
        for(int32 I=0;I<2;++I)if(Event.Print[I])
        {
            const auto Offset=Works->Sheets[I]->GetComponentLocation()-W.Eye;
            W.Sound->Intake.Roll(I,float(Offset.Size()*.01),float(FVector::DotProduct(Right,Offset.GetSafeNormal())));
        }
    }
}

void FSkiff::DescribeIntake(FJsonObject& Out) const
{
    if(!Swimming() || !Court.Standing() || !Court.Inside)return;
    const auto Place=FWeir::Local(Swimmer.X,Swimmer.Y);
    if(Place.X<=96.)return;
    Out.SetBoolField(TEXT("intake_available"),Shelf.Branch.Street);
    Out.SetBoolField(TEXT("intake"),Works && Works->Visited);
    if(Works && Place.X>=103.58)
    {
        Out.SetBoolField(TEXT("freight_available"),Shelf.Branch.Freight);
        if(Shelf.Branch.Freight)
        {
            using FStair=Lemuria::FFreightStair;
            const bool Low=FStair::Below(Place.X,Swimmer.Z-FWeir::Level);
            const bool Flight=FStair::Flight(Place.X);
            Out.SetStringField(TEXT("freight_level"),Flight?TEXT("flight"):Low?TEXT("laundry"):TEXT("hall"));
            if(Low || Flight)
                Out.SetStringField(TEXT("objective"),Low?TEXT("The clean filters come down beside the warm shutter."):
                    TEXT("The steps turn under the measuring street."));
            if(Low && !Inspecting && LiftGauge<.07)
                Works->Freight.Describe(Out,Works->Workers,Placed(),W.Eye,[this](FVector Point)
                {
                    return W.InFrame(Point) && !W.GetWorld()->LineTraceTestByChannel(W.Eye,Point,ECC_Visibility,
                        FCollisionQueryParams(SCENE_QUERY_STAT(FreightBay),true,&W));
                });
        }
    }
    if(!Works || !Works->Visited)return;
    const auto& Run=W.Field->StoryState().Shift;
    const auto& L=Run.Ledger;
    const auto& Water=L.Meter;
    const int32 Id=Works->Read;
    Out.SetStringField(TEXT("objective"),UTF8_TO_TCHAR(W.Field->StoryState().Objective()));
    Out.SetBoolField(TEXT("witness"),Water.Seen());
    Out.SetBoolField(TEXT("at_weighing"),Works->AtScale);
    Out.SetBoolField(TEXT("met_senn"),L.MetSenn());Out.SetBoolField(TEXT("met_neri"),L.MetNeri());
    Out.SetBoolField(TEXT("awaiting"),Water.Pending());
    Out.SetStringField(TEXT("entry"),Water.Signed()?Water.LastReceipt()==Lemuria::EReceipt::NameBoth?TEXT("names"):TEXT("sealed"):TEXT(""));
    Out.SetNumberField(TEXT("register_hits"),Knock.Hits());
    Out.SetBoolField(TEXT("register_busy"),Knock.Busy());
    Out.SetStringField(TEXT("register_face"),Plates[int(Knock.Reading())]);
    Out.SetBoolField(TEXT("register_ready"),Id>=0 && Knock.Ready(L) && DeskReach(Id));
    Out.SetNumberField(TEXT("register_mm"),Works->LastContact);
    Out.SetNumberField(TEXT("register_reach"),Knock.Reach());
    if(Id>=0)
    {
        const auto& R=Knock.Roll[Id];
        Out.SetNumberField(TEXT("register_feed"),Works->Pages[Id]->K2_GetScalarParameterValue(TEXT("Feed")));
        Out.SetNumberField(TEXT("register_mark"),Works->Pages[Id]->K2_GetScalarParameterValue(TEXT("Select")));
        if(R.Held(R.To))
        {
            const auto& Ink=Lemuria::Lines[R.To];
            Out.SetStringField(TEXT("register_from"),UTF8_TO_TCHAR(Ink.Name));
            Out.SetStringField(TEXT("register_words"),UTF8_TO_TCHAR(Ink.Words));
            Out.SetStringField(TEXT("register_foot"),UTF8_TO_TCHAR(Ink.Foot));
        }
    }
    if(Works->AtScale)
    {
        Out.SetNumberField(TEXT("delivery"),Water.Index()+1);
        Out.SetNumberField(TEXT("bowl"),Works->Pond->K2_GetScalarParameterValue(TEXT("Sink")));
        Out.SetNumberField(TEXT("fork"),Works->Fork->GetComponentRotation().Pitch);
        const bool Routed=!Works->Turned->bHiddenInGame;
        const bool Running=Routed || !Works->Straight->bHiddenInGame;
        Out.SetStringField(TEXT("recipient"),Running?Duties[Routed?1:Water.Index()]:TEXT(""));
        // The jet stops at impact, but the receiving pool is still settling.
        const int32 Pool=(Water.Flowing() || Water.Landed())?int32(Water.Destination()):Water.Index();
        Out.SetNumberField(TEXT("pool_height"),Works->Pools[Pool]->GetComponentLocation().Z*.01-FWeir::Level);
        Out.SetNumberField(TEXT("pool_ripple"),Works->Ripples[Pool]->K2_GetScalarParameterValue(TEXT("Strike")));
    }
    const auto Position=Works->Workers.Position(1);
    if(W.InFrame(Position) && (Position-W.Eye).Size()<960.)
    {
        Out.SetStringField(TEXT("filter_job"),Tasks[int(Run.Work())]);
        Out.SetNumberField(TEXT("filter_load"),Works->Workers.Freight());
        Out.SetNumberField(TEXT("filter_sent"),double(Run.Sent()));
        Out.SetNumberField(TEXT("carrier_y"),FWeir::Local(Position.X*.01,Position.Y*.01).Y);
    }
}
