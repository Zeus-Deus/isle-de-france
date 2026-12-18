#include "BeachWalker.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/ConfigCacheIni.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SSlider.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScaleBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/Text/STextBlock.h"

// Standalone player only. Slate edits a copy and never holds the pawn.
class SShoreSettings final : public SCompoundWidget
{
public:
    SLATE_BEGIN_ARGS(SShoreSettings) {}
    SLATE_END_ARGS()
    Shore::FPreferences Values;
    bool Finished=false;
    TSharedPtr<SSlider> Volume,Look;

    void Construct(const FArguments&,Shore::FPreferences Initial)
    {
        Values=Initial;
        // The default editor slider multiplies its dark bar texture by the
        // tint. Use solid brushes so the track stays visible over the grove.
        const FSlateRoundedBoxBrush Bar(FLinearColor(.24f,.30f,.27f),3.f);
        const FSlateRoundedBoxBrush Thumb(Gold,11.f,FVector2f(22,22));
        Rail.SetNormalBarImage(Bar).SetHoveredBarImage(Bar).SetBarThickness(5.f)
            .SetNormalThumbImage(Thumb).SetHoveredThumbImage(FSlateRoundedBoxBrush(Paper,11.f,FVector2f(22,22)));
        Action.SetNormal(FSlateRoundedBoxBrush(Paper,4.f))
              .SetHovered(FSlateRoundedBoxBrush(Gold,4.f))
              .SetPressed(FSlateRoundedBoxBrush(Gold*.85f,4.f));
        Secondary.SetNormal(FSlateRoundedBoxBrush(FLinearColor::Transparent,4.f))
                 .SetHovered(FSlateRoundedBoxBrush(FLinearColor(1,1,1,.08f),4.f))
                 .SetPressed(FSlateRoundedBoxBrush(FLinearColor(1,1,1,.14f),4.f));
        ChildSlot
        [
            SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
            .BorderBackgroundColor(FLinearColor(0,.01f,.01f,.32f)).Padding(20)
            [
                SNew(SScaleBox).Stretch(EStretch::ScaleToFit).StretchDirection(EStretchDirection::DownOnly)
                .HAlign(HAlign_Center).VAlign(VAlign_Center)
                [
                    SNew(SBox).WidthOverride(496)
                    [
                        SNew(SBorder).BorderImage(&Panel).Padding(32)
                        [
                            SNew(SVerticalBox)
                            +SVerticalBox::Slot().AutoHeight().Padding(0,0,0,22)
                            [Label(TEXT("Settings"),28)]
                            +SVerticalBox::Slot().AutoHeight()[Row(false)]
                            +SVerticalBox::Slot().AutoHeight().Padding(0,18,0,0)[Row(true)]
                            +SVerticalBox::Slot().AutoHeight()[Label(TEXT("Mouse and right stick"),13)]
                            +SVerticalBox::Slot().AutoHeight().Padding(0,28,0,0)
                            [
                                SNew(SHorizontalBox)
                                +SHorizontalBox::Slot().AutoWidth()
                                [
                                    SNew(SButton).ButtonStyle(&Secondary).ContentPadding(FMargin(8,12))
                                    .OnClicked_Lambda([this]{Values={};return FReply::Handled();})
                                    [Label(TEXT("Reset defaults"),14)]
                                ]
                                +SHorizontalBox::Slot().HAlign(HAlign_Right)
                                [
                                    SNew(SButton).ButtonStyle(&Action).ContentPadding(FMargin(26,12))
                                    .OnClicked_Lambda([this]{Finished=true;return FReply::Handled();})
                                    [SNew(STextBlock).Text(FText::FromString(TEXT("Done")))
                                        .Font(FCoreStyle::GetDefaultFontStyle("Bold",14)).ColorAndOpacity(Ink)]
                                ]
                            ]
                        ]
                    ]
                ]
            ]
        ];
    }

    virtual FReply OnPreviewKeyDown(const FGeometry& Geometry,const FKeyEvent& Event) override
    {
        const FKey Key=Event.GetKey();
        if(Key==EKeys::O || Key==EKeys::Escape || Key==EKeys::Gamepad_FaceButton_Right || Key==EKeys::Gamepad_Special_Right)
        {
            if(!Event.IsRepeat())Finished=true;
            return FReply::Handled();
        }
        if(Key==EKeys::M)
        {
            if(!Event.IsRepeat())Values.Mute();
            return FReply::Handled();
        }
        if(Key==EKeys::Home || Key==EKeys::End)
        {
            if(Volume->HasKeyboardFocus())Values.SetVolume(Key==EKeys::Home?0:100);
            else if(Look->HasKeyboardFocus())Values.SetSensitivity(Key==EKeys::Home?25:300);
            return FReply::Handled();
        }
        return SCompoundWidget::OnPreviewKeyDown(Geometry,Event);
    }
    virtual FReply OnMouseButtonDown(const FGeometry&,const FPointerEvent&) override
    {
        return FReply::Handled().SetUserFocus(Volume.ToSharedRef());
    }
private:
    const FLinearColor Ink{.004f,.009f,.007f},Paper{1,.92f,.76f},Gold{.92f,.65f,.31f};
    FSlateRoundedBoxBrush Panel{Ink,7.f};
    FButtonStyle Action,Secondary;
    FSliderStyle Rail;

    TSharedRef<STextBlock> Label(const TCHAR* Caption,float Size) const
    {
        return SNew(STextBlock).Text(FText::FromString(Caption))
            .Font(FCoreStyle::GetDefaultFontStyle("Regular",Size)).ColorAndOpacity(Paper);
    }
    TSharedRef<SWidget> Row(bool IsLook)
    {
        const TCHAR* Caption=IsLook?TEXT("Look sensitivity"):TEXT("Volume");
        auto& Slider=IsLook?Look:Volume;
        auto Track=SNew(SHorizontalBox)
            +SHorizontalBox::Slot()
            [
                SAssignNew(Slider,SSlider).Style(&Rail).IndentHandle(false)
                .MinValue(IsLook?25.f:0.f).MaxValue(IsLook?300.f:100.f)
                .StepSize(IsLook?5.f:1.f).MouseUsesStep(true).RequiresControllerLock(false)
                .AccessibleText(FText::FromString(Caption))
                .Value_Lambda([this,IsLook]{return float(IsLook?Values.Sensitivity():Values.Volume());})
                .OnValueChanged_Lambda([this,IsLook](float V){
                    if(IsLook)Values.SetSensitivity(FMath::RoundToInt(V/5)*5);
                    else Values.SetVolume(FMath::RoundToInt(V));
                })
            ];
        if(!IsLook)Track->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(12,0,0,0)
        [
            SNew(SBox).WidthOverride(86)
            [
                SNew(SButton).ButtonStyle(&Secondary).ContentPadding(FMargin(0,10)).HAlign(HAlign_Center)
                .OnClicked_Lambda([this]{Values.Mute();return FReply::Handled();})
                [SNew(STextBlock).ColorAndOpacity(Paper).Font(FCoreStyle::GetDefaultFontStyle("Regular",14))
                    .Text_Lambda([this]{return FText::FromString(Values.Volume()?TEXT("Mute"):TEXT("Unmute"));})]
            ]
        ];
        return SNew(SVerticalBox)
            +SVerticalBox::Slot().AutoHeight()
            [
                SNew(SHorizontalBox)
                +SHorizontalBox::Slot()[Label(Caption,16)]
                +SHorizontalBox::Slot().AutoWidth()
                [
                    SNew(STextBlock).Font(FCoreStyle::GetDefaultFontStyle("Regular",16)).ColorAndOpacity(Gold)
                    .Text_Lambda([this,IsLook]{return FText::FromString(IsLook?
                        FString::Printf(TEXT("%.2f×"),Values.Look()):FString::Printf(TEXT("%d%%"),Values.Volume()));})
                ]
            ]
            +SVerticalBox::Slot().AutoHeight()[SNew(SBox).HeightOverride(52)[Track]];
    }
};

static constexpr const TCHAR* ShoreSection=TEXT("Morne.Player");

void ABeachWalker::LoadPreferences()
{
    if(!GConfig || GGameUserSettingsIni.IsEmpty())return;
    auto Read=[](const TCHAR* Key){return GConfig->GetIntOrDefault(ShoreSection,Key,100,GGameUserSettingsIni);};
    Preferences.Restore(Read(TEXT("Volume")),Read(TEXT("LastAudible")),Read(TEXT("Sensitivity")));
}

void ABeachWalker::SavePreferences() const
{
    if(!GConfig || GGameUserSettingsIni.IsEmpty())return;
    GConfig->SetInt(ShoreSection,TEXT("Volume"),Preferences.Volume(),GGameUserSettingsIni);
    GConfig->SetInt(ShoreSection,TEXT("LastAudible"),Preferences.Audible(),GGameUserSettingsIni);
    GConfig->SetInt(ShoreSection,TEXT("Sensitivity"),Preferences.Sensitivity(),GGameUserSettingsIni);
    GConfig->Flush(false,GGameUserSettingsIni);
}

bool ABeachWalker::AdjustPreferences(APlayerController& PC)
{
    if(Options)
    {
        Preferences=Options->Values;
        if(Options->Finished)ClosePreferences();
        return true;
    }
    if(!PC.WasInputKeyJustPressed(EKeys::O) && !PC.WasInputKeyJustPressed(EKeys::Gamepad_Special_Right))return false;
    auto* Viewport=GetWorld()->GetGameViewport();
    if(!Viewport)return false;
    Options=SNew(SShoreSettings,Preferences);
    Viewport->AddViewportWidgetContent(Options.ToSharedRef(),10);
    PC.FlushPressedKeys();
    PC.SetShowMouseCursor(true);
    PC.SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Options->Volume).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    return true;
}

void ABeachWalker::ClosePreferences()
{
    if(!Options)return;
    Preferences=Options->Values;
    SavePreferences();
    if(auto* Viewport=GetWorld()->GetGameViewport())Viewport->RemoveViewportWidgetContent(Options.ToSharedRef());
    Options.Reset();
    if(auto* PC=Cast<APlayerController>(Controller))
    {
        PC->FlushPressedKeys();
        PC->SetShowMouseCursor(false);
        PC->SetInputMode(FInputModeGameOnly());
    }
}
