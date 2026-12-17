#include "BeachWalker.h"
#include "BeachRecorder.h"
#include "ShoreSound.h"
#include "ShoreStand.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/Engine.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/SkyLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

AMorneGameMode::AMorneGameMode()
{
    DefaultPawnClass=ABeachWalker::StaticClass();
    HUDClass=nullptr;
}

ABeachWalker::ABeachWalker()
{
    PrimaryActorTick.bCanEverTick=true;
    PrimaryActorTick.TickGroup=TG_PrePhysics;
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Ground contact")));
    Lens=CreateDefaultSubobject<UCameraComponent>(TEXT("Body camera"));
    Lens->SetupAttachment(GetRootComponent());
    Lens->SetFieldOfView(88.f);
    Lens->SetConstraintAspectRatio(false);
    Lens->bUsePawnControlRotation=false;
    Atmos=CreateDefaultSubobject<UAudioComponent>(TEXT("Wind and wash"));
    Atmos->SetupAttachment(GetRootComponent());
    Atmos->bAutoActivate=false;
    bUseControllerRotationYaw=false;
    bUseControllerRotationPitch=false;
    bUseControllerRotationRoll=false;
}

void ABeachWalker::BeginPlay()
{
    Super::BeginPlay();
    for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
    {
        auto* C=It->GetStaticMeshComponent();
        if (!C || !C->GetStaticMesh()) continue;
        FName Name=C->GetStaticMesh()->GetFName();
        if (Name==TEXT("SM_Beach"))
        {
            Beach=C->CreateDynamicMaterialInstance(0);
            C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            if (FParse::Param(FCommandLine::Get(),TEXT("MorneBeachReceiver"))) C->SetCastShadow(false);
        }
        if (Name==TEXT("SM_Contact"))
        {
            SandSupport=C;
            C->SetCollisionProfileName(TEXT("BlockAll"));
            C->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
        }
        if (Name==TEXT("SM_Dome")) Sky=C->CreateDynamicMaterialInstance(0);
        if (Name==TEXT("SM_Sea")) Water=C->CreateDynamicMaterialInstance(0);
        if (Name==TEXT("SM_Sea") && FParse::Param(FCommandLine::Get(),TEXT("MorneExposeBed"))) C->SetVisibility(false);
    }
    // Diagnostic-only masks separate the two species in the same frustum.
    if (FParse::Param(FCommandLine::Get(),TEXT("MorneHideFilao"))) OmitCrown=1;
    if (FParse::Param(FCommandLine::Get(),TEXT("MorneHidePalms"))) OmitCrown=2;
    if (OmitCrown)
    {
        for (TActorIterator<AShoreStand> S(GetWorld());S;++S)
        {
            if(!S->Plants->GetStaticMesh()) continue;
            const FString ID=S->Plants->GetStaticMesh()->GetName();
            if ((OmitCrown==1 && ID.StartsWith(TEXT("SM_Filao")) && ID.EndsWith(TEXT("Leaf"))) ||
                (OmitCrown==2 && ID.StartsWith(TEXT("SM_Fronds")))) S->Plants->SetVisibility(false);
        }
    }
    Study=FParse::Param(FCommandLine::Get(),TEXT("MorneStudy"));
    TraceFull=Study || FParse::Param(FCommandLine::Get(),TEXT("MorneFull"));
    UpdateLightingProfile();
    if (FParse::Param(FCommandLine::Get(),TEXT("MorneOpenSprays")))
    {
        for (TActorIterator<AShoreStand> S(GetWorld());S;++S)
        {
            if (!S->Plants->GetStaticMesh()) continue;
            if (S->Plants->GetStaticMesh()->GetName().EndsWith(TEXT("Leaf")))
            {
                S->Plants->SetVisibleInRayTracing(false);
                S->Plants->SetAffectDistanceFieldLighting(false);
            }
        }
    }
    float Bleed=0;
    // Keep probes local to this player: do not modify saved post-process
    // volumes, engine defaults or any other open editor worlds.
    auto& PP=Lens->PostProcessSettings;
    float Value=0;
    if (FParse::Value(FCommandLine::Get(),TEXT("MorneToe="),Value))
    {
        PP.bOverride_FilmToe=true;
        PP.FilmToe=FMath::Clamp(Value,.05f,1.f);
    }
    if (FParse::Value(FCommandLine::Get(),TEXT("MorneShadow="),Value))
    {
        PP.bOverride_LocalExposureShadowContrastScale=true;
        PP.LocalExposureShadowContrastScale=FMath::Clamp(Value,.01f,1.f);
    }
    if (FParse::Value(FCommandLine::Get(),TEXT("MorneBounce="),Value))
    {
        PP.bOverride_IndirectLightingIntensity=true;
        PP.IndirectLightingIntensity=FMath::Clamp(Value,0.f,3.f);
    }
    if (FParse::Value(FCommandLine::Get(),TEXT("MorneSky="),Value))
        SkyScale=FMath::Clamp(Value,.2f,3.f);
    if (FParse::Value(FCommandLine::Get(),TEXT("MorneDiffuseSky="),Bleed))
    {
        Lens->PostProcessSettings.bOverride_LumenSkylightLeaking=true;
        Lens->PostProcessSettings.LumenSkylightLeaking=FMath::Clamp(Bleed,0.f,.5f);
        Lens->PostProcessSettings.bOverride_LumenFullSkylightLeakingDistance=true;
        Lens->PostProcessSettings.LumenFullSkylightLeakingDistance=180.f;
    }
    TActorIterator<ADirectionalLight> Solar(GetWorld());
    if (Solar) Sun=*Solar;
    if (Sun)
    {
        auto* West=Sun->FindComponentByClass<UDirectionalLightComponent>();
        if (West && West->LightFunctionMaterial)
        {
            if (FParse::Param(FCommandLine::Get(),TEXT("MorneClearAir")))
                West->SetLightFunctionMaterial(nullptr);
            else
            {
                Bank=UMaterialInstanceDynamic::Create(West->LightFunctionMaterial,this);
                West->SetLightFunctionMaterial(Bank);
            }
        }
    }
    TActorIterator<ASkyLight> SkySource(GetWorld());
    if (SkySource) Fill=SkySource->FindComponentByClass<USkyLightComponent>();
    RetainLaunchSky=FParse::Param(FCommandLine::Get(),TEXT("MorneLaunchSky"));
    if (Fill && (RetainLaunchSky || FParse::Param(FCommandLine::Get(),TEXT("MorneStaticSky"))))
        Fill->SetRealTimeCaptureEnabled(false);
    // Thin secondary layer restricted to the marine boundary. Affects
    // distant water and foothills in world space; the sky is outside it.
    FParse::Value(FCommandLine::Get(),TEXT("MorneMist="),SeaMist);
    SeaMist=FMath::Clamp(SeaMist,0.f,.016f);
    for (TActorIterator<AExponentialHeightFog> H(GetWorld());H;++H)
    {
        if (auto* C=H->FindComponentByClass<UExponentialHeightFogComponent>())
        {
            C->SetSecondFogDensity(SeaMist);
            C->SetSecondFogHeightFalloff(.492f);
            C->SetSecondFogHeightOffset(55.f);
            SeaMist=C->SecondFogData.FogDensity;
        }
    }
    PlantSoles=!FParse::Param(FCommandLine::Get(),TEXT("MorneNoPlant"));
    RaisedSand=PlantSoles && !FParse::Param(FCommandLine::Get(),TEXT("MorneFlatMargin"));
    Immerse=!FParse::Param(FCommandLine::Get(),TEXT("MorneNoCuff"));
    Wicking=!FParse::Param(FCommandLine::Get(),TEXT("MorneDryCloth"));
    PrepareSand();
    PrepareWake();
    RinseStones=!FParse::Param(FCommandLine::Get(),TEXT("MorneDryRock"));
    Shoaling=!FParse::Param(FCommandLine::Get(),TEXT("MorneSimpleWaves"));
    Crossflow=Shoaling && !FParse::Param(FCommandLine::Get(),TEXT("MorneSectionOnly"));
    if (!RinseStones || !Crossflow)
    {
        // Isolate only the wave-dependent component, retaining the permanent
        // high-water stain. Never edit the original materials for a comparison.
        for (TActorIterator<AShoreStand> S(GetWorld());S;++S)
        {
            if (!S->Plants || !S->Plants->GetStaticMesh()) continue;
            const FString MeshID=S->Plants->GetStaticMesh()->GetName();
            if (!MeshID.StartsWith(TEXT("SM_Reef")) && !MeshID.StartsWith(TEXT("SM_Basalt")) && !MeshID.StartsWith(TEXT("SM_Ledge"))) continue;
            if (auto* Local=S->Plants->CreateDynamicMaterialInstance(0))
            {
                Local->SetScalarParameterValue(TEXT("Rinse"),RinseStones ? 1.f:0.f);
                Local->SetScalarParameterValue(TEXT("Crossflow"),Crossflow ? 1.f:0.f);
            }
        }
    }
    FocusLight=!FParse::Param(FCommandLine::Get(),TEXT("MorneDiffuseBed"));
    StepLight=FocusLight && WakeGrid.IsValid() && !FParse::Param(FCommandLine::Get(),TEXT("MorneNoStepLight"));
    if(Water) Water->SetScalarParameterValue(TEXT("CuffFocus"),StepLight ? 1.f:0.f);
    if(Beach) Beach->SetScalarParameterValue(TEXT("CuffFocus"),StepLight ? 1.f:0.f);
    Wakes=!FParse::Param(FCommandLine::Get(),TEXT("MorneNoWake"));
    WetHistory=!FParse::Param(FCommandLine::Get(),TEXT("MorneNoRunoff"));
    Spectrum=!FParse::Param(FCommandLine::Get(),TEXT("MorneNoSpectrum"));
    BeachFoam=!FParse::Param(FCommandLine::Get(),TEXT("MorneNoBeachFoam"));
    // Isolate only the projection for a matched-view check of submerged edges.
    // The Fresnel term, scattering, caustics, foam and surface stay live.
    Refract=!FParse::Param(FCommandLine::Get(),TEXT("MorneNoRefract"));
    if (Water) Water->SetScalarParameterValue(TEXT("BendRay"),Refract ? 1.f:0.f);
    if (Water) Water->SetScalarParameterValue(TEXT("AirCap"),BeachFoam ? 1.f:0.f);
    if (Water) Water->SetScalarParameterValue(TEXT("Dispersion"),Spectrum ? 1.f:0.f);
    if (Beach) Beach->SetScalarParameterValue(TEXT("Dispersion"),Spectrum ? 1.f:0.f);
    if (Water) Water->SetScalarParameterValue(TEXT("BoreMix"),Shoaling ? 1.f:0.f);
    if (Beach) Beach->SetScalarParameterValue(TEXT("BoreMix"),Shoaling ? 1.f:0.f);
    if (Water) Water->SetScalarParameterValue(TEXT("Crossflow"),Crossflow ? 1.f:0.f);
    if (Beach) Beach->SetScalarParameterValue(TEXT("Crossflow"),Crossflow ? 1.f:0.f);
    if (Beach) Beach->SetScalarParameterValue(TEXT("WetHistory"),WetHistory ? 1.f:0.f);
    if (Beach) Beach->SetScalarParameterValue(TEXT("FocusAmount"),FocusLight ? 1.f:0.f);
    FParse::Value(FCommandLine::Get(),TEXT("SunHeight="),DayAngle);
    FreezeSun=FParse::Param(FCommandLine::Get(),TEXT("StillSun"));
    DayAngle=FMath::Clamp(DayAngle,2.1f,18.f);
    UpdateSun();
    Arrive(FParse::Param(FCommandLine::Get(),TEXT("MorneTour")));
    LoadBody();
    FString Output;
    if (FParse::Value(FCommandLine::Get(),TEXT("MorneTake="),Output))
    {
        FreezeSun=true;
        Recorder=MakeShared<FBeachRecorder>(this);
        Recorder->Prepare();
    }
    Sound=MakeShared<FShoreSound>();
    if (!Sound->Start(Atmos,Recorder.IsValid()))
    {
        UE_LOG(LogTemp,Error,TEXT("SHORE missing PCM tracks"));
        Sound.Reset();
    }
    if (auto* Settings=GEngine->GetGameUserSettings())
    {
        const bool Supported=Settings->SupportsHDRDisplayOutput();
        if (Supported && FParse::Param(FCommandLine::Get(),TEXT("MorneHDR"))) Settings->EnableHDRDisplayOutput(true,1000);
        UE_LOG(LogTemp,Display,TEXT("SHORE display HDR capable=%d enabled=%d"),Supported,Settings->IsHDREnabled());
    }
    UE_LOG(LogTemp,Display,TEXT("SHORE ready: %s day %.2f sky=%d sea=%d sun=%d"),*GetWorld()->GetMapName(),DayAngle,Sky!=nullptr,Water!=nullptr,Sun!=nullptr);
}

void ABeachWalker::EndPlay(const EEndPlayReason::Type Reason)
{
    CancelLightStudy();
    if (Recorder) {Recorder->Close(); Recorder.Reset();}
    Atmos->Stop();
    Sound.Reset();
    Super::EndPlay(Reason);
}

bool ABeachWalker::GroundAt(const FVector& XY, float& Z, FVector* Normal, bool* IsSand) const
{
    FHitResult Hit;
    FCollisionQueryParams Q(SCENE_QUERY_STAT(ShoreFooting),true,this);
    if (!GetWorld()->LineTraceSingleByChannel(Hit,FVector(XY.X,XY.Y,390.),FVector(XY.X,XY.Y,-480.),ECC_Visibility,Q)) return false;
    if (FirstFrame) UE_LOG(LogTemp,Display,TEXT("SHORE contact %s at %.2f cm"),*GetNameSafe(Hit.GetComponent()),Hit.ImpactPoint.Z);
    Z=Hit.ImpactPoint.Z;
    if (Normal) *Normal=Hit.ImpactNormal;
    if (IsSand) *IsSand=SandSupport && Hit.GetComponent()==SandSupport.Get();
    return true;
}

void ABeachWalker::Place(double X,double Y,double Yaw,double Pitch)
{
    Ground=0;
    if (!GroundAt(FVector(X,Y,0),Ground))
    {
        UE_LOG(LogTemp,Error,TEXT("SHORE no ground at %.1f %.1f"),X,Y);
    }
    SetActorLocation(FVector(X,Y,Ground));
    Aim=FRotator(Pitch,Yaw,0);
    View=Aim;
    Eye=GetActorLocation()+FVector(0,0,159);
    FlatVelocity=FVector::ZeroVector;
    Stride=0; Pace=0; Height=159; Crouch=0;
    Rest=0; LastLanding=0; ArmLag=0;
    Lean=0;
    for (auto& Foot:Feet) Foot=FFoot();
    ResetWake();
}

void ABeachWalker::Arrive(bool Guided)
{
    if (PrintCount) ClearMarks();
    Place(-585,1155,-114,-8);
    Touring=Guided;
    TourSeconds=0;
}

void ABeachWalker::UpdateLightingProfile()
{
    // Per-camera lighting. Reflections always use hit evaluation. Optional
    // diffuse hit lighting avoids relying on the surface cache at first hits,
    // at a much higher cost near foliage. Secondary diffuse bounces use it.
    auto& PP=Lens->PostProcessSettings;
    PP.bOverride_LumenRayLightingMode=true;
    PP.LumenRayLightingMode=TraceFull ? ELumenRayLightingModeOverride::HitLighting
                                    : ELumenRayLightingModeOverride::HitLightingForReflections;
    PP.bOverride_LumenFinalGatherQuality=Study;
    PP.LumenFinalGatherQuality=Study ? 6.f:2.f;
    PP.bOverride_LumenSceneLightingQuality=Study;
    PP.LumenSceneLightingQuality=2.f;
    PP.bOverride_LumenReflectionQuality=Study;
    PP.LumenReflectionQuality=2.f;
    PP.bOverride_LumenMaxReflectionBounces=Study;
    PP.LumenMaxReflectionBounces=Study ? 2:1;
    UE_LOG(LogTemp,Display,TEXT("SHORE lighting: %s"),Study?TEXT("dense study"):TraceFull?TEXT("full hit lighting"):TEXT("walking"));
}

void ABeachWalker::UpdateSun()
{
    const FRotator Rotation(-DayAngle,86,0);
    // Relative optical air mass at sea level, Kasten & Young (1989). Anchor
    // to the authored afternoon rather than invent weather for this site.
    const auto AirMass=[](float Elevation)
    {
        return 1.f/(FMath::Sin(FMath::DegreesToRadians(Elevation))+
            .50572f*FMath::Pow(6.07995f+Elevation,-1.6364f));
    };
    const float Power=FMath::Exp(.149f*(AirMass(11.4f)-AirMass(DayAngle)));
    const float SkyPower=FMath::Min(1.32f,FMath::Pow(FMath::Sin(FMath::DegreesToRadians(DayAngle))/FMath::Sin(FMath::DegreesToRadians(11.4f)),.84f));
    const float Kelvin=FMath::Lerp(2490.f,4020.f,FMath::SmoothStep(2.1f,11.4f,DayAngle))
                       +950.f*FMath::SmoothStep(11.4f,18.f,DayAngle);
    if (Water)
    {
        Water->SetScalarParameterValue(TEXT("SolarGain"),Power);
        Water->SetScalarParameterValue(TEXT("Incidence"),FMath::DegreesToRadians(DayAngle));
    }
    if (Beach)
    {
        Beach->SetScalarParameterValue(TEXT("SolarGain"),Power);
        Beach->SetScalarParameterValue(TEXT("Incidence"),FMath::DegreesToRadians(DayAngle));
    }
    // Atmospheric attenuation and captured sky colour are separate. A live
    // cubemap uses the current sky material, not the original launch disc.
    if (Fill) Fill->SetIntensity(SkyPower*SkyScale);
    if (Sun)
    {
        Sun->SetActorRotation(Rotation);
        auto* Light=Sun->FindComponentByClass<UDirectionalLightComponent>();
        Light->SetIntensity(48000.f*Power);
        Light->SetTemperature(Kelvin);
    }
    if (Sky || Bank)
    {
        const FVector Dir=-Rotation.Vector();
        const FLinearColor Vector(Dir.X,Dir.Y,Dir.Z,1);
        if (Bank) Bank->SetVectorParameterValue(TEXT("Sunward"),Vector);
        if (Sky)
        {
            Sky->SetVectorParameterValue(TEXT("Sunward"),Vector);
            Sky->SetScalarParameterValue(TEXT("Radiance"),2300.f*SkyPower);
        }
    }
}

void ABeachWalker::Move(float Seconds,FVector Dir)
{
    const auto* PC=Cast<APlayerController>(Controller);
    const float Speed=Crouch>.3f ? 65.f : PC && PC->IsInputKeyDown(EKeys::LeftShift) ? 211.f : 133.f;
    const FVector TravelDir=Dir.GetClampedToMaxSize(1.);
    const double Alignment=FVector::DotProduct(TravelDir.GetSafeNormal2D(),FRotator(0,Aim.Yaw,0).Vector());
    const FVector Want=TravelDir*Speed*(Ground<0?.69:1.)*(.665+.335*FMath::Max(0.,Alignment));
    FlatVelocity=FMath::VInterpTo(FlatVelocity,Want,Seconds,Want.IsNearlyZero()?14.f:7.6f);
    const FVector Old=GetActorLocation();
    FVector Delta=FlatVelocity*Seconds;
    FHitResult Hit;
    FCollisionQueryParams Query(SCENE_QUERY_STAT(ShoreWalk),false,this);
    if (!Delta.IsNearlyZero() && GetWorld()->SweepSingleByChannel(Hit,Old+FVector(0,0,80),Old+FVector(0,0,80)+Delta,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(24,56),Query))
    {
        FVector N=FVector(Hit.Normal.X,Hit.Normal.Y,0).GetSafeNormal();
        Delta-=FMath::Min(0.,FVector::DotProduct(N,Delta))*N;
    }
    if (Delta.SizeSquared()>.000001)
    {
        auto Try=[this,Old](FVector D)
        {
            FVector P=Old+D;
            P.X=FMath::Clamp(P.X,-5480.,5480.);
            P.Y=FMath::Clamp(P.Y,-650.,1990.);
            float Z;
            if (!GroundAt(P,Z) || Z< -46 || Z-Ground>24 || Ground-Z>36) return false;
            P.Z=Ground=Z;
            SetActorLocation(P);
            return true;
        };
        if (!Try(Delta) && !Try(FVector(Delta.X,0,0))) Try(FVector(0,Delta.Y,0));
    }
    const float Travel=FVector::Dist2D(Old,GetActorLocation());
    Pace=FMath::FInterpTo(Pace,FMath::Clamp(Travel/FMath::Max(.0001f,Seconds)/137.f,0.f,1.2f),Seconds,9.f);
    Stride+=Travel*PI/FMath::Lerp(68.f,45.f,Crouch);
}

void ABeachWalker::ReadControls(float Dt,APlayerController& PC)
{
    auto Down=[&](FKey K){return PC.IsInputKeyDown(K)?1.f:0.f;};
    auto Press=[&](FKey K){return PC.WasInputKeyJustPressed(K);};
    float X,Y; PC.GetInputMouseDelta(X,Y);
    const float StickX=PC.GetInputAnalogKeyState(EKeys::Gamepad_RightX),StickY=PC.GetInputAnalogKeyState(EKeys::Gamepad_RightY);
    const float Drag=X*.105f+(Down(EKeys::Right)-Down(EKeys::Left)+StickX)*88.f*Dt;
    Aim.Yaw+=Drag;
    Aim.Pitch=FMath::Clamp(Aim.Pitch+Y*.102f+(Down(EKeys::Up)-Down(EKeys::Down)+StickY)*78.f*Dt,-89.,86.);
    Lean=FMath::FInterpTo(Lean,FMath::Clamp(-Drag*.28f,-1.7f,1.7f),Dt,5.f);
    Crouch=FMath::FInterpTo(Crouch,FMath::Max(Down(EKeys::C),Down(EKeys::LeftControl)),Dt,7.f);
    if (Press(EKeys::B)) Amount=Amount>.5f?0.f:1.f;
    if (Press(EKeys::L))
    {
        Study=false;
        TraceFull=!TraceFull;
        UpdateLightingProfile();
    }
    // Override only this view, never the editor, saved renderer settings or a different map.
    if (Press(EKeys::G))
    {
        CompareDirect=!CompareDirect;
        Lens->PostProcessSettings.bOverride_DynamicGlobalIlluminationMethod=CompareDirect;
        Lens->PostProcessSettings.DynamicGlobalIlluminationMethod=EDynamicGlobalIlluminationMethod::None;
        UE_LOG(LogTemp,Display,TEXT("SHORE G: %s"),CompareDirect?TEXT("dynamic GI disabled"):TEXT("project GI restored"));
    }
    if (Press(EKeys::M)) SoundEnabled=!SoundEnabled;
    if (Press(EKeys::K)) RequestLightStudy();
    if (Press(EKeys::T)) FreezeSun=!FreezeSun;
    if (Press(EKeys::R)) Arrive(false);
    if (Press(EKeys::P))
    {
        if (Touring) Touring=false;
        else Arrive(true);
    }
    if (Press(EKeys::H))
    {
        if (auto* G=GEngine->GetGameUserSettings(); G && G->SupportsHDRDisplayOutput()) G->EnableHDRDisplayOutput(!G->IsHDREnabled(),1000);
    }
    if (Press(EKeys::Escape) && GetWorld()->WorldType==EWorldType::Game) UKismetSystemLibrary::QuitGame(this,&PC,EQuitPreference::Quit,false);
    const float Change=4.f*(Down(EKeys::RightBracket)-Down(EKeys::LeftBracket));
    const float Old=DayAngle;
    DayAngle=FMath::Clamp(Old+Dt*(Change-(FreezeSun?0.f:.0041f)),2.1f,18.f);
    if (Old!=DayAngle && (Change!=0 || FMath::FloorToInt(Clock*5)!=FMath::FloorToInt((Clock-Dt)*5))) UpdateSun();
    const FRotator Facing(0,Aim.Yaw,0);
    const FVector Walk=Facing.RotateVector(FVector(Down(EKeys::W)-Down(EKeys::S)+PC.GetInputAnalogKeyState(EKeys::Gamepad_LeftY),Down(EKeys::D)-Down(EKeys::A)+PC.GetInputAnalogKeyState(EKeys::Gamepad_LeftX),0));
    if (Touring)
    {
        if (!Walk.IsNearlyZero(.13) || FMath::Abs(Drag)>.025 || FMath::Abs(Y)>.08 || FMath::Abs(StickY)>.09f || Down(EKeys::Up) || Down(EKeys::Down) || Down(EKeys::C) || Down(EKeys::LeftControl))
            Touring=false;
        else
        {
            FollowShore(Dt,TourSeconds);
            TourSeconds+=Dt;
            if (TourSeconds>=42.) Touring=false;
            return;
        }
    }
    Move(Dt,Walk);
}

void ABeachWalker::Tick(float Seconds)
{
    Super::Tick(Seconds);
    auto* PC=Cast<APlayerController>(Controller);
    if (!PC) return;
    if (FirstFrame)
    {
        PC->SetShowMouseCursor(false);
        PC->SetInputMode(FInputModeGameOnly());
        FirstFrame=false;
    }
    const float Dt=FMath::Min(Seconds,.07f);
    // The automatic cubemap on a cold launch may precede the sky material.
    // Refresh only the fixed fallback, once, after the first visible draws.
    // Live sky is filtered in time slices by the renderer instead.
    if (Fill && !RetainLaunchSky && !Fill->IsRealTimeCaptureEnabled() && SkyWarm<33 && ++SkyWarm==33)
    {
        Fill->RecaptureSky();
        ++SkyUpdates;
    }
    Clock=Recorder ? GetWorld()->GetTimeSeconds() : Clock+Dt;
    const bool Scripted=Recorder && Recorder->Camera(Dt,*PC);
    if (!Scripted) ReadControls(Dt,*PC);
    UpdateBody(Dt);
    UpdateWake(Dt);
    const FVector P=GetActorLocation();
    const float Breath=FMath::Sin(Clock*1.41f);
    const float StepSwing=FMath::Sin(Stride);
    Height=FMath::Lerp(159.f,108.f,Crouch);
    const float Rise=Amount*(Pace*(1.45f*FMath::Sin(2.f*Stride-.65f)+.23f*FMath::Cos(4.f*Stride))+.18f*Breath);
    const FRotator Facing(0,Aim.Yaw,0);
    const double OldZ=Eye.Z;
    const double Bow=FMath::SmoothStep(26.,81.,-Aim.Pitch);
    Eye=P+Facing.RotateVector(FVector(9.+Crouch*21+Bow*15.,Amount*1.64*Pace*StepSwing,Height+Rise-3.*Bow));
    Eye.Z=FMath::FInterpTo(OldZ,Eye.Z,Dt,18.f);
    View=Aim;
    View.Roll=Amount*(Lean+.64f*StepSwing*Pace+.06f*Breath);
    View.Pitch+=Amount*(.21f*FMath::Cos(2.f*Stride+.35f)*Pace+.048f*Breath);
    View.Yaw+=Amount*.23f*Pace*FMath::Cos(Stride);
    Lens->SetWorldLocationAndRotation(Eye,View);
    if (Sound) Sound->Update(Ground,Pace,View.Yaw,Steps,SoundEnabled);
}

void ABeachWalker::CalcCamera(float DeltaTime,FMinimalViewInfo& Out)
{
    Lens->GetCameraView(DeltaTime,Out);
    Out.Location=Eye;
    Out.Rotation=View;
}
FRotator ABeachWalker::GetViewRotation() const { return View; }
