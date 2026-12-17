#include "BeachRecorder.h"
#include "BeachWalker.h"
#include "ShoreLinear.h"
#include "ShoreSound.h"
#include "ShoreStand.h"
#include "AssetCompilingManager.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "ContentStreaming.h"
#include "Engine/Engine.h"
#include "Engine/DirectionalLight.h"
#include "Engine/GameViewportClient.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "ImageUtils.h"
#include "InputKeyEventArgs.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/EngineVersion.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "HAL/PlatformProperties.h"
#include "RenderUtils.h"
#include "RenderingThread.h"
#include "RHIGlobals.h"
#include "UnrealClient.h"

namespace
{
    int32 Pending()
    {
#if WITH_EDITOR
        return FAssetCompilingManager::Get().GetNumRemainingAssets();
#else
        return 0;
#endif
    }
    void Drain()
    {
#if WITH_EDITOR
        FAssetCompilingManager::Get().FinishAllCompilation();
#endif
    }
    int32 CVar(const TCHAR* Name)
    {
        if (auto* C=IConsoleManager::Get().FindConsoleVariable(Name)) return C->GetInt();
        return -1;
    }
    double Ease(double A,double B,double T)
    {
        const double U=FMath::Clamp((T-A)/(B-A),0.,1.);
        return U*U*(3.-2.*U);
    }
}

FBeachRecorder::FBeachRecorder(ABeachWalker* Player) : Walker(Player) {}
FBeachRecorder::~FBeachRecorder() { Close(); }

void FBeachRecorder::Prepare()
{
    const TCHAR* Cmd=FCommandLine::Get();
    FParse::Value(Cmd,TEXT("MorneTake="),Output);
    Route=TEXT("sun");
    FParse::Value(Cmd,TEXT("Route="),Route);
    FParse::Value(Cmd,TEXT("Shots="),Length);
    FParse::Value(Cmd,TEXT("Rate="),Rate);
    FParse::Value(Cmd,TEXT("Prewarm="),WarmTarget);
    WarmTarget=FMath::Max(WarmTarget,64);
    bInput=Route==TEXT("input") || Route==TEXT("relight") || Route==TEXT("switch") || Route==TEXT("guide") || Route==TEXT("handover") || Route==TEXT("exposure") || Route==TEXT("inspect");
    bBench=FParse::Param(Cmd,TEXT("MorneBenchmark"));
    bRaw=FParse::Param(Cmd,TEXT("MorneRaw"));
    if (!bBench && FParse::Param(Cmd,TEXT("MorneLinear"))) Linear=FSceneViewExtensions::NewExtension<FShoreLinear>();
    if (Length<1 || Rate<1 || Output.IsEmpty() || FPaths::DirectoryExists(Output) || !IFileManager::Get().MakeDirectory(*Output,true))
    { Fail(TEXT("bad capture args or take already exists"));return; }
    Client=Walker->GetWorld()->GetGameViewport();
    if (!Client.IsValid()) { Fail(TEXT("no native game viewport"));return; }
    if (!bBench)
    {
        FApp::SetFixedDeltaTime(1./Rate);
        FApp::SetUseFixedTimeStep(true);
    }
    for (TActorIterator<AStaticMeshActor> It(Walker->GetWorld());It;++It)
    {
        if (It->GetStaticMeshComponent()->GetStaticMesh()) ++NumMeshes;
    }
    Pose(Route);
    if (bFinished) return;
    DrawHandle=Client->OnEndDraw().AddRaw(this,&FBeachRecorder::AfterDraw);
    Footing=TEXT("frame,leg,x,y,z,yaw,clearance,lift,span,swing,soft,seated,surface,damp\n");
    Rows=TEXT("frame,driver,key,x,y,z,height,eyex,eyey,eyez,yaw,pitch,roll,steps,sun,pending,world,real_ms,gi,tour,sun_lux,sun_kelvin,sky_scale,lighting,gather\n");
    UE_LOG(LogTemp,Display,TEXT("TAKE prewarm %s, %d fps, target %d images"),*Route,Rate,Length);
}

void FBeachRecorder::Pose(const FString& Name)
{
    if (Name==TEXT("walk")) Walker->Place(0,300,-14,-7);
    else if (Name==TEXT("back") || Name==TEXT("sundial") || Name==TEXT("exposure")) Walker->Place(0,300,83,8);
    else if (Name==TEXT("reverse")) Walker->Place(0,300,191,-7);
    else if (Name==TEXT("feet")) Walker->Place(0,300,-14,-83);
    else if (Name==TEXT("water")) Walker->Place(450,-65,-60,-27);
    else if (Name==TEXT("line")) Walker->Place(-345,126,-124,0);
    else if (Name==TEXT("wash")) Walker->Place(-30,168,-87,-42);
    else if (Name==TEXT("floor")) Walker->Place(-571,1143,-103,-57);
    else if (Name==TEXT("coral")) Walker->Place(-125,480,-15,-62);
    else if (Name==TEXT("south")) Walker->Place(-2640,321,177,-8);
    else if (Name==TEXT("north")) Walker->Place(2980,608,-19,-9);
    else if (Name==TEXT("roots")) Walker->Place(-635,762,128,-22);
    else if (Name==TEXT("crown")) Walker->Place(-495,894,153,47);
    else if (Name==TEXT("basalt")) Walker->Place(-755,210,-107,-37);
    else if (Name==TEXT("valley")) Walker->Place(1170,-60,87,11);
    else if (Name==TEXT("wade")) Walker->Place(-280,-282,12,-73);
    else if (Name==TEXT("emerge")) Walker->Place(-176,-278,84,-68);
    else if (Name==TEXT("promenade")) Walker->Place(175,256,-92,-10);
    else if (Name==TEXT("trail")) Walker->Place(-348,340,0,-12);
    else if (Name==TEXT("shade")) Walker->Place(-500,1040,-61,-6);
    else if (Name==TEXT("ramble") || Name==TEXT("guide") || Name==TEXT("handover")) Walker->Arrive(false);
    else if (Name==TEXT("detail")) Walker->Place(-160,443,8,-56);
    else if (Name==TEXT("shore")) Walker->Place(-355,263,-32,-11);
    else if (Name==TEXT("input") || Name==TEXT("relight")) Walker->Place(-490,660,-46,-6);
    else if (Name==TEXT("inspect")) Walker->Place(-366,498,-8,-11);
    else if (Name==TEXT("switch")) Walker->Place(0,300,191,-7);
    else if (Name==TEXT("custom"))
    {
        double X=0,Y=300,A=-68,B=-5;
        FParse::Value(FCommandLine::Get(),TEXT("CamX="),X);
        FParse::Value(FCommandLine::Get(),TEXT("CamY="),Y);
        FParse::Value(FCommandLine::Get(),TEXT("CamYaw="),A);
        FParse::Value(FCommandLine::Get(),TEXT("CamPitch="),B);
        Walker->Place(X,Y,A,B);
    }
    else if (Name==TEXT("sun")) Walker->Place(0,300,-68,-5);
    else Fail(TEXT("unrecognized capture route"));
}

void FBeachRecorder::Drive(APlayerController& PC)
{
    // Feed the same event path as a keyboard. Game code reads only controller key state.
    const double T=double(Frame)/Rate;
    auto Input=[&](FKey K,bool Held)
    {
        if (PC.IsInputKeyDown(K)!=Held)
            PC.InputKey(FInputKeyEventArgs(Client->Viewport,FInputDeviceId::CreateFromInternalId(0),K,Held?IE_Pressed:IE_Released,Held?1.f:0.f,false,FPlatformTime::Cycles64()));
    };
    if (Route==TEXT("inspect"))
    {
        // With the ordinary mouse and key paths: approach a stranded branch,
        // look down, kneel, then rise and turn toward the reflection. The
        // chosen deltas are integral device counts, not camera keyframes.
        const bool W=T>=.32 && T<1.98;
        const bool C=T>=2.63 && T<6.82;
        Input(EKeys::W,W);
        Input(EKeys::C,C);
        const auto Stroke=[&](double Start,double End,int32 Counts)
        {
            const int32 Current=FMath::RoundToInt(Counts*Ease(Start,End,T));
            const int32 Last=FMath::RoundToInt(Counts*Ease(Start,End,T-1./Rate));
            return Current-Last;
        };
        const int32 X=Stroke(7.06,9.20,-686);
        const int32 Y=Stroke(.62,2.38,-201)+Stroke(2.23,3.98,-309)+Stroke(6.72,8.82,510);
        const auto Motion=[&](const FKey& K,int32 Units)
        {
            PC.InputKey(FInputKeyEventArgs(Client->Viewport,FInputDeviceId::CreateFromInternalId(0),
                K,float(Units),1.f/Rate,1,FPlatformTime::Cycles64()));
        };
        Motion(EKeys::MouseX,X);
        Motion(EKeys::MouseY,Y);
        Key=W?TEXT("W"):C?TEXT("C"):(X||Y)?TEXT("Mouse"):TEXT("Idle");
        return;
    }
    if (Route==TEXT("guide") || Route==TEXT("handover"))
    {
        const bool Start=Route==TEXT("guide") && Frame==0;
        const bool TakeOver=Route==TEXT("handover") && Frame==4*Rate;
        const bool Forward=Route==TEXT("handover") && T>=4.3 && T<5.8;
        if (Frame==0 && Route==TEXT("handover")) Walker->Arrive(true);
        Input(EKeys::P,Start || TakeOver);
        Input(EKeys::W,Forward);
        Key=Start || TakeOver ? TEXT("P") : Forward ? TEXT("W") : TEXT("Idle");
        return;
    }
    if (Route==TEXT("exposure"))
    {
        const bool Down=T>=.25 && T<1.88;
        const bool Up=T>=2.3 && T<4.64;
        const bool Toggle=Frame==6*Rate;
        Input(EKeys::LeftBracket,Down);Input(EKeys::RightBracket,Up);Input(EKeys::T,Toggle);
        Key=Down?TEXT("["):Up?TEXT("]"):Toggle?TEXT("T"):TEXT("Idle");
        return;
    }
    if (Route==TEXT("relight"))
    {
        const bool Toggle=Frame==Length/4 || Frame==Length*3/4;
        const bool Step=T<1.88;
        Input(EKeys::W,Step); Input(EKeys::Right,T>1.91 && T<3.09); Input(EKeys::L,Toggle);
        Key=Toggle?TEXT("L"):Step?TEXT("W"):TEXT("Idle");
        return;
    }
    if (Route==TEXT("switch"))
    {
        const bool Toggle=Frame==Length/4 || Frame==Length*3/4;
        Input(EKeys::G,Toggle);
        const bool Save=!bBench && FParse::Param(FCommandLine::Get(),TEXT("MorneKeepFrames")) &&
            (Frame==Length/5 || Frame==Length/2 || Frame==Length*9/10);
        Input(EKeys::K,Save);
        Key=Toggle?TEXT("G"):Save?TEXT("K"):TEXT("Idle");
        return;
    }
    const bool W=T<2.8,A=T>=2.8&&T<3.6,S=T>=3.6&&T<4.2,D=T>=4.2&&T<5.0,C=T>=5&&T<6.2;
    Input(EKeys::W,W);Input(EKeys::A,A);Input(EKeys::S,S);Input(EKeys::D,D);Input(EKeys::C,C);
    Input(EKeys::Down,T>3.7&&T<5.2);Input(EKeys::Up,T>=6.15&&T<7.53);Input(EKeys::Right,T>5.85&&T<8.05);
    Key=W?TEXT("W"):A?TEXT("A"):S?TEXT("S"):D?TEXT("D"):C?TEXT("C"):TEXT("Idle");
}

bool FBeachRecorder::Camera(float Dt,APlayerController& PC)
{
    if (bFinished) return true;
    if (!bRecord)
    {
        if (Warm==0) Pose(TEXT("back"));
        if (Warm==6) Pose(TEXT("shade"));
        if (Warm==12) Pose(TEXT("feet"));
        if (Warm==18) Pose(TEXT("water"));
        if (Warm==24) Pose(TEXT("reverse"));
        if (Warm==30) Pose(Route);
        return true;
    }
    if (Linear) Linear->Arm(Frame);
    if (bInput) {Drive(PC);return false;}
    if (Route==TEXT("emerge"))
    {
        // Wet-to-dry contact probe. Use normal acceleration, ground casts and
        // landings, not a camera animation or a wetting timeline.
        const double T=double(Frame)/Rate;
        Walker->Move(Dt,FVector(.093,.874,0)*Ease(.35,.91,T)*(1.-Ease(5.62,6.42,T)));
        Walker->Aim.Pitch=-68.-14.*Ease(2.71,5.92,T);
    }
    if (Route==TEXT("wade"))
    {
        const double T=double(Frame)/Rate;
        Walker->Move(Dt,FVector(.94,.2068,0)*Ease(.27,.97,T)*(1.-Ease(5.5,6.43,T)));
        Walker->Aim.Pitch=-73.-11.*Ease(1.7,3.8,T)+13.*Ease(5.2,6.98,T);
    }
    if (Route==TEXT("promenade"))
    {
        // A tight loop on the berm. The ordinary pawn actually walks it; no
        // animated transform, rail, flying camera or viewpoint-dependent scenery.
        const double U=double(Frame)/FMath::Max(Length-1,1);
        const double Turn=Ease(.035,.96,U);
        const double Theta=2.*PI*Turn;
        Walker->Aim.Yaw=-92.+360.*Turn;
        Walker->Aim.Pitch=-10.+23.*Ease(.26,.46,Turn)-23.*Ease(.50,.70,Turn)
                           -8.*Ease(.04,.16,Turn)+8.*Ease(.16,.27,Turn);
        const double T=FMath::Clamp((U-.035)/.925,0.,1.);
        const double Omega=2.*PI*6.*T*(1.-T)/(.925*double(FMath::Max(1,Length-1))/Rate);
        // Slight crab angle so a step forward brings the high-water line past
        // the eye. Drifting inland, the palm canopy clears the cliff silhouette.
        const double Yaw=Theta-PI*.48;
        Walker->Move(Dt,FVector(FMath::Cos(Yaw),FMath::Sin(Yaw),0)*(1.56*Omega/1.33));
    }
    if (Route==TEXT("trail"))
    {
        const double T=double(Frame)/Rate;
        Walker->Aim.Yaw=-180.*Ease(4.05,7.55,T);
        Walker->Aim.Pitch=-12.-49.*Ease(4.6,7.45,T);
        Walker->Move(Dt,FVector(.87*Ease(.0,.68,T)*(1.-Ease(3.14,3.98,T)),0,0));
    }
    if (Route==TEXT("ramble"))
    {
        Walker->FollowShore(Dt,bBench ? Walker->GetWorld()->GetTimeSeconds()-BenchStart : double(Frame)/Rate);
    }
    if (Route==TEXT("sundial"))
    {
        // Move the real directional light and sky disk, not a grade over an image.
        const double Phase=double(Frame)/FMath::Max(Length-1,1);
        Walker->DayAngle=16.-12.5*Ease(.08,.89,Phase);
        Walker->UpdateSun();
    }
    if (Route==TEXT("shore"))
    {
        const double T=double(Frame)/Rate;
        Walker->Aim.Yaw=-32-42*Ease(1,5.6,T)+44*Ease(6.6,10.4,T);
        Walker->Aim.Pitch=-11+7*Ease(1,5.,T)-25*Ease(5.,8.5,T);
        Walker->Move(Dt,FVector(.82,-.39,0)*(.62*Ease(0.,.55,T)*(1.-Ease(5.5,6.6,T))));
    }
    return true;
}

void FBeachRecorder::AfterDraw()
{
    if (bFinished || !Client.IsValid() || !Client->Viewport) return;
    if (!bRecord)
    {
        // The viewport can draw loading frames before the pawn receives a world tick.
        // Ignore them, and never admit more than one draw for a simulation instant.
        const double World=Walker->GetWorld()->GetTimeSeconds();
        if (!bBench && (World < .5/Rate || World<=LastWarmTime)) return;
        LastWarmTime=World;
        ++Warm;
        if (Warm==32 || Warm==WarmTarget-12)
        {
            Drain();
            IStreamingManager::Get().StreamAllResources(4.f);
            Drain();
        }
        if (Warm==WarmTarget-19 && FParse::Param(FCommandLine::Get(),TEXT("MorneProfile")))
        {
            // Never mix this high-overhead scope capture into an uncapped timing run.
            GEngine->Exec(Walker->GetWorld(),TEXT("r.ProfileGPU.ShowUI 0"));
            GEngine->Exec(Walker->GetWorld(),TEXT("r.ProfileGPU.ThresholdPercent 0"));
            GEngine->Exec(Walker->GetWorld(),TEXT("r.ProfileGPU.UnicodeOutput 0"));
            GEngine->Exec(Walker->GetWorld(),TEXT("r.ProfileGPU.ShowLeafEvents 1"));
            const bool Requested=GEngine->Exec(Walker->GetWorld(),TEXT("ProfileGPU"));
            UE_LOG(LogTemp,Display,TEXT("SHORE profile requested=%d"),Requested);
        }
        if (Pending()==0) ++Steady; else Steady=0;
        if (Warm>WarmTarget+1800) {Fail(TEXT("compilation did not settle")); return;}
        if (Warm>=WarmTarget && Steady>=12)
        {
            Size=Client->Viewport->GetSizeXY();
            UE_LOG(LogTemp,Display,TEXT("TAKE start warm=%d pending=%d %dx%d"),Warm,Pending(),Size.X,Size.Y);
            LastTime=FPlatformTime::Seconds();
            BenchStart=Walker->GetWorld()->GetTimeSeconds();
            bRecord=true;
        }
        return;
    }
    const double Now=FPlatformTime::Seconds();
    const double Millis=1000.*(Now-LastTime);
    LastTime=Now;
    if (Pending()!=0) { Fail(TEXT("late compilation")); return; }
    if (Size!=Client->Viewport->GetSizeXY()) { Fail(TEXT("viewport resized"));return; }
    if (!bBench)
    {
        TArray<FColor> Pixels;
        if (!Client->Viewport->ReadPixels(Pixels) || Pixels.Num()!=Size.X*Size.Y) { Fail(TEXT("pixel read"));return; }
        if (Linear && !Linear->Save(Output,Frame,Size)) { Fail(TEXT("linear read"));return; }
        if (Walker->Sound && Length>3)
        {
            const int32 Target=FMath::RoundToInt(48000.*(Frame+1)/Rate);
            Walker->Sound->Paint(Target-Mix.Num()/2,Mix);
        }
        for (auto& PX:Pixels) PX.A=255;
        if (bRaw)
        {
            const auto Filename=Output/FString::Printf(TEXT("view_%05d.bgra"),Frame);
            const auto Bytes=MakeArrayView(reinterpret_cast<const uint8*>(Pixels.GetData()),Pixels.Num()*4);
            if (!FFileHelper::SaveArrayToFile(Bytes,*Filename)) {Fail(TEXT("raw image write"));return;}
        }
        else
        {
            TArray64<uint8> Encoded;
            FImageUtils::PNGCompressImageArray(Size.X,Size.Y,Pixels,Encoded);
            const auto Filename=Output/FString::Printf(TEXT("view_%05d.png"),Frame);
            if (Encoded.IsEmpty() || !FFileHelper::SaveArrayToFile(Encoded,*Filename)) { Fail(TEXT("image write"));return; }
        }
    }
    const auto P=Walker->GetActorLocation();
    const auto E=Walker->Eye;
    const auto R=Walker->View;
    if (Walker->BodyLoaded)
    {
        for (int32 I=0;I<2;++I)
        {
            const auto& F=Walker->Feet[I];
            Footing+=FString::Printf(TEXT("%d,%d,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.6f,%d,%.5f,%.5f,%.5f\n"),Frame,I,F.Down.X,F.Down.Y,F.Down.Z,F.Yaw,F.Clearance,F.Lift,F.Span,F.Swing,int(F.Soft),F.Seated,F.Surface,F.Damp);
        }
    }
    const auto* West=Walker->Sun ? Walker->Sun->FindComponentByClass<UDirectionalLightComponent>() : nullptr;
    Rows+=FString::Printf(TEXT("%d,%s,%s,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.5f,%.5f,%.5f,%d,%.4f,%d,%.6f,%.4f,%d,%d,%.3f,%.3f,%.6f,%d,%.3f\n"),Frame,bInput?TEXT("input"):TEXT("director"),*Key,P.X,P.Y,P.Z,Walker->Height,E.X,E.Y,E.Z,R.Yaw,R.Pitch,R.Roll,Walker->Steps,Walker->DayAngle,Pending(),Walker->GetWorld()->GetTimeSeconds(),Millis,Linear?Linear->GI:-1,int(Walker->Touring),West?West->Intensity:0.f,West?West->Temperature:0.f,Walker->Fill?Walker->Fill->Intensity:0.f,Linear?Linear->HitMode:-1,Linear?Linear->FinalGather:0.f);
    if (++Frame==Length) Finish();
}

void FBeachRecorder::Finish()
{
    if (Walker->BodyLoaded && !FFileHelper::SaveStringToFile(Footing,*(Output/TEXT("footing.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
    {Fail(TEXT("footing write"));return;}
    if (Mix.Num()>0)
    {
        for (int32 I=0;I<FMath::Min(4000,Mix.Num());++I) Mix.Last(I)=int16(Mix.Last(I)*(float(I)/4000.f));
        if (!FShoreSound::WriteWave(Output/TEXT("shore.wav"),Mix)) {Fail(TEXT("sound output"));return;}
    }
    int32 Stands=0,Instances=0;
    float SkyLight=0;
    for (TActorIterator<AShoreStand> S(Walker->GetWorld());S;++S)
    {
        if (!S->Plants || !S->Plants->GetStaticMesh()) continue;
        ++Stands;
        Instances+=S->Plants->GetInstanceCount();
    }
    for (TActorIterator<ASkyLight> S(Walker->GetWorld());S;++S)
        if (auto* C=S->FindComponentByClass<USkyLightComponent>(); C && C->IsVisible()) SkyLight+=C->Intensity;
    FString Report=FString::Printf(TEXT("{\"engine\":\"%s\",\"map\":\"%s\",\"route\":\"%s\",\"global_illumination\":%d,\"reflection\":%d,\"format\":%d,\"ray_tracing\":%d,\"hw_lumen\":%d,\"mesh_count\":%d,\"pending\":%d,\"w\":%d,\"h\":%d,\"frames\":%d,\"rate\":%d,\"warm\":%d,\"bench\":%d,\"screen\":%d,\"exposure_offset\":%d,\"body\":%d"),
        *FEngineVersion::Current().ToString(),*Walker->GetWorld()->GetMapName(),*Route,CVar(TEXT("r.DynamicGlobalIlluminationMethod")),CVar(TEXT("r.ReflectionMethod")),CVar(TEXT("r.SceneColorFormat")),int(IsRayTracingEnabled()),CVar(TEXT("r.Lumen.HardwareRayTracing")),NumMeshes,Pending(),Size.X,Size.Y,Frame,Rate,Warm,int(bBench),CVar(TEXT("r.ScreenPercentage")),CVar(TEXT("r.EyeAdaptation.CachedLightingPreExposure")),int(Walker->BodyLoaded));
    Report+=FString::Printf(TEXT(",\"stands\":%d,\"instances\":%d,\"surface_shadows\":%d,\"sky_capture\":%.5g,\"working_hdr\":%d"),Stands,Instances,CVar(TEXT("r.Shadow.Virtual.Enable")),SkyLight,int(Linear.IsValid()));
    Report+=FString::Printf(TEXT(",\"wash_rocks\":%d"),int(Walker->RinseStones));
    const bool LiveSky=Walker->Fill && Walker->Fill->IsRealTimeCaptureEnabled();
    const bool MeasureSky=Walker->Fill && !LiveSky && Linear.IsValid();
    Report+=FString::Printf(TEXT(",\"live_sky\":%d,\"sky_measured\":%d,\"sky_updates\":%d"),int(LiveSky),int(MeasureSky),Walker->SkyUpdates);
    if (MeasureSky)
    {
        // Never block a normal frame or a benchmark, nor read the CPU copy
        // in GPU-only sky capture mode. This is the DC term, not final GI.
        FlushRenderingCommands();
        const auto SkySH=Walker->Fill->GetIrradianceEnvironmentMap();
        Report+=FString::Printf(TEXT(",\"sky_sh0\":[%.8g,%.8g,%.8g]"),SkySH.R.V[0],SkySH.G.V[0],SkySH.B.V[0]);
    }
    Report+=FString::Printf(TEXT(",\"crossflow\":%d,\"immersed\":%d,\"wicking\":%d"),int(Walker->Crossflow),int(Walker->Immerse),int(Walker->Wicking));
    Report+=FString::Printf(TEXT(",\"live_waves\":%d,\"wave_ticks\":%d,\"wave_uploads\":%d,\"wave_peak_cm\":%.6g,\"wave_clamps\":%d"),int(Walker->WakeGrid.IsValid()),Walker->WakeTicks,Walker->WakeUploads,Walker->WakePeak,Walker->WakeClamps);
    Report+=FString::Printf(TEXT(",\"cloud_light\":%d"),Walker->Bank ? 1:0);
    Report+=FString::Printf(TEXT(",\"step_light\":%d"),int(Walker->StepLight));
    Report+=FString::Printf(TEXT(",\"visible_arms\":%d"),int(Walker->VisibleArms));
    Report+=FString::Printf(TEXT(",\"beach_foam\":%d"),int(Walker->BeachFoam));
    Report+=FString::Printf(TEXT(",\"refract\":%d"),int(Walker->Refract));
    Report+=FString::Printf(TEXT(",\"plant\":%d,\"banks\":%d"),int(Walker->PlantSoles),int(Walker->RaisedSand));
    Report+=FString::Printf(TEXT(",\"bar_kb\":%d,\"sea_mist\":%.7g"),CVar(TEXT("r.Vulkan.TempBlockSizeKB")),Walker->SeaMist);
    Report+=FString::Printf(TEXT(",\"rt_resident_pool_mb\":%d,\"rt_resident_lods\":%d,\"rt_resident_warning_percent\":%d"),
        CVar(TEXT("r.RayTracing.ResidentGeometryMemoryPoolSizeInMB")),CVar(TEXT("r.RayTracing.NumAlwaysResidentLODs")),
        CVar(TEXT("r.RayTracing.Debug.GeometryMemoryPool.AlwaysResidentWarningPercentage")));
    Report+=FString::Printf(TEXT(",\"omit_crown\":%d,\"study\":%d"),Walker->OmitCrown,int(Walker->Study));
    if (Linear)
    {
        const bool ScreenAO=CVar(TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO"))==1 && CVar(TEXT("r.Lumen.ScreenProbeGather.ShortRangeAO.HardwareRayTracing"))==0;
        Report+=FString::Printf(TEXT(",\"hit_mode\":%d,\"screen_ao\":%d,\"reflect_bounces\":%d,\"reflect_quality\":%.5g"),Linear->HitMode,int(ScreenAO),Linear->ReflectBounces,Linear->ReflectQuality);
        const bool GIActive=Linear->Game && !Linear->Capture && Linear->GI==1 && Linear->LumenShow && CVar(TEXT("r.Lumen.DiffuseIndirect.Allow"))==1;
        const bool RT=GIActive && Linear->RayView && IsRayTracingEnabled() && GRHISupportsRayTracing && (GRHISupportsRayTracingShaders || GRHISupportsInlineRayTracing) && CVar(TEXT("r.Lumen.HardwareRayTracing"))==1;
        Report+=FString::Printf(TEXT(",\"film_toe\":%.5g,\"local_shadow\":%.5g,\"indirect\":%.5g,\"final_gather\":%.5g,\"scene_quality\":%.5g"),Linear->Toe,Linear->LocalShadow,Linear->Indirect,Linear->FinalGather,Linear->SceneQuality);
        Report+=FString::Printf(TEXT(",\"scene_capture\":%d,\"postprocess_gi\":%d,\"postprocess_reflections\":%d,\"gi_active\":%d,\"rt_lumen_active\":%d,\"inline_binding\":%d"),int(Linear->Capture),Linear->GI,Linear->Reflection,int(GIActive),int(RT),int(Linear->Binding));
    }
    Report+=FString::Printf(TEXT(",\"spectral\":%d,\"bore\":%d,\"wet_memory\":%d,\"ripples\":%d,\"focus_light\":%d,\"prints\":%d,\"packaged\":%d}"),int(Walker->Spectrum),int(Walker->Shoaling),int(Walker->WetHistory),Walker->RippleCount,int(Walker->FocusLight),Walker->PrintCount,int(FPlatformProperties::RequiresCookedData() && !GIsEditor));
    if (!FFileHelper::SaveStringToFile(Rows,*(Output/TEXT("route.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM) || !FFileHelper::SaveStringToFile(Report,*(Output/TEXT("take.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))
    { Fail(TEXT("telemetry write"));return; }
    bFinished=true;
    UE_LOG(LogTemp,Display,TEXT("TAKE complete %s"),*Report);
    FPlatformMisc::RequestExit(false);
}

void FBeachRecorder::Fail(const FString& Why)
{
    bFinished=true;
    UE_LOG(LogTemp,Error,TEXT("TAKE rejected at %d: %s"),Frame,*Why);
    FPlatformMisc::RequestExitWithStatus(false,3);
}

void FBeachRecorder::Close()
{
    if (DrawHandle.IsValid() && Client.IsValid()) Client->OnEndDraw().Remove(DrawHandle);
    DrawHandle.Reset();
    if (Linear) { FlushRenderingCommands(); Linear.Reset(); }
}
