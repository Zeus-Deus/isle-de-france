#include "Fieldwork.h"
#include "FirstLead.h"
#include "BeachWalker.h"
#include "Spur.h"
#include "Downwind.h"
#include "Skiff.h"
#include "TideGate.h"
#include "ShoreSound.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/GenericPlatformFile.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformFileManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Crc.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Components/DirectionalLightComponent.h"
#include "Engine/DirectionalLight.h"

namespace
{
    const TCHAR* NameAt(int Id){ return Id==0 ? TEXT("shore") : TEXT("upper"); }
    float Ease(float Value){return FMath::SmoothStep(0.f,1.f,Value);}
    constexpr float TurnTime=.62f;
    FString LegacySaveData(int32 Count)
    {
        const FString Head=FString::Printf(TEXT("LeMorne/1:%d"),Count);
        return Head+FString::Printf(TEXT(":%08x"),FCrc::StrCrc32(*Head));
    }
    FString SaveData(const Lemuria::FExpeditionState& Story)
    {
        const uint32 City=Story.CityBits();
        const uint32 Strand=Story.Margin.StrandBits();
        const uint32 Ward=Story.WardBits();
        const uint32 Proof=Story.ProofBits();
        FString Head=FString::Printf(TEXT("LeMorne/%d:%d:%d:%d:%u"),Proof?8:Ward?7:Strand?6:City?5:Story.Margin.Bits()?4:3,
            Story.Observations,Story.TideCourtReached?1:0,int(Story.GardenState()),Story.Conversations);
        if(Proof || Ward || Strand || City || Story.Margin.Bits())Head+=FString::Printf(TEXT(":%u"),Story.Margin.Bits());
        if(Proof || Ward || Strand || City)Head+=FString::Printf(TEXT(":%u"),City);
        if(Proof || Ward || Strand)Head+=FString::Printf(TEXT(":%u"),Strand);
        if(Proof || Ward)Head+=FString::Printf(TEXT(":%u"),Ward);
        if(Proof)Head+=FString::Printf(TEXT(":%u"),Proof);
        return Head+FString::Printf(TEXT(":%08x"),FCrc::StrCrc32(*Head));
    }
    bool ParseHex32(const FString& Text,uint32& Value)
    {
        if(Text.Len()!=8)return false;
        Value=0;
        for(const TCHAR Ch:Text)
        {
            uint32 Digit=0;
            if(Ch>='0' && Ch<='9')Digit=uint32(Ch-'0');
            else if(Ch>='a' && Ch<='f')Digit=uint32(Ch-'a'+10);
            else if(Ch>='A' && Ch<='F')Digit=uint32(Ch-'A'+10);
            else return false;
            Value=(Value<<4)|Digit;
        }
        return true;
    }
    bool ParseSaveData(const FString& Data,Lemuria::FExpeditionState& Result)
    {
        TArray<FString> Parts;Data.ParseIntoArray(Parts,TEXT(":"),false);
        const bool Old=Parts.Num()==5 && Parts[0]==TEXT("LeMorne/2");
        const bool Margin=Parts.Num()==7 && Parts[0]==TEXT("LeMorne/4");
        const bool City=Parts.Num()==8 && Parts[0]==TEXT("LeMorne/5");
        const bool Strand=Parts.Num()==9 && Parts[0]==TEXT("LeMorne/6");
        const bool Ward=Parts.Num()==10 && Parts[0]==TEXT("LeMorne/7");
        const bool Proof=Parts.Num()==11 && Parts[0]==TEXT("LeMorne/8");
        if(!Old && !Margin && !City && !Strand && !Ward && !Proof && (Parts.Num()!=6 || Parts[0]!=TEXT("LeMorne/3")))return false;
        uint32 Check=0;
        if(!ParseHex32(Parts.Last(),Check) || Check!=FCrc::StrCrc32(*Data.LeftChop(9)))return false;
        // Bounded decimal tokens only; accepting a numeric prefix would destroy
        // unrecognised data at the next exposure. Validate before mutating play.
        uint32 Values[9]={};
        for(int I=1;I<Parts.Num()-1;++I)
        {
            if(Parts[I].IsEmpty() || Parts[I].Len()>5)return false;
            for(const TCHAR Ch:Parts[I])
            {
                if(Ch<'0' || Ch>'9')return false;
                Values[I-1]=Values[I-1]*10+uint32(Ch-'0');
            }
        }
        if(Values[0]>2 || Values[1]>1 || Values[2]>3 || (!Values[1] && Values[2]))return false;
        if(Values[3] && ((!Values[1] && (Values[3]>>6)) || (Values[0]<2 && Lemuria::Answer(Values[3],2)) ||
            (Values[0]<1 && Lemuria::Answer(Values[3],1))))return false;
        Lemuria::FExpeditionState Story;
        if(!Story.RestoreConversations(Values[3]) || (Margin && !Values[4]) || !Story.Margin.Restore(Values[4]))return false;
        Story.RestoreSaved(int(Values[0]),Values[1]!=0,Lemuria::EDryGardenState(Values[2]));
        if((City || Values[5]) && !Story.RestoreCity(Values[5]))return false;
        if((Strand && !Values[6]) || (Values[6] && !Story.Margin.RestoreStrand(Values[6])))return false;
        if((Ward && !Values[7]) || (Values[7] && !Story.RestoreWard(Values[7])))return false;
        if(Proof && !Story.RestoreProof(Values[8]))return false;
        Result=Story;
        return true;
    }
}

FFieldwork::FFieldwork(ABeachWalker& InWalker): W(InWalker) {}

FVector FFieldwork::FStation::Finder() const
{
    return Foot+FVector(0,0,136.3)+Bearing.RotateVector(FVector(-4.75,-.8,3.9));
}
FVector FFieldwork::FStation::StandHere() const
{
    return Foot-FRotator(0,Bearing.Yaw,0).Vector()*64.;
}

UStaticMeshComponent* FFieldwork::Piece(const TCHAR* Name,bool VisibleNow)
{
    const FString Path=FString::Printf(TEXT("/Game/LeMorne/Meshes/%s.%s"),Name,Name);
    UStaticMesh* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
    if(!Mesh)return nullptr;
    auto* C=NewObject<UStaticMeshComponent>(&W);
    C->SetMobility(EComponentMobility::Movable);
    C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    C->SetCanEverAffectNavigation(false);
    C->SetStaticMesh(Mesh);
    C->SetupAttachment(W.GetRootComponent());
    C->SetAbsolute(true,true,true);
    C->SetHiddenInGame(!VisibleNow);
    C->SetBoundsScale(1.13f);
    W.AddInstanceComponent(C);
    C->RegisterComponent();
    return C;
}

bool FFieldwork::AddStation(FVector Anchor,FRotator Heading)
{
    float H=0;
    if(!W.GroundAt(Anchor,H))return false;
    FStation S;S.Foot=FVector(Anchor.X,Anchor.Y,H);S.Bearing=Heading;
    S.Stand=Piece(TEXT("SM_PhotoStand"),true);
    S.Sight=Piece(TEXT("SM_TransitSight"),true);
    S.Plate=Piece(TEXT("SM_PlateID"),true);
    if(!S.Stand || !S.Sight || !S.Plate)return false;
    S.Stand->SetWorldLocationAndRotation(S.Foot,FRotator(0,Heading.Yaw+8.,0));
    S.Sight->SetWorldLocationAndRotation(S.Foot+FVector(0,0,136.3),Heading);
    S.Plate->SetWorldTransform(S.Sight->GetComponentTransform());
    if(auto* Trim=S.Plate->CreateDynamicMaterialInstance(0))Trim->SetScalarParameterValue(TEXT("Spur"),Stations.IsEmpty()?0.f:1.f);
    UE_LOG(LogTemp,Display,TEXT("LEMURIA camera %s planted %.3f %.3f %.3f"),NameAt(Stations.Num()),S.Foot.X,S.Foot.Y,S.Foot.Z);
    Stations.Add(S);return true;
}

bool FFieldwork::Prepare()
{
    Paper=Piece(TEXT("SM_FieldPacket"),false);
    Hands[0]=Piece(TEXT("SM_PacketHand"),false);Hands[1]=Piece(TEXT("SM_PacketHand"),false);
    Rubber=Piece(TEXT("SM_Eyecup"),false);
    Leaf=Piece(TEXT("SM_CurlLeaf"),false);
    Wire=Piece(TEXT("SM_Alignment"),false);
    Stop=Piece(TEXT("SM_Stop"),false);
    if(!Paper || !Hands[0] || !Hands[1] || !Rubber || !Leaf || !Wire || !Stop)return false;
    Ink=Paper->CreateDynamicMaterialInstance(0);
    // Load the small print before the first lift, even while the packet is
    // packed. A hidden mesh gets a low-detail estimate from the streamer.
    if(auto* Letters=LoadObject<UTexture2D>(nullptr,TEXT("/Game/LeMorne/Textures/T_FieldLetters.T_FieldLetters")))
        Letters->SetForceMipLevelsToBeResident(3600.f);
    // A missing extension must not take the original camera route with it.
    FieldSet=Piece(TEXT("SM_FieldSet"),false);
    if(FieldSet)
    {
        auto* Cards=LoadObject<UTexture2D>(nullptr,TEXT("/Game/LeMorne/Textures/T_Dispatches.T_Dispatches"));
        auto* Panel=FieldSet->CreateDynamicMaterialInstance(0);
        float Initial=0;
        if(Cards && Panel && Panel->GetScalarParameterValue(TEXT("Slip"),Initial))
        {
            Display=Panel;
            Cards->SetForceMipLevelsToBeResident(3600.f);
        }
        else FieldSet=nullptr;
    }
    Leaf->SetMaterial(0,Ink);
    Leaf->SetVisibleInRayTracing(false);
    Hands[0]->SetWorldScale3D(FVector(1,-1,1));
    for(auto* Component:{Rubber,Wire,Stop})
    {
        Component->SetCastShadow(false);
        Component->SetVisibleInRayTracing(false);
    }
    if(!Ink || !AddStation(FVector(-437,575,0),FRotator(-2,-74,0)))return false;
    if(W.Spur)
    {
        // Film gate is 1.4 m above the surveyed benchmark. Sight the pass
        // from the rig, never from a special-purpose aerial camera.
        const FVector Gate=W.Spur->Brow()+FVector(0,0,140.);
        if(!AddStation(W.Spur->Brow(),(FVector(-44500.,-76100.,0.)-Gate).Rotation()))return false;
        for(const TCHAR* Form:{TEXT("SM_SeaCrossing"),TEXT("SM_Swell")})
        {
            auto* FarWater=Piece(Form,false);
            if(!FarWater || !W.Water)return false;
            FarWater->SetWorldTransform(FTransform::Identity);
            FarWater->SetVisibleInRayTracing(false);FarWater->SetCastShadow(false);
            FarWater->SetMaterial(0,W.Water);
            FarWater->SetHiddenInGame(FParse::Param(FCommandLine::Get(),TEXT("MorneExposeBed")));
            FarSea.Add(FarWater);
        }
        for(const TCHAR* Form:{TEXT("SM_OuterBank"),TEXT("SM_Spit")})
        {
            auto* Ground=Piece(Form,true);if(!Ground)return false;
            Ground->SetWorldTransform(FTransform::Identity);
            if(!FarBed)FarBed=Ground;
        }
    }
    OpenFile();Reset();return true;
}

void FFieldwork::KeepOutside(bool Indoors,bool Deep)
{
    // The distant bed is a 22 m lattice. One of its facets passes above the
    // paving at the back of the market, a room with no opening to the sea.
    if(FarBed && FarBed->bHiddenInGame!=Indoors)FarBed->SetHiddenInGame(Indoors);
    // Past the laundry there is no opening at all, yet the sun's shadow
    // pages and three sheets of sea were still being drawn every frame.
    if(Sunless==Deep || FParse::Param(FCommandLine::Get(),TEXT("MorneExposeBed")))return;
    Sunless=Deep;
    if(W.SeaSkin)W.SeaSkin->SetHiddenInGame(Deep);
    for(auto* Sheet:FarSea)Sheet->SetHiddenInGame(Deep);
    auto* Light=W.Sun?W.Sun->FindComponentByClass<UDirectionalLightComponent>():nullptr;
    if(Light)Light->SetVisibility(!Deep);
}

void FFieldwork::OpenFile()
{
    const TCHAR* Cmd=FCommandLine::Get();FString Slot;
    if(FParse::Param(Cmd,TEXT("LemuriaNoSave")) || FParse::Value(Cmd,TEXT("MorneTake="),Slot) || W.GetWorld()->WorldType!=EWorldType::Game)return;
    Slot=TEXT("field");FParse::Value(Cmd,TEXT("LemuriaSlot="),Slot);
    if(Slot.IsEmpty() || Slot.Len()>24)return;
    for(auto Letter:Slot)if(!FChar::IsAlnum(Letter) && Letter!='-')return;
    const FString Folder=FPaths::ProjectSavedDir()/TEXT("Lemuria");
    if(!IFileManager::Get().MakeDirectory(*Folder,true))return;
    File=Folder/(Slot+TEXT(".logbook"));
    auto& Files=IFileManager::Get();AllowSave=true;
    if(!Files.FileExists(*File))return;
    FString Data;
    if(Files.FileSize(*File)<96 && FFileHelper::LoadFileToString(Data,*File))
    {
        for(int I=0;I<=2;++I)
            if(Data==LegacySaveData(I) && Notes.Restore(I))
            {
                Story.RestoreObservations(I);
                UE_LOG(LogTemp,Display,TEXT("LEMURIA restored %d observations"),I);return;
            }
        Lemuria::FExpeditionState Saved;
        if(ParseSaveData(Data,Saved) && Notes.Restore(Saved.Observations))
        {
            Story=Saved;
            UE_LOG(LogTemp,Display,TEXT("LEMURIA restored story observations=%d garden=%d"),Story.Observations,int(Story.GardenState()));return;
        }
    }
    // Never destroy an unrecognised or newer save.
    AllowSave=false;UE_LOG(LogTemp,Warning,TEXT("LEMURIA unreadable field file preserved"));
}

void FFieldwork::StoreFile() const
{
    if(!AllowSave)return;
    const FString Temp=File+TEXT(".new");
    if(FFileHelper::SaveStringToFile(SaveData(Story),*Temp,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
    {
#if PLATFORM_LINUX
        // The generic manager deletes the old book before moving its replacement.
        // Keep both names in the same directory for one Unix rename instead.
        if(FPlatformFileManager::Get().GetPlatformFile().MoveFile(*File,*Temp))return;
#else
        if(IFileManager::Get().Move(*File,*Temp,true,false,false,true))return;
#endif
    }
    UE_LOG(LogTemp,Warning,TEXT("LEMURIA observation not saved"));
}
void FFieldwork::PersistStory() const
{
    StoreFile();
}

void FFieldwork::Reset()
{
    Story.RestoreSaved(Notes.Count(),Story.TideCourtReached,Story.GardenState());
    Notes.Restore(Notes.Count());Seeking=Focus=false;Current=-1;Raise=Lean=Turn=Advance=Zoom=0;
    Listening=Aside=false;Unfold=Transit=0;Slip=-1;
    if(FieldSet)FieldSet->SetHiddenInGame(true);
    if(W.Spur)W.Spur->Reset();
    for(auto* C:{Rubber,Wire,Stop,Paper,Leaf,Hands[0],Hands[1]})C->SetHiddenInGame(true);
    W.Lens->SetFieldOfView(88.f);Spread(Notes.Spread(),false);
    for(auto& S:Stations){S.Sight->SetHiddenInGame(false);S.Plate->SetHiddenInGame(false);}
}
void FFieldwork::Spread(int32 Id,bool Moving)
{
    Ink->SetScalarParameterValue(TEXT("Previous"),float(Moving?Printed:Id));
    Ink->SetScalarParameterValue(TEXT("Folio"),float(Id));
    Ink->SetScalarParameterValue(TEXT("Turning"),Moving?1.f:0.f);
    Leaf->SetHiddenInGame(!Moving);
    if(!Moving)Printed=Id;
}
void FFieldwork::StopSteering()
{
    Seeking=Leading=Beachward=false;
    if(W.Spur)W.Spur->Cancel();
    if(W.Launch)W.Launch->Cancel();
}

bool FFieldwork::Allows(const FVector& P) const
{
    for(const auto& S:Stations)if(FVector::DistSquared2D(P,S.Foot)<FMath::Square(44.))return false;
    return true;
}

bool FFieldwork::Visible(int32 Id,bool Reach) const
{
    if(!Stations.IsValidIndex(Id) || Notes.Open || Notes.AtCamera() || Lean>.15f || (W.Sail && W.Sail->Active()))return false;
    const FVector Target=Stations[Id].Finder();const FVector To=Target-W.Eye;
    if(To.SizeSquared()>FMath::Square(Reach?150.:1600.) || W.Aim.Vector().Dot(To.GetSafeNormal())<(Reach?.59:.704))return false;
    if(Reach && FVector::Dist2D(W.GetActorLocation(),Stations[Id].StandHere())>127.)return false;
    return !W.GetWorld()->LineTraceTestByChannel(W.Eye,Target,ECC_Visibility,FCollisionQueryParams(SCENE_QUERY_STAT(Viewfinder),true,&W));
}
int32 FFieldwork::ReadyStation() const
{
    for(int32 I=0;I<Stations.Num();++I)if(Visible(I,true))return I;
    return -1;
}
void FFieldwork::Read()
{
    if(W.Launch && W.Launch->Swimming()){W.Launch->ToggleTorch();return;}
    if(W.Launch && W.Launch->Running()){W.Launch->Follow(TEXT("reef"));return;}
    if(W.Launch && W.Launch->On()){W.Launch->Follow(TEXT("bottle"));return;}
    if(W.Launch && !W.Launch->Readable())return;
    if(Advance>0.f || (W.Spur && W.Spur->Scrambling()) || (W.Sail && W.Sail->Active()))return;
    W.Touring=false;StopSteering();Notes.Read();Offered=false;Leaving=0.f;
    Listening=Aside=false;Transit=0;
    Turn=0;Spread(Notes.Spread(),false);
    if(W.Sound)W.Sound->Handle(1);
}
bool FFieldwork::SignalReady() const
{
    return Display && Notes.Open && Raise>=.97f && Turn<=0 && Advance<=0 && Transit<=0 &&
        (Listening?Unfold>=1.f:Unfold<=0.f);
}
FString FFieldwork::Signal(const FString& Request)
{
    if(!Display)return TEXT("set_unavailable");
    if(!Notes.Open)return TEXT("book_closed");
    if(!SignalReady())return TEXT("busy");
    if(Request==TEXT("open"))
    {
        if(Listening)return TEXT("already_open");
        Listening=true;
    }
    else
    {
        if(!Listening)return TEXT("set_closed");
        if(Request==TEXT("close"))Listening=Aside=false;
        else
        {
            const int Choice=Request==TEXT("first")?1:Request==TEXT("second")?2:0;
            if(!Choice)return TEXT("invalid_target");
            if(!Story.Reply(Choice,Aside))return TEXT("already_sent");
            // Commit the outgoing words on the key press. Folding in the
            // quiet that follows cannot retract a message already sent.
            StoreFile();Transit=.93f;
            if(W.Sound)W.Sound->Handle(3);
            return {};
        }
    }
    if(W.Sound)W.Sound->Handle(4);
    return {};
}
FString FFieldwork::Use()
{
    if(W.Sail && W.Sail->Active())return W.Sail->Use();
    if(Advance>0 || Turn>0 || (Notes.Open && Raise<.82f))return TEXT("busy");
    if(Notes.Open)
    {
        if(Listening)return Signal(Story.Sent(Aside)?TEXT("close"):TEXT("first"));
        if(Unfold>0)return TEXT("busy");
        Notes.Next();Turn=TurnTime;Spread(Notes.Spread(),true);
        if(W.Sound)W.Sound->Handle(1);
        return {};
    }
    if(Notes.AtCamera())
    {
        if(!Notes.Stable() || Lean<.95f){if(W.Sound)W.Sound->Handle(3);return TEXT("not_aligned");}
        // Only accept what the player saw on the most recent draw.
        const int32 Before=Notes.Count();
        if(!Notes.Shutter(Current,Gap)){if(W.Sound)W.Sound->Handle(3);return TEXT("not_yet");}
        NewPrint=Notes.Count()>Before;
        Advance=1.28f;Story.Observe(Current);StoreFile();
        UE_LOG(LogTemp,Display,TEXT("LEMURIA exposed frame at %s, archive %d"),NameAt(Current),Notes.Count());
        if(W.Sound)W.Sound->Handle(2);
        return {};
    }
    if(W.Sail && Raise<.01f && W.Sail->Reachable())return W.Sail->Use();
    if(W.Launch && Raise<.01f && (W.Launch->Near() || W.Launch->InCourt()))return W.Launch->Use();
    int32 Id=ReadyStation();
    if(Id<0)
    {
        if(!W.Spur || Raise>.01f || Lean>.01f)return TEXT("out_of_reach");
        if(W.Spur->StudyingStrand() && Display && Unfold<=0.f)
        {
            const bool Sifted=W.Spur->SawSift();
            Read();if(!Notes.Open)return TEXT("busy");
            const auto Old=Story.Margin.StrandBits();
            Story.Margin.Strand(Sifted);
            if(Old!=Story.Margin.StrandBits())StoreFile();
            Listening=Aside=true;
            return {};
        }
        if(W.Spur->Watching() && Display && Unfold<=0.f)
        {
            // Deliberate use, not a notification. Keep the exposure and
            // survey conversations exactly where the player left them.
            const bool Meal=W.Spur->SawMeal();
            Read();if(!Notes.Open)return TEXT("busy");
            const auto Old=Story.Margin.Bits();
            Story.Margin.Note(Meal);
            if(Old!=Story.Margin.Bits())StoreFile();
            Listening=Aside=true;
            return {};
        }
        const FString Reason=W.Spur->Grasp();
        if(Reason.IsEmpty()){StopSteering();W.Touring=false;}
        return Reason;
    }
    if(!Notes.Mount(Id,true))return TEXT("missing_control");
    Current=Id;W.Touring=false;StopSteering();
    if(W.Sound)W.Sound->Handle(4);
    return {};
}

bool FFieldwork::CanUseCamera(const FString& Target) const
{
    const int32 Id=ReadyStation();
    return Id>=0 && Target==NameAt(Id) && Raise<.01f && Lean<.01f && Advance<=0.f && Turn<=0.f &&
        (!W.Launch || (!W.Launch->Near() && !W.Launch->On() && !W.Launch->Swimming())) &&
        (!W.Sail || (!W.Sail->Active() && !W.Sail->Reachable()));
}
FString FFieldwork::Approach(const FString& Target)
{
    if(W.Launch && (W.Launch->On() || W.Launch->Swimming()))return TEXT("under_load");
    const int32 Id=Target==TEXT("shore")?0:Target==TEXT("upper")?1:-1;
    if(!Visible(Id,false))return TEXT("unknown_target");
    StopSteering();ToStation=Id;Seeking=true;TimeLeft=15.;W.Touring=false;return {};
}
bool FFieldwork::LeadToCamera(bool Returning)
{
    using FLead=Lemuria::FFirstLead;
    if(Stations.IsEmpty() || AtRest() || Advance>0.f || (W.Sail && W.Sail->Active()) ||
       (W.Launch && (W.Launch->On() || W.Launch->Swimming())))return false;
    if(W.Launch && (W.Launch->Near() || (W.Launch->SentBack() && W.Spur && !W.Spur->Reaches(W.GetActorLocation()))))
    {
        // Back from the cut for want of a photograph. The first tripod and the
        // trail to the second camera begin at the same place on the beach.
        if(Returning || !W.Launch->SentBack() || Notes.Count()>1)return false;
        StopSteering();ToStation=0;Seeking=Beachward=true;W.Touring=false;
        TimeLeft=20.+FVector::Dist2D(W.GetActorLocation(),Stations[0].StandHere())/55.;
        return true;
    }
    const auto Way=FLead::Choose(Notes.Count(),Returning,FVector::Dist2D(W.GetActorLocation(),Stations[0].StandHere()));
    if(Way==FLead::EWay::Trail)return false;
    if(Way==FLead::EWay::Back)
    {
        if(!Follow(TEXT("shore")).IsEmpty())return false;
        Leading=true;return true;
    }
    StopSteering();ToStation=0;Seeking=true;TimeLeft=15.;W.Touring=false;
    return true;
}
FString FFieldwork::Follow(const FString& Target)
{
    if(W.Sail && W.Sail->Active())
    {
        if(!W.Sail->Carried() || Target!=TEXT("shore"))return TEXT("under_load");
        W.Sail->Guide();return {};
    }
    if(!W.Spur || AtRest() || Advance>0.f)return TEXT("busy");
    if(W.Launch && (W.Launch->On() || W.Launch->Swimming() || W.Launch->Near() || Target==TEXT("boat")))
        return W.Launch->Follow(Target);
    const FString Why=W.Spur->Follow(Target);
    if(Why.IsEmpty())Seeking=false;
    return Why;
}
FString FFieldwork::Route() const
{
    if(Seeking)return NameAt(ToStation);
    if(W.Launch && !W.Launch->Route().IsEmpty())return W.Launch->Route();
    return W.Spur ? W.Spur->Goal() : FString();
}
void FFieldwork::ReachTideCourt()
{
    if(!Story.TideCourtReached){Story.ReachTideCourt();PersistStory();}
}
void FFieldwork::Describe(FJsonObject& Out) const
{
    auto UI=MakeShared<FJsonObject>();UI->SetBoolField(TEXT("menu"),Notes.Open);Out.SetObjectField(TEXT("ui"),UI);
    Out.SetNumberField(TEXT("page"),Notes.Open?Printed+1:0);
    Out.SetNumberField(TEXT("observations"),Notes.Count());
    Out.SetBoolField(TEXT("steady"),Notes.Stable());
    Out.SetStringField(TEXT("station"),Notes.AtCamera()?NameAt(Notes.Station()):TEXT(""));
    Out.SetStringField(TEXT("objective"),Story.Objective());
    Out.SetStringField(TEXT("chapter"),UTF8_TO_TCHAR(Story.ChapterName()));
    const bool Receiving=Listening && SignalReady();
    Out.SetStringField(TEXT("companion"),Listening?TEXT("noemie_remote"):UTF8_TO_TCHAR(Story.CompanionName()));
    const char* Cue=Receiving?Story.Message(Aside):Story.CompanionCue();
    Out.SetStringField(TEXT("companion_cue"),Transit>0?TEXT("Sending"):UTF8_TO_TCHAR(Cue));
    Out.SetBoolField(TEXT("signal_available"),Display!=nullptr);
    Out.SetBoolField(TEXT("signal_ready"),SignalReady());
    Out.SetStringField(TEXT("dispatch"),Receiving?UTF8_TO_TCHAR(Story.Channel(Aside).Id):TEXT(""));
    if(Story.Margin.Bits())Out.SetStringField(TEXT("field_note"),Story.Margin.Bits()&2u?TEXT("ant"):TEXT("gecko"));
    if(Story.Margin.StrandBits())Out.SetStringField(TEXT("strand_note"),Story.Margin.StrandBits()&2u?TEXT("sifting"):TEXT("crab"));
    if(Receiving)
    {
        Out.SetStringField(TEXT("message"),UTF8_TO_TCHAR(Story.Message(Aside)));
        TArray<TSharedPtr<FJsonValue>> Replies;
        if(!Story.Sent(Aside))
            for(const char* Line:{Story.Channel(Aside).First,Story.Channel(Aside).Second})
                Replies.Add(MakeShared<FJsonValueString>(UTF8_TO_TCHAR(Line)));
        Out.SetArrayField(TEXT("replies"),Replies);
    }
    TArray<TSharedPtr<FJsonValue>> Entities;
    for(int I=0;I<Stations.Num();++I)
    {
        if(!Visible(I,false))continue;
        const auto Point=Stations[I].StandHere();
        auto Item=MakeShared<FJsonObject>();Item->SetStringField(TEXT("id"),NameAt(I));
        Item->SetStringField(TEXT("kind"),TEXT("survey_camera"));Item->SetBoolField(TEXT("in_range"),CanUseCamera(NameAt(I)));
        Item->SetNumberField(TEXT("z"),Point.Z);
        Item->SetNumberField(TEXT("distance"),FVector::Dist2D(Point,W.GetActorLocation()));
        Item->SetNumberField(TEXT("x"),Point.X);Item->SetNumberField(TEXT("y"),Point.Y);
        Entities.Add(MakeShared<FJsonValueObject>(Item));
    }
    if(W.Spur && Display && !AtRest())W.Spur->AddRailSight(Entities);
    if(W.Spur && Display && !AtRest())W.Spur->AddStrandSight(Entities);
    if(W.Spur && !AtRest())W.Spur->AddSkySight(Entities);
    if(W.Spur && !AtRest())W.Spur->AddCanopySight(Entities);
    Out.SetArrayField(TEXT("entities"),Entities);
    if(W.Spur)W.Spur->Describe(Out);
    if(W.Sail)W.Sail->Describe(Out);
    if(W.Launch)W.Launch->Describe(Out);
    if(!Route().IsEmpty())Out.SetStringField(TEXT("goal"),Route());
}

float FFieldwork::ZoomScale() const { return (1.f-.61f*Zoom)*(Current==1?1.f-.69f*Lean:1.f); }
void FFieldwork::Controls(float Dt,APlayerController& PC)
{
    const auto Key=[&](FKey K){return PC.WasInputKeyJustPressed(K);};
    if(Key(EKeys::N)||Key(EKeys::Tab)||Key(EKeys::Gamepad_Special_Right)||W.Remote.Tap(FSurveyInput::Notes))Read();
    else if(Key(EKeys::E)||Key(EKeys::LeftMouseButton)||Key(EKeys::Gamepad_FaceButton_Bottom)||W.Remote.Tap(FSurveyInput::Use))Use();
    else if(Key(EKeys::J)||W.Remote.Tap(FSurveyInput::Resume)||(Notes.Open && Key(EKeys::Gamepad_FaceButton_Left)))
    {
        if(Notes.Open)Signal(!Listening?TEXT("open"):Story.Sent(Aside)?TEXT("close"):TEXT("second"));
        else if(W.Sail && W.Sail->Active())W.Sail->Guide();
        else if(!Route().IsEmpty())StopSteering();
        else
        {
            const bool Returning=PC.IsInputKeyDown(EKeys::LeftShift)||W.Remote.Is(FSurveyInput::Brisk);
            if(!LeadToCamera(Returning))Follow(Returning?TEXT("shore"):TEXT("inland"));
        }
    }
    Focus=PC.IsInputKeyDown(EKeys::Q)||PC.IsInputKeyDown(EKeys::RightMouseButton)||W.Remote.Is(FSurveyInput::Focus);
    const bool Diving=W.Launch && W.Launch->HasTools();
    if(W.Launch)W.Launch->CheckDepth(Focus);
    Zoom=FMath::FInterpTo(Zoom,Focus && !Diving?1.f:0.f,Dt,10.f);
}

bool FFieldwork::Travel(float Dt,FVector& Walk)
{
    if(Notes.AtCamera() || Advance>.96f)
    {
        const auto& S=Stations[Current];
        if(Walk.SizeSquared()>.06 && Lean>.52f && Notes.AtCamera()){Read();return false;}
        W.Aim.Yaw=S.Bearing.Yaw+FMath::Clamp(FMath::FindDeltaAngleDegrees(S.Bearing.Yaw,W.Aim.Yaw),-17.,17.);
        W.Aim.Pitch=FMath::Clamp(W.Aim.Pitch,S.Bearing.Pitch-21.,S.Bearing.Pitch+21.);
        if(Lean<.78f)
        {
            W.Aim.Yaw=FMath::FInterpTo(W.Aim.Yaw,S.Bearing.Yaw,Dt,8.f);
            W.Aim.Pitch=FMath::FInterpTo(W.Aim.Pitch,S.Bearing.Pitch,Dt,8.f);
        }
        Walk=(S.StandHere()-W.GetActorLocation()).GetSafeNormal2D()*FMath::Min(1.,FVector::Dist2D(S.StandHere(),W.GetActorLocation())/26.);
        return true;
    }
    if(Seeking)
    {
        const auto& S=Stations[ToStation];FVector Delta=S.StandHere()-W.GetActorLocation();
        if(Beachward && W.Launch)
        {
            const auto P=W.GetActorLocation(),End=S.StandHere();
            const auto To=Lemuria::FStrandWalk::Next(P.X,P.Y,W.Launch->LadderX(),{End.X,End.Y});
            Delta=FVector(To.X,To.Y,End.Z)-P;
        }
        TimeLeft-=Dt;
        if(Walk.SizeSquared()>.06 || TimeLeft<=0 || Delta.Size2D()<13.){Seeking=false;Walk=FVector::ZeroVector;}
        else
        {
            // Look where you walk, and to the camera for the last steps.
            const double Ahead=Delta.Size2D()>350.?Delta.Rotation().Yaw:S.Bearing.Yaw;
            W.Aim.Yaw+=FMath::FindDeltaAngleDegrees(W.Aim.Yaw,Ahead)*FMath::Min(1.f,Dt*4.f);
            W.Aim.Pitch=FMath::FInterpTo(W.Aim.Pitch,-8.,Dt,5.f);
            Walk=Delta.GetSafeNormal2D()*FMath::Clamp(Delta.Size2D()/52.,.26,1.);
        }
    }
    else if(W.Spur && !Notes.Open)
    {
        const bool Free=Walk.SizeSquared()<=.06;
        if(W.Spur->Walk(Dt,Walk))return true;
        if(Leading)
        {
            const double Left=FVector::Dist2D(W.GetActorLocation(),Stations[0].StandHere());
            Seeking=Free && Lemuria::FFirstLead::Finish(Leading,!W.Spur->Goal().IsEmpty(),Left);
            Leading=false;ToStation=0;TimeLeft=15.;
        }
    }
    if(Notes.Open && Offered && !Listening)
    {
        Leaving=Walk.SizeSquared()>.06?Leaving+Dt:0.f;
        if(Leaving>.55f)Read();
    }
    if(Notes.Open)Walk*=.21;
    return false;
}

void FFieldwork::Prewarm(int32 Index)
{
    if(Index==6){Notes.Open=true;Raise=1;if(Display){Listening=true;Unfold=1;}}
    if(Index==8){Listening=false;Unfold=0;Turn=TurnTime*.6f;Spread(Notes.Spread(),true);}
    if(Index==13){Notes.Open=false;Current=0;Lean=1.;}
    if(Index==20)Reset();
}

void FFieldwork::Viewfinder(float Dt,float Set,float& FOV)
{
    const auto& S=Stations[Current];
    const float TargetFov=Current==1?23.9f-6.f*Zoom:63.f-7.f*Zoom;
    const float Glass=Ease((Lean-.72f)/.28f);
    FOV=FMath::Lerp(FMath::Lerp(FOV,52.f,Set),TargetFov,Glass);
    const double Shake=(FMath::Abs(FMath::FindDeltaAngleDegrees(LastTurn,W.Aim.Yaw))+FMath::Abs(W.Aim.Pitch-LastPitch))/FMath::Max(.001f,Dt);
    if(Notes.AtCamera() && Lean>.94f)Notes.Settle(Dt,FMath::FindDeltaAngleDegrees(S.Bearing.Yaw,W.Aim.Yaw),W.Aim.Pitch-S.Bearing.Pitch,Shake);
    LastTurn=W.Aim.Yaw;LastPitch=W.Aim.Pitch;
    W.Eye=FMath::Lerp(W.Eye,S.Finder()-W.Aim.Vector()*4.25,double(Set));
    if(Advance>1.f)W.View.Pitch+=.23f*FMath::Sin(22.4f*(1.28f-Advance));
    W.View.Roll*=1.-.94*Set;
    const bool InGlass=Lean>.765f;
    S.Sight->SetHiddenInGame(InGlass);S.Plate->SetHiddenInGame(InGlass);
    Rubber->SetHiddenInGame(!InGlass || FilmGate);Wire->SetHiddenInGame(!InGlass || FilmGate);
    const double HalfWidth=FMath::Tan(FMath::DegreesToRadians(FOV*.5f));
    const double Relief=9.45/HalfWidth;
    Rubber->SetWorldLocationAndRotation(W.Eye+W.View.Vector()*Relief,W.View);
    Wire->SetWorldLocationAndRotation(W.Eye+W.View.Vector()*(Relief*1.038),W.View);
    // Let the player lose the horizon briefly as the eye meets the cup,
    // and again when the leaf shutter operates. No camera cut or HUD.
    const float Seat=FMath::SmoothStep(.55f,.745f,Lean)*(1.f-FMath::SmoothStep(.795f,.997f,Lean));
    const float Stroke=1.f-Ease(FMath::Abs(Advance-1.21f)/.093f);
    const float Overlap=FMath::Max(Seat,Stroke);
    Stop->SetHiddenInGame(Overlap<.004f);
    const double Radius=FMath::Lerp(1.19,.322,double(Overlap))*HalfWidth*4.22/1.2;
    Stop->SetWorldScale3D(FVector(1.,Radius,Radius));
    Stop->SetWorldLocationAndRotation(W.Eye+W.View.Vector()*4.22,W.View);
    if(Lean==0 && !Notes.AtCamera())Current=-1;
}

void FFieldwork::SetPose(float Dt)
{
    if(!Display)return;
    if(Transit>0)
    {
        Transit=FMath::Max(0.f,Transit-Dt);
        if(Transit==0 && W.Sound)W.Sound->Handle(3);
    }
    Unfold=FMath::FInterpConstantTo(Unfold,Listening?1.f:0.f,Dt,Listening?2.45f:3.3f);
    FieldSet->SetHiddenInGame(Unfold<=0.f || Raise<=.006f);
    // Let the last letter fold away. Closing has already released its
    // channel; choosing a new one now would flash the main dispatch.
    if(Listening && Unfold>0 && Transit<=0)
    {
        const int32 Card=Story.ChannelIndex(Aside)*3+Story.Sent(Aside);
        if(Card!=Slip){Slip=Card;Display->SetScalarParameterValue(TEXT("Slip"),float(Slip));}
    }
}

void FFieldwork::Pose(float Dt)
{
    Gap=Lemuria::Opening(W.Clock);
    if(W.Water)W.Water->SetScalarParameterValue(TEXT("Flush"),float(Gap));
    if(Advance>0.f)
    {
        Advance=FMath::Max(0.f,Advance-Dt);
        if(Advance==0.f && NewPrint){NewPrint=false;Read();Offered=Notes.Open;}
    }
    Turn=FMath::Max(0.f,Turn-Dt);
    if(Turn==0 && (Printed!=Notes.Spread() || !Leaf->bHiddenInGame))Spread(Notes.Spread(),false);
    Lean=FMath::FInterpConstantTo(Lean,Notes.AtCamera() || Advance>.96f?1.f:0.f,Dt,1.48f);
    if(W.Water)W.Water->SetScalarParameterValue(TEXT("Analyser"),Current==1?Ease(Lean):0.f);
    Raise=FMath::FInterpConstantTo(Raise,Notes.Open?1.f:0.f,Dt,Notes.Open?1.64f:2.08f);
    SetPose(Dt);
    const float Set=Ease(Lean),Readiness=Ease(Raise),Panel=Ease(Unfold)*Readiness;
    float FOV=FMath::Lerp(88.f,47.f,Zoom);
    FOV=FMath::Lerp(FOV,65.f-3.5f*Zoom,Readiness);
    FOV=FMath::Lerp(FOV,56.f-4.f*Zoom,Panel);
    const float Turned=1.-Turn/TurnTime;
    const float Flick=FMath::Sin(Turn*PI/TurnTime);
    const float Bob=FMath::Sin(W.Clock*1.41f);
    if(Current>=0)Viewfinder(Dt,Set,FOV);
    W.Lens->SetFieldOfView(FOV);
    const bool Holding=Raise>.006f;
    Paper->SetHiddenInGame(!Holding);
    for(int32 I=0;I<2;++I)
    {
        Hands[I]->SetHiddenInGame(!Holding || !W.VisibleArms);
        if(W.Body.IsValidIndex(8+I))W.Body[8+I]->SetHiddenInGame(Holding || !W.VisibleArms);
    }
    if(!Holding)return;
    const float Away=1.f-Readiness;
    const float Reach=36.4f+3.1f*Away+1.6f*Flick-1.6f*Zoom;
    const FQuat Tilt=FRotator(-6.5f-44.f*Away-10.f*Flick+.283f*Bob,-3.2f+23.f*Away+9.f*Flick,1.4f+21.f*Away-8.f*Flick+.29f*FMath::Cos(W.Clock*1.2)).Quaternion();
    const FVector ReadBias(.64,1.32,-.69);
    const FVector Page=FVector(Readiness*Reach+Away*25.-2.4*Panel,-.36f+Away*14.f+.21f*Bob-7.15*Panel,.28f+Bob*.136f-36.f*Away-1.8f*Flick)+ReadBias*Panel;
    const FQuat C=W.View.Quaternion();const FQuat Q=C*Tilt;const FVector At=W.Eye+C.RotateVector(Page);
    Paper->SetWorldLocationAndRotation(At,Q);
    if(Unfold>0 && FieldSet)
    {
        // The narrow barrel of the reader is secured to the centre binding.
        const FVector Cradle(-.12,-1.32,0.);
        const FVector Hinge(-1.1,1.,0.);
        const FQuat Swing(FVector::UpVector,1.51*(1.-Ease(Unfold)));
        FieldSet->SetWorldLocationAndRotation(At+Q.RotateVector(Cradle+Hinge-Swing.RotateVector(Hinge)),Q*Swing);
    }
    if(Turn>0)
    {
        const auto Swing=FQuat(FVector::UpVector,PI*Ease((Turned-.12f)/.76f));
        Leaf->SetWorldLocationAndRotation(At+Q.RotateVector(FVector(-.62,0,0)),Q*Swing);
    }
    // The thumb lifts the corner with the fore-edge and lets the curve in
    // the stock carry the leaf over. The other hand catches it at the end.
    const double Catch=Ease((Turned-.57f)/.26f)*Ease((1.f-Turned)/.16f);
    const double Lift=Ease((Turned-.07f)/.20f)*Ease((.61f-Turned)/.29f);
    const double Release=Ease((Turned-.29f)/.12f)*Ease((.64f-Turned)/.21f);
    const FQuat RightTwist(FVector::UpVector,.26*Lift);
    const FQuat LeftTwist(FVector::UpVector,-.17*Catch);
    const FVector RightHeel(0,15.,-4.),LeftHeel(0,-15.,-4.);
    const FVector Right=FVector(-4.89*Lift,.58-.76*Lift+2.21*Release,-1.47+1.94*Lift)+RightHeel-RightTwist.RotateVector(RightHeel);
    const FVector Left=FVector(.024-2.27*Catch,-.23-1.28*Catch,-3.3+.82*Catch)+LeftHeel-LeftTwist.RotateVector(LeftHeel);
    Hands[0]->SetWorldLocationAndRotation(At+Q.RotateVector(Left),Q*LeftTwist);
    Hands[1]->SetWorldLocationAndRotation(At+Q.RotateVector(Right),Q*RightTwist);
}
