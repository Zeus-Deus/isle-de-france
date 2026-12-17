#include "ShoreLinear.h"
#include "Engine/Engine.h"
#include "Misc/FileHelper.h"
#include "PostProcess/PostProcessMaterialInputs.h"
#include "RenderGraphBuilder.h"
#include "RenderGraphUtils.h"
#include "RenderingThread.h"
#include "RHICommandList.h"
#include "SceneManagement.h"
#include "SceneView.h"
#include "ScreenPass.h"

void FShoreLinear::SubscribeToPostProcessingPass(EPostProcessingPass Pass,const FSceneView& View,FPostProcessingPassDelegateArray& Callbacks,bool Active)
{
    if (Pass==EPostProcessingPass::BeforeDOF && View.bIsGameView && !View.bIsSceneCapture && !View.bIsReflectionCapture)
        Callbacks.Add(FPostProcessingPassDelegate::CreateRaw(this,&FShoreLinear::Collect));
}

FScreenPassTexture FShoreLinear::Collect(FRDGBuilder& Graph,const FSceneView& View,const FPostProcessMaterialInputs& In)
{
    const int32 Tag=Wanted.Exchange(-1);
    if (Tag>=0)
    {
        const FScreenPassTextureSlice Scene=In.GetInput(EPostProcessMaterialInput::SceneColor);
        FRDGTextureRef Texture=Scene.TextureSRV->GetParent();
        const FIntRect Rect=Scene.ViewRect;
        PreExposure=View.State ? View.State->GetPreExposure() : 0;
        GI=int32(View.FinalPostProcessSettings.DynamicGlobalIlluminationMethod);
        Reflection=int32(View.FinalPostProcessSettings.ReflectionMethod);
        Toe=View.FinalPostProcessSettings.FilmToe;
        LocalShadow=View.FinalPostProcessSettings.LocalExposureShadowContrastScale;
        Indirect=View.FinalPostProcessSettings.IndirectLightingIntensity;
        FinalGather=View.FinalPostProcessSettings.LumenFinalGatherQuality;
        SceneQuality=View.FinalPostProcessSettings.LumenSceneLightingQuality;
        const auto Mode=View.FinalPostProcessSettings.LumenRayLightingMode;
        HitMode=Mode==ELumenRayLightingModeOverride::HitLighting ? 1 :
            Mode==ELumenRayLightingModeOverride::HitLightingForReflections ? 2 :
            Mode==ELumenRayLightingModeOverride::SurfaceCache ? 0:-1;
        ReflectBounces=View.FinalPostProcessSettings.LumenMaxReflectionBounces;
        ReflectQuality=View.FinalPostProcessSettings.LumenReflectionQuality;
        Game=View.bIsGameView;
        Capture=View.bIsSceneCapture;
        LumenShow=View.Family && View.Family->EngineShowFlags.LumenGlobalIllumination;
        RayView=View.IsRayTracingAllowedForView();
        Binding=View.GetInlineRayTracingBindingDataBuffer()!=nullptr;
        if (Texture->Desc.Format==PF_FloatRGBA)
        {
            AddReadbackTexturePass(Graph,RDG_EVENT_NAME("LeMorne Raw SceneColour"),Texture,
                [this,Texture,Rect,Tag](FRHICommandListImmediate& Cmd)
                {
                    FReadSurfaceDataFlags Flags(RCM_MinMax);
                    Flags.SetLinearToGamma(false);
                    Cmd.ReadSurfaceFloatData(Texture->GetRHI(),Rect,Data,Flags);
                    Size=Rect.Size();
                    Received=Tag;
                });
        }
        else UE_LOG(LogTemp,Error,TEXT("SHORE not FP16 at pre-bloom: %d"),int32(Texture->Desc.Format));
    }
    return In.ReturnUntouchedSceneColorForPostProcessing(Graph);
}

bool FShoreLinear::Save(const FString& Output,int32 Frame,FIntPoint Dimensions)
{
    FlushRenderingCommands();
    if (Received!=Frame || Dimensions!=Size || PreExposure<=0 || Data.Num()!=Size.X*Size.Y)
    {
        UE_LOG(LogTemp,Error,TEXT("SHORE linear mismatch tag %d/%d (%d x %d) count %d pre %g"),Received,Frame,Size.X,Size.Y,Data.Num(),PreExposure);
        return false;
    }
    static_assert(sizeof(FFloat16Color)==8);
    const auto Path=Output/FString::Printf(TEXT("linear_%05d.rgba16f"),Frame);
    const auto Bytes=MakeArrayView(reinterpret_cast<const uint8*>(Data.GetData()),Data.Num()*8);
    const FString Meta=FString::Printf(TEXT("{\"frame\":%d,\"w\":%d,\"h\":%d,\"pre_exposure\":%.10g}\n"),Frame,Size.X,Size.Y,PreExposure);
    return FFileHelper::SaveArrayToFile(Bytes,*Path) && FFileHelper::SaveStringToFile(Meta,*(Output/TEXT("linear.jsonl")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM,&IFileManager::Get(),FILEWRITE_Append);
}
