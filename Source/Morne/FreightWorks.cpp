#include "FreightWorks.h"
#include "IntakeCrew.h"
#include "RowLight.h"
#include "LampShade.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/TextureLightProfile.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "TextureResource.h"

namespace
{
    using FHoist=Lemuria::FBrakeRig;
    FVector Along(FHoist::V At){return FVector(At.X,At.Y,At.Z)*100.;}
    // What a hood leaves of its lamp, by elevation. Round, so one row does.
    UTextureLightProfile* HoodProfile()
    {
        using FShade=Lemuria::FLampShade;
        auto* Seen=NewObject<UTextureLightProfile>(GetTransientPackage(),NAME_None,RF_Transient);
        auto* Data=new FTexturePlatformData;
        Data->SizeX=FShade::Samples;Data->SizeY=1;Data->SetNumSlices(1);Data->PixelFormat=PF_FloatRGBA;
        auto* Mip=new FTexture2DMipMap(FShade::Samples,1);Data->Mips.Add(Mip);
        Mip->BulkData.Lock(LOCK_READ_WRITE);
        auto* Out=reinterpret_cast<FFloat16Color*>(Mip->BulkData.Realloc(FShade::Samples*sizeof(FFloat16Color)));
        for(int32 I=0;I<FShade::Samples;++I)
        {
            const float V=float(FShade::At(I));Out[I]=FFloat16Color(FLinearColor(V,V,V,1.f));
        }
        Mip->BulkData.Unlock();
        Seen->SetPlatformData(Data);Seen->SRGB=false;Seen->NeverStream=true;Seen->TextureMultiplier=1.f;
        Seen->UpdateResource();return Seen;
    }
}

UStaticMeshComponent* FFreightWorks::Add(FPiece Piece,const TCHAR* Name,const TCHAR* Material,const FTransform& Frame)
{
    auto* Part=Piece(Name);
    if(!Part)return nullptr;
    Pieces.Add(Part);
    if(!Part->IsRegistered() || !Part->GetMaterial(0) || Part->GetMaterial(0)->GetName()!=Material)return nullptr;
    Part->SetWorldTransform(Frame);
    return Part;
}

void FFreightWorks::Clear()
{
    ClearRow();Closed=nullptr;
    for(auto* Part:Pieces)Part->DestroyComponent();
    Pieces.Reset();Visible=false;
    Bed=Rings=Wheel=Shoe=Left=Right=Fork=Hatch=nullptr;
}

bool FFreightWorks::Mount(FPiece Piece,const FTransform& Frame)
{
    const auto Iron=[&](const TCHAR* Name){return Add(Piece,Name,TEXT("M_SurveyMetal"),Frame);};
    Closed=Add(Piece,TEXT("SM_Undercroft"),TEXT("M_Spillway"),Frame);
    if(Closed && Add(Piece,TEXT("SM_FreightStair"),TEXT("M_Spillway"),Frame) && Iron(TEXT("SM_FreightFrame")))
    {
        Bed=Iron(TEXT("SM_FreightTray"));Rings=Iron(TEXT("SM_FreightRings"));
        Wheel=Iron(TEXT("SM_FreightWheel"));Shoe=Iron(TEXT("SM_FreightShoe"));
        Left=Iron(TEXT("SM_FreightLine"));Right=Iron(TEXT("SM_FreightLine"));
        Fork=Iron(TEXT("SM_FreightFork"));Hatch=Iron(TEXT("SM_FreightHatch"));
        if(Bed && Rings && Wheel && Shoe && Left && Right && Fork && Hatch)return true;
    }
    Clear();return false;
}

void FFreightWorks::ClearRow()
{
    for(auto* Part:RowPieces)Part->DestroyComponent();
    for(auto* Lamp:Lamps)Lamp->DestroyComponent();
    RowPieces.Reset();Flags.Reset();Lamps.Reset();RowShown=false;Bread=Fruit=nullptr;
}

bool FFreightWorks::OpenRow(FPiece Piece,const FTransform& Frame)
{
    // Keep the uncut room until even the far end of the walk is ready.
    // Partial kit can never leave a hole, a visible bulb or a working door.
    if(!Closed || !Bed || Visible || !RowPieces.IsEmpty())return false;
    const auto Refuse=[this](){ClearRow();return false;};
    const auto Fit=[&](const TCHAR* Name,const TCHAR* Surface,const FTransform& At)
    {
        const int32 Count=Pieces.Num();
        auto* Part=Add(Piece,Name,Surface,At);
        if(Pieces.Num()>Count)RowPieces.Add(Pieces.Pop());
        return Part;
    };
    auto* Passage=Fit(TEXT("SM_WashPass"),TEXT("M_Spillway"),Frame);
    auto* Stair=Fit(TEXT("SM_GlassTurn"),TEXT("M_Spillway"),Frame);
    if(!Passage || !Stair)return Refuse();
    Flags.Add(Passage);Flags.Add(Stair);
    for(int32 I=1;I<=4;++I)
    {
        const auto Course=[&](const TCHAR* Kind)
        {
            const FString Mesh=FString::Printf(TEXT("%s%d"),Kind,I);
            return Fit(*Mesh,TEXT("M_RowStone"),Frame);
        };
        auto* Paving=Course(TEXT("SM_RowFlags"));
        if(!Paving || !Course(TEXT("SM_RowNorth")) || !Course(TEXT("SM_RowSouth")) ||
           !Course(TEXT("SM_RowSoffit")))return Refuse();
        Flags.Add(Paving);
    }
    if(!Fit(TEXT("SM_BreadOven"),TEXT("M_Spillway"),Frame) ||
       !Fit(TEXT("SM_OvenStock"),TEXT("M_SurveyMetal"),Frame))return Refuse();
    Bread=Fit(TEXT("SM_MarkedLoaf"),TEXT("M_SurveyMetal"),FTransform(FVector(9876.,-1415.,126.))*Frame);
    if(!Bread)return Refuse();
    auto* Owner=Closed->GetOwner();
    const auto Return=[&](FVector Point,double Reach,double Lumens,float Radius,bool Warm)
    {
        auto* L=NewObject<UPointLightComponent>(Owner);
        L->SetMobility(EComponentMobility::Movable);L->SetupAttachment(Owner->GetRootComponent());
        L->SetAbsolute(true,true,true);L->SetWorldLocation(Frame.TransformPosition(Point*100.));
        L->SetUseInverseSquaredFalloff(true);L->SetIntensityUnits(ELightUnits::Lumens);
        L->SetSourceRadius(Radius);L->SetSoftSourceRadius(Radius);
        L->SetAttenuationRadius(float(100.*Reach));L->SetIntensity(float(Lumens));
        L->SetLightColor(Warm?FLinearColor(.99f,.635f,.32f):FLinearColor(.74f,.91f,1.f));
        L->SetCastShadows(true);L->SetVisibility(false);
        Owner->AddInstanceComponent(L);L->RegisterComponent();Lamps.Add(L);
        return L->IsRegistered();
    };
    for(const auto& S:Lemuria::FRowLight::Seats)
    {
        const FTransform At(FRotator(0.,S.Quarter?90.:0.,0.),FVector(S.X,S.Y,S.Z)*100.);
        if(!Fit(TEXT("SM_GatherLight"),TEXT("M_SurveyMetal"),At*Frame))return Refuse();
        auto* Glass=Fit(TEXT("SM_GatherLens"),TEXT("M_GatherLens"),At*Frame);
        float Day=0.f;
        if(!Glass || !Glass->GetMaterial(0)->GetScalarParameterValue(TEXT("Daylight"),Day) || Day<=0.f)return Refuse();
        const auto Beam=S.Throw();
        const auto Ahead=S.Quarter?FVector(-.074,0.,0.):FVector(0.,.074,0.);
        if(!Return(FVector(Beam.X,Beam.Y,Beam.Z)+Ahead,S.Range,S.Candle*Day,5.5f,!S.Quarter))return Refuse();
    }
    // In the market the lamp itself hangs there, a bowl seven centimetres in
    // radius. A larger source smears its light over the wet floor like mist.
    const auto Hung=[](const auto& B){return B.X>26.7 && B.X<57.6;};
    // The hoods keep it off the ceiling, which the water would mirror. That
    // shade is in the light itself: cast by a mesh it was a disc or grain.
    auto* Hood=HoodProfile();
    for(const auto& B:Lemuria::FRowLight::Bays)
    {
        if(!Return(FVector(B.X,B.Y,B.Z),B.Range,B.Candle,Hung(B)?7.f:24.f,B.Warm))return Refuse();
        if(!Hung(B))continue;
        auto* L=Lamps.Last();L->SetSoftSourceRadius(0.f);
        L->SetWorldRotation(FRotator(-90.,0.,0.));L->SetIESTexture(Hood);
    }
    // The hood hangs a hand above a source that has to reach the floor. Lit by
    // that it is a white disc, so the metal answers to its own small flame.
    const auto OnMetal=[&](double PX,double PY,double PZ,double Lumens,bool Warm)
    {
        if(!Return(FVector(PX,PY,PZ),.85,Lumens,2.4f,Warm))return false;
        auto* L=Lamps.Last();L->SetCastShadows(false);L->SetLightingChannels(false,true,false);
        L->SetIndirectLightingIntensity(0.f);L->SetVolumetricScatteringIntensity(0.f);
        return true;
    };
    for(const auto& B:Lemuria::FRowLight::Bays)
        if(Hung(B) && !OnMetal(B.X,B.Y,B.Z+.012,B.Warm?52.:44.,B.Warm))return Refuse();
    for(const auto& B:Lemuria::FRowLight::Stalls)
        if(!OnMetal(B.X,B.Y,B.Z+.012,20.,true))return Refuse();
    for(const auto& B:Lemuria::FRowLight::Stalls)
        if(!Return(FVector(B.X,B.Y,B.Z),B.Range,B.Candle,5.f,true))return Refuse();
    // Goods are dressing. An older kit opens on bare counters, never a wall.
    const auto Dress=[&](const TCHAR* Name,const TCHAR* Surface)
    {
        const int32 Count=RowPieces.Num();
        auto* Part=Fit(Name,Surface,Frame);
        if(!Part && RowPieces.Num()>Count)RowPieces.Pop()->DestroyComponent();
        if(!Part)UE_LOG(LogTemp,Warning,TEXT("LEMURIA %s unavailable; the market remains open"),Name);
        return Part;
    };
    Dress(TEXT("SM_MarketStock"),TEXT("M_SurveyMetal"));
    Dress(TEXT("SM_MarketAwning"),TEXT("M_MarketCanvas"));
    Fruit=Dress(TEXT("SM_Guava"),TEXT("M_SurveyMetal"));
    // Bread for the carrier, the morning's count, and what the oven lives on.
    Dress(TEXT("SM_BakeryEnd"),TEXT("M_SurveyMetal"));
    Dress(TEXT("SM_BakeryCloth"),TEXT("M_BakeryCloth"));
    // The porter's spills, where they lie in the joints of the floor.
    if(auto* Spill=Dress(TEXT("SM_MarketSpill"),TEXT("M_RowStone")))Spill->SetCastShadow(false);
    // Bulb and hood sit on the light they stand for. Neither may shade it.
    if(auto* Hoods=Dress(TEXT("SM_MarketHood"),TEXT("M_SurveyMetal")))
    {
        Hoods->SetCastShadow(false);Hoods->SetLightingChannels(false,true,false);
    }
    // They give the light; none of it falls on them.
    for(auto* Lit:{Dress(TEXT("SM_MarketGlow"),TEXT("M_MarketBowl")),Dress(TEXT("SM_MarketFire"),TEXT("M_MarketFlame"))})
    {
        if(!Lit)continue;
        Lit->SetCastShadow(false);Lit->SetLightingChannels(false,false,true);
    }
    Pieces.RemoveSingle(Closed);Closed->DestroyComponent();Closed=nullptr;
    return true;
}

void FFreightWorks::DisplayRow(bool Show)
{
    if(RowShown==Show || RowPieces.IsEmpty())return;
    for(auto* Part:RowPieces)Part->SetHiddenInGame(!Show);
    for(auto* Lamp:Lamps)Lamp->SetVisibility(Show);
    RowShown=Show;
}

bool FFreightWorks::RowFloor(const FTransform& Frame) const
{
    if(!RowShown || Flags.Num()!=6 || Closed)return false;
    for(const auto* Part:Flags)
        if(Part->bHiddenInGame || !Part->IsRegistered() || !Part->GetComponentTransform().Equals(Frame,.001))return false;
    return true;
}

bool FFreightWorks::RowLight(const FVector& Eye) const
{
    // Local source reach, not visibility through the lining or a claim
    // about pixel values. Test the latter from the actual player camera.
    for(const auto* L:Lamps)
        if(L->IsRegistered() && L->IsVisible() && L->Intensity>0.f &&
           FVector::DistSquared(Eye,L->GetComponentLocation())<FMath::Square(L->AttenuationRadius))return true;
    return false;
}

bool FFreightWorks::Seal(FPiece Piece,const FTransform& Frame)
{
    // Use the stop already required in the pressure court. Close the upper
    // doorway and lay one flat across the cut, just below the paving.
    const FTransform Door(FVector(10814.,902.,0.));
    const FTransform Plate(FQuat(FVector::YAxisVector,UE_DOUBLE_PI*.5),
                           FVector(10573.,629.2,12.),FVector(.50,.54,.27));
    if(Add(Piece,TEXT("SM_Sluice"),TEXT("M_Spillway"),Door*Frame) &&
       Add(Piece,TEXT("SM_Sluice"),TEXT("M_Spillway"),Plate*Frame))return true;
    Clear();return false;
}

void FFreightWorks::Hide()
{
    for(auto* Part:Pieces)Part->SetHiddenInGame(true);
    Visible=false;
}

void FFreightWorks::Draw(const FHoist& Rig,const FTransform& Frame)
{
    if(Bed)
    {
        Bed->SetWorldTransform(FTransform(Along(Rig.Tray))*Frame);
        Rings->SetWorldTransform(FTransform(Along(Rig.Rings))*Frame);
        Fork->SetWorldTransform(FTransform(Along(Rig.Finger))*Frame);
        Hatch->SetWorldTransform(FTransform(Along(Rig.Hatch))*Frame);
        const FVector Hub=Along({FHoist::RopeX,FHoist::Mid,FHoist::Axle});
        Wheel->SetWorldTransform(FTransform(FQuat(FVector::XAxisVector,Rig.Turn),Hub)*Frame);
        Shoe->SetWorldTransform(FTransform(Hub+FVector(0.,0.,Rig.Shoe*100.))*Frame);
        const auto Line=[&](UStaticMeshComponent* Part,FHoist::V Stop,double Length)
        {
            const FVector Lower=Along({FHoist::RopeX,Stop.Y,Stop.Z+FHoist::Knot});
            Part->SetWorldTransform(FTransform(FQuat::Identity,Lower,FVector(1.,1.,Length))*Frame);
        };
        Line(Left,Rig.Tray,Rig.Left);Line(Right,Rig.Rings,Rig.Right);
    }
    if(!Visible)
    {
        for(auto* Part:Pieces)Part->SetHiddenInGame(false);
        Visible=true;
    }
}

void FFreightWorks::Describe(FJsonObject& Out,const FIntakeCrew& Crew,const FTransform& Frame,
                              const FVector& Eye,TFunctionRef<bool(FVector)> InFrame) const
{
    if(!Visible || !Bed || Bed->bHiddenInGame)return;
    // Through the inspection bay only. The slab, rails and cabinet are
    // visual geometry. Never infer a load on the other side of a shutter.
    const FVector P=Frame.InverseTransformPosition(Eye)*.01;
    if(P.X<104.7 || P.X>105.39 || P.Y<5.38 || P.Y>6.40 || P.Z< -1.98 || P.Z> -1.83)return;
    const auto Shown=[&](const UStaticMeshComponent* Part,FVector Offset)
    {
        return !Part->bHiddenInGame && InFrame(Part->GetComponentTransform().TransformPosition(Offset));
    };
    const auto Local=[&](const UStaticMeshComponent* Part)
    {
        return Frame.InverseTransformPosition(Part->GetComponentLocation())*.01;
    };
    const double Z=Local(Bed).Z;
    if(Z<=-1.42 && Shown(Bed,FVector(-23.4,0.,1.2)))Out.SetNumberField(TEXT("freight_z"),Z);
    if(P.Y>=5.74 && P.Y<=6.21 && Shown(Hatch,FVector(-2.1,-4.,16.7)))
        Out.SetNumberField(TEXT("hatch_lift"),Local(Hatch).Z-Lemuria::FBrakeRun::Foot);
    // Inspect the near slip of the top disc. At the two edges of the
    // opening the nearer side of the stack changes with the observer.
    if(Z> -2.50 || Local(Fork).X>106.34)return;
    const int32 Count=Crew.OnTray();
    if(!Count)
    {
        if(Shown(Bed,FVector(-10.,7.1,0.)))Out.SetNumberField(TEXT("freight_load"),0);
        return;
    }
    const auto* Top=Crew.LoadPart(Count);
    if(Shown(Top,FVector(9.4,P.Y<5.98?4.:-4.,4.2)))Out.SetNumberField(TEXT("freight_load"),Count);
}
