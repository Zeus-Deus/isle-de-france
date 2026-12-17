#pragma once
#include "CoreMinimal.h"
#include "SceneViewExtension.h"

class FViewport;

/** A short-lived, opt-in measurement at UE's SceneColorBeforeDOF hook.
 * This deliberately synchronizes a GPU readback; it must never be enabled in a perf run. */
class FShoreLinear final : public FSceneViewExtensionBase
{
public:
    explicit FShoreLinear(const FAutoRegister& Register) : FSceneViewExtensionBase(Register) {}
    virtual void SubscribeToPostProcessingPass(EPostProcessingPass Pass,const FSceneView& View,FPostProcessingPassDelegateArray& Callbacks,bool Active) override;
    void Arm(int32 Frame) { Wanted.Store(Frame); }
    bool Save(const FString& Output, int32 Frame, FIntPoint Dimensions);
    bool WriteStudy(const FString& Dir, int32 Tag, FViewport& Viewport, const FString& Map,
        const FVector& Eye, const FRotator& Pose, float SunDegrees);
    int32 GI=-1, Reflection=-1, HitMode=-1, ReflectBounces=0;
    float ReflectQuality=0;
    float Toe=0, LocalShadow=0, Indirect=0, FinalGather=0, SceneQuality=0;
    bool Game=false, Capture=false, LumenShow=false, RayView=false, Binding=false;
private:
    FScreenPassTexture Collect(FRDGBuilder& Graph, const FSceneView& View, const FPostProcessMaterialInputs& In);
    TAtomic<int32> Wanted{-1};
    int32 Received=-1;
    FIntPoint Size=FIntPoint::ZeroValue;
    TArray<FFloat16Color> Data;
    float PreExposure=0;
};
