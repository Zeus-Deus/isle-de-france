#include "Skiff.h"
#include "BeachWalker.h"
#include "BeachRecorder.h"
#include "Fieldwork.h"
#include "IntakeCrew.h"
#include "FreightWorks.h"
#include "WindWorks.h"
#include "ProofWorks.h"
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
    using FNight=Lemuria::FWardDesk;
    using Lemuria::FProofBench;
    using Lemuria::FProofWindow;
    constexpr int32 OvenDesk=3,CopyDesk=4;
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
    void Feed(UMaterialInstanceDynamic& Sheet,const Lemuria::FPressRoll& R)
    {
        Sheet.SetScalarParameterValue(TEXT("Leaf"),float(R.To));
        Sheet.SetScalarParameterValue(TEXT("LastLeaf"),float(R.From));
        Sheet.SetScalarParameterValue(TEXT("Feed"),float(R.Feed()));
        Sheet.SetScalarParameterValue(TEXT("Select"),float(R.Selection()));
    }
}

struct FIntakeWorks
{
    TArray<UStaticMeshComponent*> Fixtures;
    UStaticMeshComponent *Side=nullptr,*Bowl=nullptr,*Reed=nullptr,*Fork=nullptr;
    UStaticMeshComponent *Upper=nullptr,*Straight=nullptr,*Turned=nullptr,*Pools[4]={},*Sheets[3]={};
    UMaterialInstanceDynamic *Ripples[4]={},*Pond=nullptr,*Pages[3]={};
    UStaticMeshComponent *Horse=nullptr,*Linen=nullptr;
    bool Downstairs=false,AtRack=false,OnThread=false;
    int32 WardHits=0;
    double WardGap=-1.;
    Lemuria::FPortage::FFit LastBearing;
    FIntakeCrew Workers;
    Lemuria::FPorterRun Porter;
    FFreightWorks Freight;
    FWindWorks Drying;
    FProofWorks Copies;
    bool AtBench=false,AtWindow=false;
    double LatchGap=-1.,PrintGap=-1.;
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
        for(int32 I=0;I<2;++I)Feed(*Pages[I],Hand.Roll[I]);
    }
    void Slide(double Open)
    {
        const auto Frame=Placed(-FNight::Travel*Open);
        Horse->SetWorldTransform(Frame);Linen->SetWorldTransform(Frame);
    }
    double Extension() const
    {
        // Both components must follow the support. Never read a mark on
        // a sheet left inside the iron when the sliding frame moved out.
        if(Horse->bHiddenInGame || Linen->bHiddenInGame ||
           !Linen->GetComponentTransform().Equals(Horse->GetComponentTransform(),.001))return -1.;
        const auto Offset=Placed().InverseTransformPosition(Linen->GetComponentLocation());
        return FMath::Clamp(-Offset.X/(FNight::Travel*100.),0.,1.);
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
    // An older kit has one opaque finish for pool and fall. Keep the street
    // open with it, rather than refusing a visitor for want of a material.
    if(auto* Clear=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/LeMorne/Materials/M_RunWater.M_RunWater")))
    {
        for(auto* Fall:{Set->Upper,Set->Straight,Set->Turned})
        {
            auto* Skin=Fall->CreateDynamicMaterialInstance(0,Clear);
            if(!Skin || !Skin->GetScalarParameterValue(TEXT("Side"),Initial))return Abandon();
            Skin->SetScalarParameterValue(TEXT("Side"),Fall==Set->Turned?1.f:0.f);
        }
    }
    else UE_LOG(LogTemp,Warning,TEXT("LEMURIA clear fall unavailable; using the older water"));
    Set->Pond=Pool->CreateDynamicMaterialInstance(0);
    if(!Set->Pond || !Set->Pond->GetScalarParameterValue(TEXT("Sink"),Initial) ||
       !Set->Pond->GetScalarParameterValue(TEXT("Strike"),Initial))return Abandon();
    for(int32 I=0;I<4;++I)
    {
        auto* Basin=Water(TEXT("SM_Sump"));if(!Basin)return Abandon();
        Set->Pools[I]=Basin;Set->Ripples[I]=Basin->CreateDynamicMaterialInstance(0);
        if(!Set->Ripples[I] || !Set->Ripples[I]->GetScalarParameterValue(TEXT("Strike"),Initial))return Abandon();
    }
    const auto MountDesk=[&](int32 I,double X,double Y,double Z,double Width)
    {
        const auto PageFrame=Placed(X,Y,Z,-FSight::Tilt);
        auto Feet=Placed(X,Y,Z);Feet.SetScale3D(FVector(1.,Width,1.));
        auto* Press=Mount(TEXT("SM_Carbon"),TEXT("M_Carbon"),PageFrame);
        if(!Press || !Mount(TEXT("SM_CarbonStand"),TEXT("M_SurveyMetal"),Feet))return false;
        Set->Sheets[I]=Press;
        auto* Page=Press->CreateDynamicMaterialInstance(0);if(!Page)return false;
        for(auto Key:{TEXT("Leaf"),TEXT("LastLeaf"),TEXT("Feed"),TEXT("Select")})
            if(!Page->GetScalarParameterValue(Key,Initial))return false;
        Set->Pages[I]=Page;
        return true;
    };
    for(int32 I=0;I<2;++I)if(!MountDesk(I,FSight::X,FSight::Y(I),FSight::Z,1.))return Abandon();
    const auto Piece=[this](const TCHAR* Name){return T.Piece(Name);};
    if(!Set->Workers.Mount(W,Piece))return Abandon();
    Shelf.Branch.Freight=Set->Freight.Mount(Piece,Placed());
    if(Shelf.Branch.Freight)
    {
        const int32 StreetParts=Set->Fixtures.Num();
        Set->Horse=Mount(TEXT("SM_FreightHorse"),TEXT("M_SurveyMetal"),Placed());
        Set->Linen=Mount(TEXT("SM_FreightLinen"),TEXT("M_WardLinen"),Placed());
        if(!Set->Horse || !Set->Linen || !Mount(TEXT("SM_FreightDryer"),TEXT("M_SurveyMetal"),Placed()) ||
           !Mount(TEXT("SM_NightDesk"),TEXT("M_SurveyMetal"),Placed()) ||
           !MountDesk(2,FNight::X,FNight::Y,FNight::Z,FNight::FootWidth) || !Set->Workers.Mount(W,Piece,true))
        {
            Set->Workers.ReleaseKeeper();Set->Freight.Clear();
            while(Set->Fixtures.Num()>StreetParts)Set->Fixtures.Pop()->DestroyComponent();
            Set->Linen=Set->Horse=Set->Sheets[2]=nullptr;Set->Pages[2]=nullptr;
            Shelf.Branch.Freight=false;
        }
    }
    if(!Shelf.Branch.Freight)
    {
        if(!Set->Freight.Seal(Piece,Placed()))return Abandon();
        UE_LOG(LogTemp,Warning,TEXT("LEMURIA freight bay sealed; the measuring street remains available"));
    }
    else
    {
        MountPortage();
        Shelf.Branch.Glass=Set->Freight.OpenRow(Piece,Placed());
        if(!Shelf.Branch.Glass)
        {
            UE_LOG(LogTemp,Warning,TEXT("LEMURIA Glass Row sealed; laundry remains open"));
        }
        else
        {
            if(!Set->Drying.Mount(Piece,Placed()))
            {
                UE_LOG(LogTemp,Warning,TEXT("LEMURIA drying court unavailable; street remains open"));
            }
            if(!Set->Workers.MountBaker(W))
            {
                UE_LOG(LogTemp,Warning,TEXT("LEMURIA oven unattended; street remains open"));
            }
            else if(!Set->Copies.Mount(Piece,Placed()))
            {
                UE_LOG(LogTemp,Warning,TEXT("LEMURIA print bench unavailable; oven still working"));
            }
            if(!Set->Workers.MountStall(W))
            {
                UE_LOG(LogTemp,Warning,TEXT("LEMURIA fruit counter unattended; market remains open"));
            }
            if(!Set->Workers.MountPorter(W,Piece))
            {
                UE_LOG(LogTemp,Warning,TEXT("LEMURIA no water carrier today; market remains open"));
            }
        }
    }
    Works=Set;
    return true;
}

void FSkiff::ResetIntake()
{
    if(W.Field)W.Field->KeepOutside(false);
    Knock={};WardDesk={};ResetPortage();
    CopyWindow={};CopyBench={};
    if(W.Sound){W.Sound->Intake={};W.Sound->BrakeSound={};W.Sound->WindSound={};}
    if(!Works)return;
    Works->Drying.Hide();
    Works->Copies.Hide();Works->AtBench=Works->AtWindow=false;Works->LatchGap=Works->PrintGap=-1.;
    Works->Workers.HideBaker();Works->Workers.HideStall();Works->Workers.HidePorter();Shelf.Passer={};
    Works->Freight.DisplayRow(false);
    Works->Display(false);Works->Read=-1;Works->Visited=Works->AtScale=false;Works->LastContact=-1.;
    Works->Downstairs=Works->AtRack=Works->OnThread=false;Works->WardGap=-1.;Works->WardHits=0;Works->LastBearing={};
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
                                 {109.29,-2.22,179.,-7.,-1.90},{104.97,6.09,-5.,-22.,-1.90},
                                 {104.76,1.68,16.,-8.,-1.90},{105.39,-4.92,-35.,-24.,-1.90},
                                 {105.38,1.38,0.,-33.,-1.90},
                                 {105.17,.12,0.,-46.},{105.17,.12,0.,-46.},
                                 {105.17,.12,0.,-46.},{105.17,.12,0.,-46.},
                                 {105.14,-8.86,0.,-30.,-1.90},{105.14,-8.16,0.,-31.,-1.90},
                                 {104.70,-11.30,-90.,-4.,-1.90},{108.10,-12.60,-18.,-3.,-.70},
                                 {103.86,-14.15,-166.,-5.,1.824},{101.16,-11.85,180.,-8.},
                                 {97.74,-14.98,48.,-9.},{97.92,-14.15,21.,-18.},
                                 {79.48,-14.71,180.,-12.},{54.43,-13.68,165.,12.},
                                 {34.63,-10.07,-89.,-18.},{23.60,-11.85,0.,-4.},
                                 {75.87,-14.19,168.,7.},{82.23,-15.46,38.,31.},
                                 {97.74,-14.92,0.,-33.},{48.57,-11.78,90.,-28.},{48.57,-11.78,90.,-28.}};
    const bool Glass=Shelf.Branch.OpenRow();
    const int32 Last=Glass?int32(UE_ARRAY_COUNT(Views))-1:Shelf.Branch.Freight?18:5;
    const auto& View=Views[FMath::Clamp(At/4,0,Last)];
    W.Eye=Location(View.X,View.Y,View.Z);W.View=FRotator(View.Pitch,FWeir::Heading+View.Yaw,0.);
    WaterLens(true);
    Lemuria::FFilterRun Study;
    Study.Tick(At<4?5.:At<12?44.:At<16?31.:At<24?49.:At<36?57.:63.86,Lemuria::EDryGardenState::Closed,true);
    FTap Preview;Preview.Roll[0].Set(3);Preview.Roll[1].Set(9);
    Works->Display(true);Works->Set(Study.Ledger.Meter,Preview,At<20?0.:2.49);
    if(Shelf.Branch.Freight)
    {
        Lemuria::FPressRoll Sheet;Sheet.Set(20);Feed(*Works->Pages[2],Sheet);
        Works->Slide(At>=44?1.:0.);
        if(Goods && At>=52)WarmPortage(At-52);
    }
    Works->Freight.DisplayRow(Glass);
    if(Glass)
    {
        // The last view needs the cloth off the grille, while the near
        // view needs the drawer on its runners. Neither advances the shift.
        if(At>=120)Study.Tick(106.92-Study.Clock(),Lemuria::EDryGardenState::Closed,true);
        Works->Drying.Draw(Lemuria::FWindRig::Pose(Study.Rind),Placed());
        Lemuria::FPressRoll Sample;Sample.Set(int(Lemuria::FProofVisit::ECard::Bed));
        Works->Copies.Draw(At<132?0.:180.,Sample);
        if(auto* Bread=Works->Freight.Round())
        {
            Lemuria::FFilterRun KitchenPreview;
            KitchenPreview.Oven.Ask();
            KitchenPreview.Tick(Lemuria::FOvenTurn::Greeting+4.77,Lemuria::EDryGardenState::Closed,false);
            Works->Workers.DrawBaker(KitchenPreview,Placed(),W.Eye,*Bread,false,0.);
        }
        Works->Workers.DrawStall(5.2,Placed(),W.Eye,Works->Freight.LoosePiece(),false,0.);
        Works->Workers.DrawPorter(Lemuria::FPorterRun(),0.,Placed(),W.Eye,false,0.);
    }
    const auto Hoist=Lemuria::FBrakeRig::Pose(Study.Brake);
    Works->Freight.Draw(Hoist,Placed());
    Works->Workers.Draw(Study,Placed(),W.Eye,false,{},0.,Shelf.Branch.Freight?&Hoist:nullptr);
}

int32 FSkiff::PressIndex() const
{
    return CopyBench.Busy()?CopyDesk:CopyWindow.Busy()?OvenDesk:WardDesk.Busy()?2:Knock.Filter()?1:0;
}

FTransform FSkiff::DeskFrame(int32 Id) const
{
    if(Id<OvenDesk)return Works->Sheets[Id]->GetComponentTransform();
    const auto& Frame=Works->Copies.Target(Id==CopyDesk)->GetComponentTransform();
    if(Id==OvenDesk)return Frame;
    // Same nickel head, but shifted outside the sweep. Use the actual
    // latch transform for both the arm solver and its measured contact.
    const double Across=100.*FProofBench::Pin-FTap::Pin.Y;
    return FTransform(FVector(0.,Across,0.))*Frame;
}

bool FSkiff::DeskReach(int32 Id) const
{
    if(!Works || SpareCarry.Occupied() || !HasTools() || Inspecting || LiftGauge>.01 || Court.Following() ||
        DryGardenLogic.Busy() || Swimmer.Effort>.12 || MaskLift<1. || Swimmer.Wet)return false;
    if(!(Id==CopyDesk?Works->AtBench:Id==OvenDesk?Works->AtWindow:Id==2?Works->Downstairs:Works->Visited))return false;
    const auto SeatAtPage=Seat(DeskFrame(Id));
    const auto Shoulder=T.Arms[0].Sleeve->GetComponentLocation();
    const FVector Offset=SeatAtPage.GetLocation()-Shoulder;
    const double Span=Offset.Size();
    if(Span<26. || Span>61.)return false;
    // The two arm segments constrain the forearm to a cone. Don't make
    // a bent wrist or a stretched elbow compensate for bad footing.
    const double D=FMath::Min(Span,58.4);
    const double Cone=FMath::Acos((27.5*27.5-32.4*32.4+D*D)/(55.*D));
    const double Swing=FMath::Acos(FMath::Clamp(FVector::DotProduct(Offset/Span,SeatAtPage.GetUnitAxis(EAxis::Z)),-1.,1.));
    return FMath::Abs(Cone-Swing)<.56;
}

FString FSkiff::UseIntake()
{
    if(Knock.Busy() || WardDesk.Busy() || Copying() || SpareCarry.Busy() || Court.Following())return TEXT("busy");
    if(Goods && SpareCarry.Begin(W.Field->StoryState().Shift,PortageView()))
    {
        CheckDepth(false);Swimmer.Rest();Court.Cancel();Works->LastBearing={};
        return {};
    }
    if(SpareCarry.Full())return TEXT("under_load");
    if(Works->Downstairs)
    {
        auto& Story=W.Field->StoryState();
        if(!WardDesk.Reading() || !DeskReach(2))return TEXT("out_of_reach");
        if(Lemuria::FOrenTask::Occupied(Story.Shift.Brake))return TEXT("busy");
        if(!WardDesk.Begin(Story.Ward,true))return TEXT("not_yet");
        CheckDepth(false);Swimmer.Rest();Court.Cancel();Works->WardGap=-1.;
        return {};
    }
    if(Knock.Reading()==EPlate::None)return TEXT("out_of_reach");
    const bool Filter=Knock.Reading()==EPlate::Filter;
    if(!DeskReach(Filter?1:0))return TEXT("out_of_reach");
    auto& Run=W.Field->StoryState().Shift;
    if(Filter && !Run.Present())return TEXT("away");
    if(!Knock.Begin(Run.Ledger,true))return TEXT("not_yet");
    CheckDepth(false);Swimmer.Rest();Court.Cancel();Works->LastContact=-1.;
    return {};
}

void FSkiff::OvenPose(double Dt,bool Show,bool Attended)
{
    auto* Bread=Show?Works->Freight.Round():nullptr;
    {
        // The round goes on out of sight; only a person in the way holds it up.
        using FTask=Lemuria::FPorterTask;
        const FVector Here=Placed().InverseTransformPosition(W.Eye)*.01;
        auto& Round=Works->Porter;
        const bool Beside=Show && Court.Standing();
        Round.Tick(Dt,Beside && FTask::InWay(Round,Here.X,Here.Y));
        const auto Step=Round.Step();const auto At=FTask::Hall({Step.X,Step.Y,Step.Z});
        const double Away=FMath::Square(Here.X-At.X)+FMath::Square(Here.Y-At.Y);
        if(Bread)
            Works->Workers.DrawPorter(Round,W.Field->StoryState().Shift.Clock(),Placed(),W.Eye,
                                      Attended && Beside && !Swimmer.Wet && Away<FMath::Square(3.6),Dt);
        else if(Works->Workers.OnRound())Works->Workers.HidePorter();
        Shelf.Passer={At.X,At.Y,Beside && Works->Workers.OnRound(),FTask::Reach(Round)};
    }
    if(Bread)
    {
        const FVector Here=Placed().InverseTransformPosition(W.Eye)*.01;
        // Her side of the hall, from the paving on either side of the scale.
        const bool Close=Attended && Court.Standing() && !Swimmer.Wet &&
            FMath::Square(Here.X-41.54)+FMath::Square(Here.Y+10.42)<FMath::Square(3.4);
        Works->Workers.DrawStall(W.Field->StoryState().Shift.Clock(),Placed(),W.Eye,Works->Freight.LoosePiece(),Close,Dt);
    }
    else if(Works->Workers.AtStall())Works->Workers.HideStall();
    if(!Bread)
    {
        if(Works->Workers.AtOven())Works->Workers.HideBaker();
        return;
    }
    const auto Frame=Placed();
    const FVector Eye=Frame.InverseTransformPosition(W.Eye)*.01;
    const bool Nearby=Attended && Court.Standing() && !Swimmer.Wet &&
        Lemuria::FOvenSight::Near({Eye.X,Eye.Y,Eye.Z});
    Works->Workers.DrawBaker(W.Field->StoryState().Shift,Frame,W.Eye,*Bread,Nearby,Dt);
}

bool FSkiff::OvenWindow(bool& Face,bool& Mark) const
{
    Face=Mark=false;
    if(!Works || !Shelf.Branch.OpenRow() || !Works->Workers.AtOven() || !Court.Standing() ||
       !HasTools() || Swimmer.Wet || MaskLift<1. || Inspecting || LiftGauge>.01)return false;
    const auto* Bread=Works->Freight.Round();
    if(!Bread || Bread->bHiddenInGame || !Bread->IsRegistered())return false;
    const FTransform Room=Placed();
    const auto V=[](FVector A){return Lemuria::FWorkSight::V{A.X,A.Y,A.Z};};
    const auto Eye=V(Room.InverseTransformPosition(W.Eye)*.01);
    if(!Lemuria::FOvenSight::Near(Eye))return false;
    const auto Clear=[this](FVector Point)
    {
        return W.InFrame(Point) && !W.GetWorld()->LineTraceTestByChannel(W.Eye,Point,ECC_Visibility,
            FCollisionQueryParams(SCENE_QUERY_STAT(Bakehouse),true,&W));
    };
    const auto Aim=V(Room.InverseTransformVectorNoScale(W.View.Vector()));
    const auto Eyes=Works->Workers.BakerEyes();
    Face=Lemuria::FOvenSight::Address(Eye,Aim,V(Room.InverseTransformPosition(Eyes)*.01)) && Clear(Eyes);
    const auto& Pose=Bread->GetComponentTransform();
    const auto At=V(Room.InverseTransformPosition(Pose.GetLocation())*.01);
    const auto Normal=V(Room.InverseTransformVectorNoScale(-Pose.GetUnitAxis(EAxis::Z)));
    const auto& Oven=W.Field->StoryState().Shift.Oven;
    Mark=Lemuria::FOvenSight::Reading(Eye,Aim,At,Normal,Oven.Phase());
    // Narrow sight corridor checked against the non-colliding fingers,
    // stone and crust. Trace each point in the installed player's frame.
    if(Mark)for(const auto& I:Lemuria::FOvenSight::Imprint)
    {
        if(!Clear(Pose.TransformPosition(FVector(I.X,I.Y,I.Z)*100.))){Mark=false;break;}
    }
    return Face || Mark || Clear(Pose.TransformPosition(FVector(0.,0.,5.)));
}

bool FSkiff::CanAskBaker() const
{
    return (!W.StreamMix || W.Remote.Awake) && !SpareCarry.Occupied() && !Court.Following() &&
           !WardDesk.Busy() && !Knock.Busy() && !Copying() && Swimmer.Effort<.12 &&
           FMath::Square(Swimmer.U)+FMath::Square(Swimmer.V)<.012 && W.Field->StoryState().Shift.Oven.Free();
}

FString FSkiff::UseOven()
{
    if(Copying() || Court.Following())return TEXT("busy");
    if(!Works || !Shelf.Branch.OpenRow() || (W.StreamMix && !W.Remote.Awake))return TEXT("out_of_reach");
    auto& Story=W.Field->StoryState();
    const bool Bench=Works->AtBench && CopyBench.Looking()==FProofBench::ETarget::Release;
    if(Bench || (Works->AtWindow && CopyWindow.Selected()))
    {
        const int32 Id=Bench?CopyDesk:OvenDesk;
        if(!Works->Copies.Aligned(CopyBench.Angle()) || !DeskReach(Id))return TEXT("out_of_reach");
        if(Bench)
        {
            if(!CopyBench.Begin(Story.Proof,true))return TEXT("not_yet");
            Works->LatchGap=-1.;
        }
        else
        {
            if(!Works->Copies.Legible(CopyWindow.Roll) || !CopyWindow.Begin(Story.Proof,true))return TEXT("not_yet");
            Works->PrintGap=-1.;
        }
        CheckDepth(false);Swimmer.Rest();Court.Cancel();return {};
    }
    bool Face,Mark;
    if(!OvenWindow(Face,Mark) || !Face)return TEXT("out_of_reach");
    if(!CanAskBaker() || !W.Field->StoryState().Shift.Oven.Ask())return TEXT("busy");
    if(Works->Copies.Aligned(CopyBench.Angle()))CopyWindow.Ask(Story.Proof);
    // Iri can finish a courtesy without keeping the visitor at the board.
    return {};
}

void FSkiff::DescribeOven(FJsonObject& Out) const
{
    bool Face,Mark;
    if(!OvenWindow(Face,Mark))return;
    Out.SetBoolField(TEXT("oven_ready"),Face && CanAskBaker());
    if(Face)Out.SetBoolField(TEXT("oven_listening"),Works->Workers.Listening());
    const auto* Bread=Works->Freight.Round();
    const auto& Pose=Bread->GetComponentTransform();
    if(!W.InFrame(Pose.TransformPosition(FVector(0.,0.,5.))))return;
    const auto Foot=Placed().InverseTransformPosition(Pose.GetLocation());
    Out.SetNumberField(TEXT("oven_lift"),(Foot.Z-126.)*.01);
    Out.SetBoolField(TEXT("oven_mark"),Mark);
}

bool FSkiff::CopyPose(double Dt,bool Show,bool Attended,double Gap)
{
    auto& Kit=Works->Copies;
    Works->AtBench=Works->AtWindow=false;
    if(!Kit.Ready())return false;
    auto& Story=W.Field->StoryState();
    const bool Open=Show && Works->Workers.AtOven();
    if(!Open)Kit.Hide();
    FProofBench::FView Bench;
    FProofWindow::FView Counter;
    if(Open && HasTools() && Story.Shift.Ledger.Here() && Court.Standing() && !Swimmer.Wet &&
       MaskLift==1. && !Inspecting && LiftGauge<.01 && !SpareCarry.Occupied())
    {
        const auto Frame=Placed();
        const auto Eye=Frame.InverseTransformPosition(W.Eye)*.01;
        const auto Aim=Frame.InverseTransformVectorNoScale(W.View.Vector());
        const bool Quiet=!Court.Following() && Swimmer.Effort<.12 && FMath::Square(Swimmer.U)+FMath::Square(Swimmer.V)<.012;
        const auto Clear=[this](FVector Point)
        {
            return W.InFrame(Point) && !W.GetWorld()->LineTraceTestByChannel(W.Eye,Point,ECC_Visibility,
                FCollisionQueryParams(SCENE_QUERY_STAT(ProofReading),true,&W));
        };
        if(FProofBench::Near({Eye.X,Eye.Y,Eye.Z}) && Kit.Aligned(CopyBench.Angle()))
        {
            Bench.Eye={Eye.X,Eye.Y,Eye.Z};Bench.Aim={Aim.X,Aim.Y,Aim.Z};
            Bench.Still=Quiet;Bench.Visit=Bench.Fitted=true;
            Bench.Clear=Clear(Kit.Centre());
            Bench.PinClear=Clear(DeskFrame(CopyDesk).TransformPosition(Centimetres(FTap::Pin)));
            Works->AtBench=Bench.Clear || Bench.PinClear;
        }
        if(Eye.X>96.7 && Eye.X<98.32 && Eye.Y< -13.1 && Kit.Aligned(CopyBench.Angle()))
        {
            Counter.Eye={Eye.X,Eye.Y,Eye.Z};Counter.Aim={Aim.X,Aim.Y,Aim.Z};Counter.Still=Quiet;
            Counter.Paper=Clear(Kit.Target(false)->GetComponentLocation());
            Works->AtWindow=FProofWindow::Inspect(Counter,false)==EPlate::Gauge;
            Counter.Paper=Works->AtWindow && Kit.Legible(CopyWindow.Roll);
            bool Face,Mark;
            if(OvenWindow(Face,Mark))
            {
                Counter.Face=Face;Counter.Mark=Mark;
                Counter.Greeting=Story.Shift.Oven.Invited() && Story.Shift.Oven.Phase()==0.;
                Counter.Listening=Works->Workers.Listening();
            }
        }
    }
    const auto Leaf=CopyBench.Tick(Story.Proof,Dt,Bench,Attended,Bench.Fitted,Gap);
    const auto Slip=CopyWindow.Tick(Story.Proof,Dt,Counter,Attended,Story.Ward.Spoken(),Gap);
    if(Leaf.Hit)Works->LatchGap=Gap;
    if(Slip.Hit)Works->PrintGap=Gap;
    if(Open)Kit.Draw(CopyBench.Angle(),CopyWindow.Roll);
    if(Open && W.Sound && (Leaf.Hit || Leaf.Landed || Slip.Printed))
    {
        const auto Right=W.View.Quaternion().GetAxisY();
        const auto Hear=[&](FVector Point)
        {
            const auto Ray=Point-W.Eye;
            return FVector2D(Ray.Size()*.01,FVector::DotProduct(Right,Ray.GetSafeNormal()));
        };
        if(Leaf.Hit || Leaf.Landed)
        {
            const auto Place=Hear(Leaf.Landed?Kit.Centre():DeskFrame(CopyDesk).TransformPosition(Centimetres(FTap::Pin)));
            W.Sound->Intake.Catch(Leaf.Landed,float(Place.X),float(Place.Y));
        }
        if(Slip.Printed)
        {
            const auto Place=Hear(Kit.Target(false)->GetComponentLocation());
            W.Sound->Intake.Counterfoil(float(Place.X),float(Place.Y));
        }
    }
    return Leaf.Changed || Slip.Changed;
}

void FSkiff::DescribeCopy(FJsonObject& Out) const
{
    if(!Works->AtBench && !Works->AtWindow)return;
    const auto& Kit=Works->Copies;
    if(!Kit.Aligned(CopyBench.Angle()))return;
    const auto& Story=W.Field->StoryState();
    if(Works->AtBench)
    {
        Out.SetNumberField(TEXT("copy_angle"),Kit.Angle());
        Out.SetBoolField(TEXT("copy_moving"),CopyBench.Moving());
        Out.SetBoolField(TEXT("copy_pin"),CopyBench.Looking()==FProofBench::ETarget::Release);
        Out.SetBoolField(TEXT("copy_reading"),CopyBench.Looking()==FProofBench::ETarget::Study);
        Out.SetBoolField(TEXT("copy_ready"),CopyBench.Ready(Story.Proof) && DeskReach(CopyDesk));
        Out.SetBoolField(TEXT("copy_busy"),CopyBench.Busy());
        Out.SetNumberField(TEXT("copy_reach"),CopyBench.Reach());
        Out.SetNumberField(TEXT("copy_mm"),Works->LatchGap);
    }
    if(Works->AtWindow)
    {
        const auto& Roll=CopyWindow.Roll;
        Out.SetBoolField(TEXT("watch_busy"),CopyWindow.Busy());
        Out.SetNumberField(TEXT("watch_reach"),CopyWindow.Reach());
        Out.SetNumberField(TEXT("watch_mm"),Works->PrintGap);
        if(!Kit.Legible(Roll) || !Roll.Held(int(Story.Proof.Card(Story.Ward.Spoken()))))return;
        const auto& Ink=Lemuria::ProofLines[Roll.To];
        Out.SetStringField(TEXT("watch_from"),UTF8_TO_TCHAR(Ink.Name));
        Out.SetStringField(TEXT("watch_words"),UTF8_TO_TCHAR(Ink.Words));
        Out.SetNumberField(TEXT("watch_mark"),Kit.Mark());
        Out.SetBoolField(TEXT("watch_ready"),CopyWindow.Ready(Story.Proof) && DeskReach(OvenDesk));
    }
}

void FSkiff::DeskArm(FVector& Shoulder,FVector& Wrist,FQuat& Hand,FVector& Hinge) const
{
    const auto Target=Seat(DeskFrame(PressIndex()));
    const auto& End=Target.GetRotation();
    const double Tuck=CopyBench.Busy()?CopyBench.Reach():CopyWindow.Busy()?CopyWindow.Reach():
                      WardDesk.Busy()?WardDesk.Reach():Knock.Reach();
    const auto Offset=Target.GetLocation()-Shoulder;
    Shoulder+=Offset.GetSafeNormal()*(Tuck*FMath::Clamp(Offset.Size()-58.4,0.,2.6));
    const auto Span=FMath::Lerp(Wrist,Target.GetLocation(),Tuck)-Shoulder;
    Wrist=Shoulder+Span.GetClampedToMaxSize(58.6);
    Hinge=FMath::Lerp(Hinge,-End.GetAxisZ()-.09*End.GetAxisY(),Tuck);
    Hand=FQuat::Slerp(Hand,End,Tuck);
}

double FSkiff::DeskGap() const
{
    if((!Knock.Busy() && !WardDesk.Busy() && !Copying()) || (W.VisibleArms && Scull[0]->bHiddenInGame))return -1.;
    const auto& Tip=Scull[0]->GetComponentTransform();
    const auto Sheet=DeskFrame(PressIndex());
    return 10.*FVector::Distance(Tip.TransformPosition(Centimetres(FTap::Tip)),Sheet.TransformPosition(Centimetres(FTap::Pin)));
}

void FSkiff::IntakePose(double Dt)
{
    const bool Preview=W.Rehearsal || (W.Recorder && !W.Recorder->Capturing());
    const auto P=FWeir::Local(Swimmer.X,Swimmer.Y);
    const bool Row=Court.Inside && Lemuria::FGlassRow::Here(P.X,P.Y,Swimmer.Z-FWeir::Level);
    const bool Show=!Preview && GardenShown && (!Row || P.X>100.);
    // The west end has the same chainage as a submerged race. Do not
    // cull the floor and its light when the garden falls behind the turn.
    Works->Freight.DisplayRow(!Preview && Shelf.Branch.OpenRow() && (Row || Show));
    W.Field->KeepOutside(!Preview && Row,!Preview && Row && P.X<99.);
    const bool Visit=Show && !Row && Court.Standing() && P.X>=103.69 && Shelf.Branch.InStreet(P.X,P.Y) &&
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
    // Handback leaves a still camera. Keep the view and the shift running,
    // but neither a look nor a knock can accrue from that camera alone.
    const bool Attended=!W.StreamMix || W.Remote.Awake;
    const auto Event=Knock.Tick(Run,DryGardenLogic.State(),Preview?0.:Dt,V,Gap,Attended);
    if(Event.Hit)Works->LastContact=Gap;
    Works->Downstairs=Show && !Row && Shelf.Branch.Freight && Court.Standing() && HasTools() &&
                      Lemuria::FFreightStair::Below(P.X,Swimmer.Z-FWeir::Level) && MaskLift==1. && !Swimmer.Wet;
    Works->AtRack=Works->OnThread=false;
    FNight::FEvent Night;
    if(Shelf.Branch.Freight)
    {
        FNight::FView View;
        if(Show)Works->Slide(Run.Wash.Slide());
        const double Open=Show?Works->Extension():-1.;
        if(Works->Downstairs && Run.Ledger.Here() && !Inspecting && LiftGauge<.07)
        {
            const auto GroundEye=Placed().InverseTransformPosition(W.Eye)*.01;
            const auto Ahead=Placed().InverseTransformVectorNoScale(W.View.Vector());
            View.Eye={GroundEye.X,GroundEye.Y,GroundEye.Z};View.Aim={Ahead.X,Ahead.Y,Ahead.Z};
            View.Standing=true;
            View.Still=Attended && !Court.Following() && Swimmer.Effort<.12 &&
                       FMath::Square(Swimmer.U)+FMath::Square(Swimmer.V)<.012;
            const auto Clear=[this](FVector Point)
            {
                return W.InFrame(Point) && !W.GetWorld()->LineTraceTestByChannel(W.Eye,Point,ECC_Visibility,
                    FCollisionQueryParams(SCENE_QUERY_STAT(WardWash),true,&W));
            };
            if(FMath::Abs(GroundEye.Y-FNight::Y)<.51)
                View.Clear=!Works->Sheets[2]->bHiddenInGame && Clear(Works->Sheets[2]->GetComponentLocation());
            else if(Open>=0. && GroundEye.X>=104. && GroundEye.X<105.85 && GroundEye.Y> -6.21 && GroundEye.Y< -4.37)
            {
                // The rail is an independent object. Check the moving hem
                // itself, never a fixed point on the front of the cupboard.
                const auto K=FNight::Knot(0.);
                const auto Mark=Works->Linen->GetComponentTransform().TransformPosition(Centimetres(K)*100.);
                Works->AtRack=Clear(Mark);
                View.Clear=Works->AtRack;
                Works->OnThread=FNight::Darn(View,Open);
            }
        }
        Night=WardDesk.Tick(W.Field->StoryState().Ward,Preview?0.:Dt,View,Open,
                            Lemuria::FOrenTask::Occupied(Run.Brake),Gap);
        if(Night.Hit){Works->WardGap=Gap;++Works->WardHits;}
    }
    bool Installed=false;
    if(Goods)
    {
        // SwimPose has written both wrists for this stroke. Install the
        // basket at that same instant before testing either bearing.
        DrawPortage(Run,Show);
        if(SpareCarry.Busy())
        {
            const auto Bearing=CarriedGap();
            // Losing input disarms contact, not the return stroke. Cancel
            // leaves an already transferred load with its new owner.
            if(!Preview && W.StreamMix && !W.Remote.Awake)SpareCarry.Cancel();
            const auto Change=SpareCarry.Tick(Run,Preview?0.:Dt,PortageView(),Bearing);
            Court.Laden=SpareCarry.Full();
            if(Change.Transferred)Works->LastBearing=Bearing;
            Installed=Change.Fitted;
        }
    }
    OvenPose(Preview?0.:Dt,!Preview && Row && Shelf.Branch.OpenRow(),Attended);
    const bool CopyChanged=CopyPose(Preview?0.:Dt,!Preview && Row && Shelf.Branch.OpenRow(),Attended,Gap);
    if(Event.Changed || Night.Changed || Installed || CopyChanged)W.Field->PersistStory();
    // The wash continues even with nobody in the court. Draw after the
    // shift has advanced, including in the west aisle beyond garden culling.
    if(!Preview && Row && Shelf.Branch.OpenRow() && Works->Drying.Ready())
    {
        const auto Line=Lemuria::FWindRig::Pose(Run.Rind);
        const FTransform Room=Placed();
        Works->Drying.Draw(Line,Room);
        if(W.Sound)
        {
            const auto Ear=Room.InverseTransformPosition(W.Eye)*.01;
            const auto Right=Room.InverseTransformVectorNoScale(W.View.Quaternion().GetAxisY());
            const auto Hear=[&](Lemuria::FWindRig::V Point)
            {
                const auto Ray=Lemuria::FWindStand::SoundPath({Ear.X,Ear.Y,Ear.Z},Point);
                const FVector Direction=FVector(Ray.Toward.X,Ray.Toward.Y,Ray.Toward.Z)-Ear;
                return FVector2D(Ray.Metres,FVector::DotProduct(Right,Direction.GetSafeNormal()));
            };
            const auto Fan=Hear(Line.Sail),Load=Hear(Line.Tray);
            W.Sound->WindSound.Track(Run.Rind,Dt,float(Fan.X),float(Fan.Y),float(Load.X),float(Load.Y));
        }
    }
    else
    {
        Works->Drying.Hide();
        if(W.Sound)W.Sound->WindSound.Leave();
    }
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
    if(Shelf.Branch.Freight)Feed(*Works->Pages[2],WardDesk.Paper);
    Works->Workers.Draw(Run,Placed(),W.Eye,Visit,Event,Dt,Shelf.Branch.Freight?&Hoist:nullptr,
                        Works->Downstairs && P.X<=105.58,Night.Hit);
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
        for(int32 I=0;I<3;++I)if(I==2?Night.Print && Works->Downstairs:Event.Print[I])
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
    if(Lemuria::FGlassRow::Here(Place.X,Place.Y,Swimmer.Z-FWeir::Level))
    {
        if(Works && Shelf.Branch.OpenRow())
        {
            Out.SetBoolField(TEXT("glass_floor"),Works->Freight.RowFloor(Placed()));
            Out.SetBoolField(TEXT("glass_light"),Works->Freight.RowLight(W.Eye));
            DescribeOven(Out);
            DescribeCopy(Out);
            if(!Inspecting && LiftGauge<.07)Works->Drying.Describe(Out,Placed(),W.Eye,[this](FVector Point)
            {
                return W.InFrame(Point) && !W.GetWorld()->LineTraceTestByChannel(W.Eye,Point,ECC_Visibility,
                    FCollisionQueryParams(SCENE_QUERY_STAT(GlassDrying),true,&W));
            });
        }
        return;
    }
    if(Place.X<=96.)return;
    Out.SetBoolField(TEXT("intake_available"),Shelf.Branch.Street);
    Out.SetBoolField(TEXT("intake"),Works && Works->Visited);
    if(Works && Place.X>=103.58)
    {
        Out.SetBoolField(TEXT("freight_available"),Shelf.Branch.Freight);
        DescribePortage(Out,Works->LastBearing);
        if(Shelf.Branch.Freight)
        {
            using FStair=Lemuria::FFreightStair;
            const bool Low=FStair::Below(Place.X,Swimmer.Z-FWeir::Level);
            const bool Flight=FStair::Flight(Place.X);
            if(Low && Place.Y< -7.)Out.SetBoolField(TEXT("glass_available"),Shelf.Branch.OpenRow());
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
            if(Low && Works->Downstairs)
            {
                const auto& Story=W.Field->StoryState();
                const bool Working=Lemuria::FOrenTask::Occupied(Story.Shift.Brake);
                Out.SetBoolField(TEXT("ward_busy"),WardDesk.Busy());
                Out.SetNumberField(TEXT("ward_reach"),WardDesk.Reach());
                Out.SetNumberField(TEXT("ward_hits"),Works->WardHits);
                Out.SetBoolField(TEXT("ward_answer"),Story.Ward.Answered());
                Out.SetBoolField(TEXT("ward_spoken"),Story.Ward.Spoken());
                Out.SetBoolField(TEXT("ward_seen"),Story.Ward.Seen());
                Out.SetBoolField(TEXT("ward_ready"),!Working && WardDesk.Ready(Story.Ward) && DeskReach(2));
                if(Works->AtRack)
                {
                    Out.SetNumberField(TEXT("linen_travel"),FNight::Travel*Works->Extension());
                    Out.SetBoolField(TEXT("linen_mark"),Works->OnThread);
                    if(Works->OnThread && Story.Ward.Seen())Out.SetStringField(TEXT("objective"),UTF8_TO_TCHAR(Lemuria::Lines[22].Words));
                }
                const auto Face=Works->Workers.Eyes(2);
                if(Place.X<=105.58 && (W.Eye-Face).Size()<375. && W.InFrame(Face) &&
                   !W.GetWorld()->LineTraceTestByChannel(W.Eye,Face,ECC_Visibility,
                       FCollisionQueryParams(SCENE_QUERY_STAT(WatchingKeeper),true,&W)))
                {
                    Out.SetBoolField(TEXT("oren_listening"),Working);
                    Out.SetBoolField(TEXT("oren_looks"),Works->Workers.Attending(2));
                }
                if(WardDesk.Reading())
                {
                    const auto& WardPaper=WardDesk.Paper;
                    Out.SetNumberField(TEXT("ward_mm"),Works->WardGap);
                    Out.SetNumberField(TEXT("ward_feed"),Works->Pages[2]->K2_GetScalarParameterValue(TEXT("Feed")));
                    if(WardPaper.Held(Story.Ward.Card()) && Works->Pages[2]->K2_GetScalarParameterValue(TEXT("Leaf"))==WardPaper.To)
                    {
                        const auto& Ink=Lemuria::Lines[WardPaper.To];
                        Out.SetStringField(TEXT("ward_from"),UTF8_TO_TCHAR(Ink.Name));
                        Out.SetStringField(TEXT("ward_words"),UTF8_TO_TCHAR(Ink.Words));
                        Out.SetStringField(TEXT("ward_foot"),UTF8_TO_TCHAR(Ink.Foot));
                    }
                }
            }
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
