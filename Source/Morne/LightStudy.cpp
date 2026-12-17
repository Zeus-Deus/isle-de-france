#include "BeachWalker.h"
#include "BeachRecorder.h"
#include "ShoreLinear.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Guid.h"
#include "Misc/Paths.h"
#include "RenderingThread.h"
#include "UnrealClient.h"

// A single request for the next game draw. Do not change simulation time,
// enter photo mode, create a second camera or run readbacks during normal play.
void ABeachWalker::RequestLightStudy()
{
    auto* Client=GetWorld()->GetGameViewport();
    if (!Client || !Client->Viewport || StudyBuffer || (Recorder && !Recorder->CanStudy())) return;
    StudyViewport=Client;
    StudyTag=Recorder ? Recorder->CurrentFrame() : 0;
    StudyBuffer=FSceneViewExtensions::NewExtension<FShoreLinear>();
    StudyBuffer->Arm(StudyTag);
    StudyHandle=Client->OnEndDraw().AddUObject(this,&ABeachWalker::FinishLightStudy);
}

void ABeachWalker::CancelLightStudy()
{
    if (StudyHandle.IsValid() && StudyViewport.IsValid()) StudyViewport->OnEndDraw().Remove(StudyHandle);
    StudyHandle.Reset();
    StudyViewport.Reset();
    if (StudyBuffer) { FlushRenderingCommands(); StudyBuffer.Reset(); }
}

void ABeachWalker::FinishLightStudy()
{
    FViewport* Viewport=StudyViewport.IsValid()?StudyViewport->Viewport:nullptr;
    if (Viewport && StudyBuffer)
    {
        const FString Root=(Recorder ? Recorder->TakePath() : FPaths::ProjectSavedDir())/TEXT("LightStudies");
        const FString Stem=FDateTime::UtcNow().ToString(TEXT("%Y%m%d-%H%M%S-"))+FGuid::NewGuid().ToString(EGuidFormats::Digits);
        const FString Dir=Root/Stem;
        if (StudyBuffer->WriteStudy(Dir,StudyTag,*Viewport,GetWorld()->GetMapName(),Eye,View,DayAngle))
        {
            UE_LOG(LogTemp,Display,TEXT("SHORE light study: %s"),*FPaths::ConvertRelativePathToFull(Dir));
        }
        else UE_LOG(LogTemp,Warning,TEXT("SHORE light study could not be completed: %s"),*Dir);
    }
    CancelLightStudy();
}

bool FShoreLinear::WriteStudy(const FString& Dir,int32 Tag,FViewport& Viewport,const FString& Map,
    const FVector& Eye,const FRotator& Pose,float SunDegrees)
{
    FlushRenderingCommands();
    if (Received!=Tag || !(PreExposure>0.f) || !FMath::IsFinite(PreExposure) || !Game || Capture ||
        Size.X<=0 || Size.Y<=0 || int64(Size.X)*Size.Y!=Data.Num()) return false;
    IFileManager& Files=IFileManager::Get();
    if (Files.DirectoryExists(*Dir) || !Files.MakeDirectory(*Dir,true)) return false;
    // Recover scene units before widening to an EXR. Half-float EXR would
    // overflow on a directly seen sun with the camera pre-exposure removed.
    TArray<FLinearColor> Scene;
    Scene.Reserve(Data.Num());
    for (const auto& Pixel:Data)
    {
        const float R=Pixel.R.GetFloat()/PreExposure;
        const float G=Pixel.G.GetFloat()/PreExposure;
        const float B=Pixel.B.GetFloat()/PreExposure;
        if (!FMath::IsFinite(R) || !FMath::IsFinite(G) || !FMath::IsFinite(B)) return false;
        Scene.Emplace(R,G,B,1.f);
    }
    if (!FImageUtils::SaveImageByExtension(*(Dir/TEXT("Scene.exr")),FImageView(Scene.GetData(),Size.X,Size.Y))) return false;
    const FIntPoint Screen=Viewport.GetSizeXY();
    const bool DisplayHDR=Viewport.IsHDRViewport();
    // Never label an HDR swapchain readback as an SDR screenshot.
    if (!DisplayHDR)
    {
        TArray<FColor> ViewPixels;
        if (!Viewport.ReadPixels(ViewPixels) || int64(Screen.X)*Screen.Y!=ViewPixels.Num()) return false;
        for (auto& PX:ViewPixels) PX.A=255;
        if (!FImageUtils::SaveImageByExtension(*(Dir/TEXT("View.png")),FImageView(ViewPixels.GetData(),Screen.X,Screen.Y))) return false;
    }
    // This file is the completion marker. Keep it last, and never write it
    // when the EXR or the expected same-draw preview failed.
    const FString Info=FString::Printf(TEXT("{\"map\":\"%s\",\"frame\":%d,\"stage\":\"before DOF\",\"space\":\"scene linear Rec.709 D65\",\"pre_exposure\":%.10g,\"linear_width\":%d,\"linear_height\":%d,\"view_width\":%d,\"view_height\":%d,\"hdr_viewport\":%d,\"eye_cm\":[%.5f,%.5f,%.5f],\"yaw_pitch_roll\":[%.6f,%.6f,%.6f],\"sun_deg\":%.6f,\"gi\":%d,\"hit_mode\":%d,\"gather\":%.3f,\"scene_quality\":%.3f,\"reflection_bounces\":%d,\"pre_exposure_removed\":true}\n"),
        *Map,Tag,PreExposure,Size.X,Size.Y,Screen.X,Screen.Y,int(DisplayHDR),Eye.X,Eye.Y,Eye.Z,Pose.Yaw,Pose.Pitch,Pose.Roll,SunDegrees,GI,HitMode,FinalGather,SceneQuality,ReflectBounces);
    return FFileHelper::SaveStringToFile(Info,*(Dir/TEXT("Light.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}
