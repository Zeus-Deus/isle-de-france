#include "BeachWalker.h"
#include "Camera/CameraComponent.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetSystemLibrary.h"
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
    int32 Detail=100;
    bool Finished=false,Leaving=false,Travel=false,Blur=true;
    TSharedPtr<SSlider> Volume,Look,Sharp;

    void Construct(const FArguments&,Shore::FPreferences Initial,int32 Picture,bool Smear)
    {
        Values=Initial;Detail=Picture;Blur=Smear;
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
                            +SVerticalBox::Slot().AutoHeight()[Row(0)]
                            +SVerticalBox::Slot().AutoHeight().Padding(0,18,0,0)[Row(1)]
                            +SVerticalBox::Slot().AutoHeight()[Label(TEXT("Mouse and right stick"),13)]
                            +SVerticalBox::Slot().AutoHeight().Padding(0,18,0,0)[Row(2)]
                            +SVerticalBox::Slot().AutoHeight()[Label(TEXT("Lower is smoother, higher is sharper"),13)]
                            +SVerticalBox::Slot().AutoHeight().Padding(0,18,0,0)
                            [
                                SNew(SHorizontalBox)
                                +SHorizontalBox::Slot().VAlign(VAlign_Center)[Label(TEXT("Motion blur"),16)]
                                +SHorizontalBox::Slot().AutoWidth()
                                [
                                    SNew(SBox).WidthOverride(86)
                                    [
                                        SNew(SButton).ButtonStyle(&Secondary).ContentPadding(FMargin(0,10)).HAlign(HAlign_Center)
                                        .AccessibleText(FText::FromString(TEXT("Motion blur")))
                                        .OnClicked_Lambda([this]{Blur=!Blur;return FReply::Handled();})
                                        [SNew(STextBlock).ColorAndOpacity(Gold).Font(FCoreStyle::GetDefaultFontStyle("Regular",16))
                                            .Text_Lambda([this]{return FText::FromString(Blur?TEXT("On"):TEXT("Off"));})]
                                    ]
                                ]
                            ]
#if !UE_BUILD_SHIPPING
                            +SVerticalBox::Slot().AutoHeight().Padding(0,10,0,0)
                            [
                                SNew(SHorizontalBox)
                                +SHorizontalBox::Slot().VAlign(VAlign_Center)[Label(TEXT("Test map (V)"),16)]
                                +SHorizontalBox::Slot().AutoWidth()
                                [
                                    SNew(SBox).WidthOverride(86)
                                    [
                                        SNew(SButton).ButtonStyle(&Secondary).ContentPadding(FMargin(0,10)).HAlign(HAlign_Center)
                                        .OnClicked_Lambda([this]{Travel=Finished=true;return FReply::Handled();})
                                        [Label(TEXT("Open"),16)]
                                    ]
                                ]
                            ]
#endif
                            +SVerticalBox::Slot().AutoHeight().Padding(0,28,0,0)
                            [
                                SNew(SHorizontalBox)
                                +SHorizontalBox::Slot().AutoWidth()
                                [
                                    SNew(SButton).ButtonStyle(&Secondary).ContentPadding(FMargin(8,12))
                                    .OnClicked_Lambda([this]{Values={};Detail=100;Blur=true;return FReply::Handled();})
                                    [Label(TEXT("Reset defaults"),14)]
                                ]
                                +SHorizontalBox::Slot().AutoWidth().Padding(10,0,0,0)
                                [
                                    SNew(SButton).ButtonStyle(&Secondary).ContentPadding(FMargin(8,12))
                                    .OnClicked_Lambda([this]{Leaving=Finished=true;return FReply::Handled();})
                                    [Label(TEXT("Quit game"),14)]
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
            else if(Sharp->HasKeyboardFocus())Detail=Key==EKeys::Home?50:100;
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
    TSharedRef<SWidget> Row(int32 Kind)
    {
        const bool IsLook=Kind==1,IsSharp=Kind==2;
        const TCHAR* Caption=IsSharp?TEXT("Picture detail"):IsLook?TEXT("Look sensitivity"):TEXT("Volume");
        auto& Slider=IsSharp?Sharp:IsLook?Look:Volume;
        auto Track=SNew(SHorizontalBox)
            +SHorizontalBox::Slot()
            [
                SAssignNew(Slider,SSlider).Style(&Rail).IndentHandle(false)
                .MinValue(IsSharp?50.f:IsLook?25.f:0.f).MaxValue(IsLook?300.f:100.f)
                .StepSize(IsLook || IsSharp?5.f:1.f).MouseUsesStep(true).RequiresControllerLock(false)
                .AccessibleText(FText::FromString(Caption))
                .Value_Lambda([this,IsLook,IsSharp]{return float(IsSharp?Detail:IsLook?Values.Sensitivity():Values.Volume());})
                .OnValueChanged_Lambda([this,IsLook,IsSharp](float V){
                    if(IsSharp)Detail=FMath::Clamp(FMath::RoundToInt(V/5)*5,50,100);
                    else if(IsLook)Values.SetSensitivity(FMath::RoundToInt(V/5)*5);
                    else Values.SetVolume(FMath::RoundToInt(V));
                })
            ];
        if(Kind==0)Track->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(12,0,0,0)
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
                    .Text_Lambda([this,IsLook,IsSharp]{return FText::FromString(IsLook?
                        FString::Printf(TEXT("%.2f×"),Values.Look()):FString::Printf(TEXT("%d%%"),IsSharp?Detail:Values.Volume()));})
                ]
            ]
            +SVerticalBox::Slot().AutoHeight()[SNew(SBox).HeightOverride(52)[Track]];
    }
};

static constexpr const TCHAR* ShoreSection=TEXT("Morne.Player");

// Share of the window's own resolution that is drawn before upscaling.
static void DrawAt(int32 Detail)
{
    if(auto* Scale=IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage")))Scale->Set(float(Detail),ECVF_SetByConsole);
}

void ABeachWalker::ApplyBlur()
{
    // The level asks for a little blur. The player's camera has the last word.
    if(!Lens)return;
    Lens->PostProcessSettings.bOverride_MotionBlurAmount=!Blur;
    Lens->PostProcessSettings.MotionBlurAmount=0.f;
}

void ABeachWalker::LoadPreferences()
{
    if(!GConfig || GGameUserSettingsIni.IsEmpty())return;
    auto Read=[](const TCHAR* Key){return GConfig->GetIntOrDefault(ShoreSection,Key,100,GGameUserSettingsIni);};
    Preferences.Restore(Read(TEXT("Volume")),Read(TEXT("LastAudible")),Read(TEXT("Sensitivity")));
    PictureDetail=FMath::Clamp(Read(TEXT("PictureDetail")),50,100);
    DrawAt(PictureDetail);
    Blur=GConfig->GetIntOrDefault(ShoreSection,TEXT("MotionBlur"),1,GGameUserSettingsIni)!=0;
    ApplyBlur();
}

void ABeachWalker::SavePreferences() const
{
    if(!GConfig || GGameUserSettingsIni.IsEmpty())return;
    GConfig->SetInt(ShoreSection,TEXT("Volume"),Preferences.Volume(),GGameUserSettingsIni);
    GConfig->SetInt(ShoreSection,TEXT("LastAudible"),Preferences.Audible(),GGameUserSettingsIni);
    GConfig->SetInt(ShoreSection,TEXT("Sensitivity"),Preferences.Sensitivity(),GGameUserSettingsIni);
    GConfig->SetInt(ShoreSection,TEXT("PictureDetail"),PictureDetail,GGameUserSettingsIni);
    GConfig->SetInt(ShoreSection,TEXT("MotionBlur"),Blur?1:0,GGameUserSettingsIni);
    GConfig->Flush(false,GGameUserSettingsIni);
}

bool ABeachWalker::AdjustPreferences(APlayerController& PC)
{
    if(Options)
    {
        Preferences=Options->Values;
        if(PictureDetail!=Options->Detail)DrawAt(PictureDetail=Options->Detail);
        if(Blur!=Options->Blur){Blur=Options->Blur;ApplyBlur();}
        if(Options->Finished)
        {
            const bool Leaving=Options->Leaving,Travel=Options->Travel;
            ClosePreferences();
            if(Travel)OpenPlaces(PC);
            if(Leaving)UKismetSystemLibrary::QuitGame(this,&PC,EQuitPreference::Quit,false);
        }
        return true;
    }
    const bool Escape=PC.WasInputKeyJustPressed(EKeys::Escape) && GetWorld()->WorldType==EWorldType::Game;
    if(!Escape && !PC.WasInputKeyJustPressed(EKeys::O) && !PC.WasInputKeyJustPressed(EKeys::Gamepad_Special_Right))return false;
    auto* Viewport=GetWorld()->GetGameViewport();
    if(!Viewport)return false;
    Options=SNew(SShoreSettings,Preferences,PictureDetail,Blur);
    Viewport->AddViewportWidgetContent(Options.ToSharedRef(),10);
    PC.FlushPressedKeys();
    PC.SetShowMouseCursor(true);
    PC.SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Options->Volume).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
    return true;
}

void ABeachWalker::ClosePreferences()
{
    if(!Options)return;
    Preferences=Options->Values;PictureDetail=Options->Detail;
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
