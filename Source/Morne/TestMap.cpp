#include "BeachWalker.h"
#include "Downwind.h"
#include "Fieldwork.h"
#include "Places.h"
#include "Skiff.h"
#include "Spur.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SCanvas.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/Text/STextBlock.h"

using Lemuria::FPlace;
using Lemuria::Places;
using Lemuria::PlaceCount;

namespace
{
    // Metres of the level covered by the coast sheet, and of the hall by the
    // city sheet, with the size of each on screen.
    constexpr double CoastWest=-800.,CoastSouth=-1050.,CoastWide=1050.,CoastTall=1950.;
    constexpr double CityWest=22.,CitySouth=-17.,CityWide=92.,CityTall=30.;
    const FVector2D CoastSize(323.,600.),CitySize(690.,225.);

    FVector2D OnCoast(double X,double Y)
    {
        return FVector2D((X-CoastWest)/CoastWide*CoastSize.X,(1.-(Y-CoastSouth)/CoastTall)*CoastSize.Y);
    }
    FVector2D OnCity(double X,double Y)
    {
        return FVector2D((X-CityWest)/CityWide*CitySize.X,(1.-(Y-CitySouth)/CityTall)*CitySize.Y);
    }
    template<class TColour> UTexture2D* Sheet(FVector2D Size,TColour Colour)
    {
        const int32 Wide=2*int32(Size.X),Tall=2*int32(Size.Y);
        TArray<FColor> Cells;Cells.SetNumUninitialized(Wide*Tall);
        for(int32 Y=0;Y<Tall;++Y)for(int32 X=0;X<Wide;++X)
            Cells[Y*Wide+X]=Colour((X+.5)/Wide,1.-(Y+.5)/Tall);
        auto* Page=UTexture2D::CreateTransient(Wide,Tall,PF_B8G8R8A8,NAME_None,
            TConstArrayView64<uint8>(reinterpret_cast<const uint8*>(Cells.GetData()),int64(Cells.Num())*4));
        if(Page){Page->SRGB=true;Page->UpdateResource();}
        return Page;
    }
}

// Test builds only. Pick a place; the walker does the travelling.
class SPlaces final : public SCompoundWidget
{
public:
    SLATE_BEGIN_ARGS(SPlaces) {}
    SLATE_END_ARGS()
    static constexpr int32 Own=-2;
    int32 Choice=-1;
    bool Finished=false;

    void Construct(const FArguments&,UTexture2D* CoastPage,UTexture2D* CityPage,const TArray<FVector2D>& Pins,bool Visiting)
    {
        Coast.SetResourceObject(CoastPage);Coast.ImageSize=CoastSize;Coast.DrawAs=ESlateBrushDrawType::Image;
        City.SetResourceObject(CityPage);City.ImageSize=CitySize;City.DrawAs=ESlateBrushDrawType::Image;
        Pin.SetNormal(FSlateRoundedBoxBrush(Gold,11.f)).SetHovered(FSlateRoundedBoxBrush(Paper,11.f)).SetPressed(FSlateRoundedBoxBrush(Paper,11.f));
        Line.SetNormal(FSlateRoundedBoxBrush(FLinearColor::Transparent,4.f))
            .SetHovered(FSlateRoundedBoxBrush(FLinearColor(1,1,1,.10f),4.f))
            .SetPressed(FSlateRoundedBoxBrush(FLinearColor(1,1,1,.16f),4.f));
        auto CoastMap=SNew(SCanvas)+SCanvas::Slot().Position(FVector2D::ZeroVector).Size(CoastSize)[SNew(SImage).Image(&Coast)];
        auto CityMap=SNew(SCanvas)+SCanvas::Slot().Position(FVector2D::ZeroVector).Size(CitySize)[SNew(SImage).Image(&City)];
        auto Shore=SNew(SVerticalBox),Town=SNew(SVerticalBox);
        Shore->AddSlot().AutoHeight().Padding(8,0,0,4)[Label(TEXT("Shore and sea"),14,Gold)];
        Town->AddSlot().AutoHeight().Padding(8,0,0,4)[Label(TEXT("Lemuria"),14,Gold)];
        for(int32 I=0;I<PlaceCount;++I)
        {
            const bool InCity=Places[I].Kind==FPlace::City;
            const FString Number=FString::FromInt(I+1);
            (InCity?CityMap:CoastMap)->AddSlot().Position(Pins[I]-FVector2D(11.,11.)).Size(FVector2D(22.,22.))
            [
                SNew(SButton).ButtonStyle(&Pin).ContentPadding(FMargin(0)).HAlign(HAlign_Center).VAlign(VAlign_Center)
                .ToolTipText(FText::FromString(ANSI_TO_TCHAR(Places[I].Name)))
                .OnClicked_Lambda([this,I]{return Pick(I);})
                [Label(*Number,11,Ink)]
            ];
            const FString Caption=Number+TEXT("   ")+ANSI_TO_TCHAR(Places[I].Name);
            auto Button=SNew(SButton).ButtonStyle(&Line).ContentPadding(FMargin(8,6)).HAlign(HAlign_Left)
                .OnClicked_Lambda([this,I]{return Pick(I);})[Label(*Caption,15,Paper)];
            if(!I)First=Button;
            (InCity?Town:Shore)->AddSlot().AutoHeight()[Button];
        }
        ChildSlot
        [
            SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
            .BorderBackgroundColor(FLinearColor(0,.01f,.01f,.45f)).Padding(20)
            [
                SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)
                .HAlign(HAlign_Center).VAlign(VAlign_Center)
                [
                    SNew(SBorder).BorderImage(&Panel).Padding(28)
                    [
                        SNew(SHorizontalBox)
                        +SHorizontalBox::Slot().AutoWidth()
                        [SNew(SBox).WidthOverride(CoastSize.X).HeightOverride(CoastSize.Y)[CoastMap]]
                        +SHorizontalBox::Slot().AutoWidth().Padding(28,0,0,0)
                        [
                            SNew(SBox).WidthOverride(CitySize.X)
                            [
                                SNew(SVerticalBox)
                                +SVerticalBox::Slot().AutoHeight()[Label(TEXT("Test map"),26,Paper)]
                                +SVerticalBox::Slot().AutoHeight().Padding(0,4,0,14)
                                [Label(Visiting?TEXT("You are on a test visit. Nothing here is saved."):TEXT("Choose a place to go there now. Your saved game is not changed."),13,Paper)]
                                +SVerticalBox::Slot().AutoHeight()
                                [SNew(SBox).HeightOverride(CitySize.Y)[CityMap]]
                                +SVerticalBox::Slot().AutoHeight().Padding(0,14,0,0)
                                [
                                    SNew(SHorizontalBox)
                                    +SHorizontalBox::Slot().FillWidth(1.f)[Shore]
                                    +SHorizontalBox::Slot().FillWidth(1.f)
                                    [
                                        SNew(SVerticalBox)
                                        +SVerticalBox::Slot().AutoHeight()[Town]
                                        +SVerticalBox::Slot().AutoHeight().Padding(0,8,0,0)
                                        [
                                            SNew(SButton).ButtonStyle(&Line).ContentPadding(FMargin(8,6)).HAlign(HAlign_Left)
                                            .OnClicked_Lambda([this,Visiting]{return Pick(Visiting?Own:-1);})
                                            [Label(Visiting?TEXT("Back to my saved game"):TEXT("Close"),15,Gold)]
                                        ]
                                    ]
                                ]
                            ]
                        ]
                    ]
                ]
            ]
        ];
    }
    TSharedPtr<SWidget> Start() const {return First;}
    virtual FReply OnPreviewKeyDown(const FGeometry& Geometry,const FKeyEvent& Event) override
    {
        const FKey Key=Event.GetKey();
        if(Key==EKeys::V || Key==EKeys::Escape || Key==EKeys::Gamepad_FaceButton_Right)
        {
            if(!Event.IsRepeat())Pick(-1);
            return FReply::Handled();
        }
        return SCompoundWidget::OnPreviewKeyDown(Geometry,Event);
    }
    virtual FReply OnMouseButtonDown(const FGeometry&,const FPointerEvent&) override
    {
        return First?FReply::Handled().SetUserFocus(First.ToSharedRef()):FReply::Handled();
    }
private:
    const FLinearColor Ink{.004f,.009f,.007f},Paper{1,.92f,.76f},Gold{.92f,.65f,.31f};
    FSlateRoundedBoxBrush Panel{Ink,7.f};
    FSlateBrush Coast,City;
    FButtonStyle Pin,Line;
    TSharedPtr<SWidget> First;

    FReply Pick(int32 Id){Choice=Id;Finished=true;return FReply::Handled();}
    TSharedRef<STextBlock> Label(const TCHAR* Caption,float Size,FLinearColor Colour) const
    {
        return SNew(STextBlock).Text(FText::FromString(Caption))
            .Font(FCoreStyle::GetDefaultFontStyle("Regular",Size)).ColorAndOpacity(Colour);
    }
};

FVector FFieldwork::PlaceAt(int32 Id) const
{
    switch(Places[Id].Kind)
    {
    case FPlace::FirstCamera:return Stations[0].StandHere();
    case FPlace::HighCamera:case FPlace::Wing:return Stations[1].StandHere();
    case FPlace::Path:return W.Spur->AtDistance(481.11);
    case FPlace::Launch:return FVector(W.Launch->LadderX(),-300.,0.);
    case FPlace::Reef:return FVector(-41400.,-56800.,0.);
    case FPlace::Dive:{const auto B=Lemuria::FWeir::Berth();return FVector(B.X,B.Y,0.)*100.;}
    default:return FVector(-585.,1155.,0.);
    }
}

bool FFieldwork::Visit(int32 Id)
{
    if(!W.Launch || !W.Spur || !W.Sail || Stations.Num()!=2 || Id>=PlaceCount)return false;
    if(Id>=0 && !Visiting)
    {
        // Put the player's own book away unread. A test never writes to it.
        Visiting=true;OwnSave=AllowSave;OwnStory=Story;OwnPrints=Notes.Count();
    }
    StopSteering();
    if(Id<0)
    {
        if(Visiting){Story=OwnStory;Notes.Restore(OwnPrints);AllowSave=OwnSave;Visiting=false;}
        W.Arrive(false);
        UE_LOG(LogTemp,Display,TEXT("LEMURIA back to the saved game"));
        return true;
    }
    AllowSave=false;
    const auto& Place=Places[Id];
    const int32 Prints=Place.Kind<=FPlace::FirstCamera?0:Place.Kind<=FPlace::HighCamera?1:2;
    Story=Lemuria::FExpeditionState();
    Notes.Restore(Prints);
    Story.RestoreSaved(Prints,Place.Kind==FPlace::City,Lemuria::EDryGardenState::Closed);
    W.Arrive(false); // clears the boat, the wing, the book and every footprint
    const FVector At=Place.Kind==FPlace::City?FVector::ZeroVector:PlaceAt(Id);
    bool There=true;
    switch(Place.Kind)
    {
    case FPlace::Shore:break;
    case FPlace::FirstCamera:case FPlace::HighCamera:
    {
        const auto& Rig=Stations[Place.Kind==FPlace::HighCamera?1:0];
        W.Place(At.X,At.Y,Rig.Bearing.Yaw,Rig.Bearing.Pitch);break;
    }
    case FPlace::Path:W.Place(At.X,At.Y,80.11,4.);break;
    case FPlace::Wing:W.Place(At.X,At.Y,-4.6,-37.);break;
    case FPlace::Launch:W.Place(At.X,At.Y,-90.,-9.);break;
    case FPlace::Reef:There=W.Launch->RehearsePass();break;
    case FPlace::Dive:There=W.Launch->RehearseCourt();break;
    case FPlace::City:There=W.Launch->RehearseCity(Place.X,Place.Y,Place.Yaw,Place.Eye);break;
    }
    if(!There)W.Arrive(false);
    UE_LOG(LogTemp,Display,TEXT("LEMURIA test visit %d %s: %s"),Id+1,ANSI_TO_TCHAR(Place.Name),There?TEXT("there"):TEXT("no room, back at the beach"));
    return There;
}

void ABeachWalker::OpenPlaces(APlayerController& PC)
{
    auto* Viewport=GetWorld()->GetGameViewport();
    if(!Viewport || !Field || !Launch || !Spur)return;
    if(MapPages.IsEmpty())
    {
        TArray<FVector> Way;
        for(double D=0.;D<4000.;D+=3.)
        {
            const auto P=Spur->AtDistance(D)*.01;
            if(!Way.IsEmpty() && P.Equals(Way.Last(),1.e-3))break;
            Way.Add(P);
        }
        MapPages.Add(Sheet(CoastSize,[&](double U,double V)
        {
            const double X=CoastWest+U*CoastWide,Y=CoastSouth+V*CoastTall;
            for(const auto& P:Way)if(FMath::Square(P.X-X)+FMath::Square(P.Y-Y)<FMath::Square(4.2))return FColor(236,205,140);
            // The survey meets the beach along a seam too steep for a chart.
            const double Depth=Y>46.?-16.:FMath::Min(Launch->BedAt(X,Y),1.2+.12*(46.-Y));
            if(Depth<=0.)return Y>46.?FColor(52,74,48):FColor(196,178,134);
            const float Deep=float(FMath::Pow(FMath::Clamp(Depth/28.,0.,1.),.55));
            return FLinearColor::LerpUsingHSV(FLinearColor(.16f,.52f,.50f),FLinearColor(.008f,.05f,.10f),Deep).ToFColor(true);
        }));
        MapPages.Add(Sheet(CitySize,[](double U,double V)
        {
            using G=Lemuria::FGardenPlan;
            const double X=CityWest+U*CityWide,Y=CitySouth+V*CityTall;
            G Plan;Plan.Available=Plan.Street=Plan.Freight=Plan.Glass=true;
            if(Lemuria::FGlassRow::Areas(X,Y))return FColor(186,166,122);
            if(Plan.Contains(X,Y))return FColor(150,160,124);
            if(X>108.8 && X<109.9 && Y>-10. && Y<10.3)return FColor(122,112,92);
            if(FMath::Abs(Y)<2.4 && X<79.)return FColor(24,74,84);
            if(X>=79. && X<97.6 && FMath::Abs(Y)<4.2)return FColor(92,96,86);
            return FColor(20,26,24);
        }));
    }
    TArray<FVector2D> Pins;
    for(int32 I=0;I<PlaceCount;++I)
    {
        const auto& P=Places[I];
        const FVector At=P.Kind==FPlace::City?FVector(P.X,P.Y,0.):Field->PlaceAt(I)*.01;
        Pins.Add((P.Kind==FPlace::City?OnCity(At.X,At.Y):OnCoast(At.X,At.Y))+FVector2D(P.PinX,P.PinY));
    }
    Chooser=SNew(SPlaces,MapPages[0],MapPages[1],Pins,Field->OnVisit());
    Viewport->AddViewportWidgetContent(Chooser.ToSharedRef(),10);
    PC.FlushPressedKeys();
    PC.SetShowMouseCursor(true);
    PC.SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Chooser->Start()).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
}

bool ABeachWalker::ChoosePlace(APlayerController& PC)
{
#if UE_BUILD_SHIPPING
    return false;
#else
    if(!Chooser)
    {
        if(!PC.WasInputKeyJustPressed(EKeys::V) || GetWorld()->WorldType!=EWorldType::Game)return false;
        OpenPlaces(PC);
        return Chooser.IsValid();
    }
    if(!Chooser->Finished)return true;
    const int32 Choice=Chooser->Choice;
    if(auto* Viewport=GetWorld()->GetGameViewport())Viewport->RemoveViewportWidgetContent(Chooser.ToSharedRef());
    Chooser.Reset();
    PC.FlushPressedKeys();
    PC.SetShowMouseCursor(false);
    PC.SetInputMode(FInputModeGameOnly());
    if(Choice!=-1)
    {
        Field->Visit(Choice);
        if(PC.PlayerCameraManager)PC.PlayerCameraManager->SetGameCameraCutThisFrame();
    }
    return true;
#endif
}
