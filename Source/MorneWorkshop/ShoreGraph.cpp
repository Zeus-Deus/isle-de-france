#include "ShoreWorkshop.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetCompilingManager.h"
#include "Engine/Texture2D.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Materials/Material.h"
#include "MaterialDomain.h"
#include "Materials/MaterialExpressionCustom.h"
#include "Materials/MaterialExpressionSceneTexture.h"
#include "Engine/BlendableInterface.h"
#include "Materials/MaterialExpressionSingleLayerWaterMaterialOutput.h"
#include "Materials/MaterialExpressionThinTranslucentMaterialOutput.h"
#include "Materials/MaterialExpressionScalarParameter.h"
#include "Materials/MaterialExpressionVectorParameter.h"
#include "Materials/MaterialExpressionTextureObject.h"
#include "Materials/MaterialExpressionTextureObjectParameter.h"
#include "Materials/MaterialExpressionWorldPosition.h"
#include "Materials/MaterialExpressionTextureCoordinate.h"
#include "Materials/MaterialExpressionVertexColor.h"
#include "Materials/MaterialExpressionTime.h"
#include "Materials/MaterialExpressionCameraVectorWS.h"
#include "Materials/MaterialExpressionCameraPositionWS.h"
#include "Materials/MaterialExpressionVertexNormalWS.h"
#include "Materials/MaterialExpressionObjectPositionWS.h"

namespace ShoreGraph
{
    using FSpec = TSharedPtr<FJsonObject>;

    template<typename T> T* Add(UMaterial* M, int32 X, int32 Y)
    {
        T* Node = NewObject<T>(M,NAME_None,RF_Transactional);
        Node->Material = M;
        Node->MaterialExpressionEditorX = X;
        Node->MaterialExpressionEditorY = Y;
        Node->UpdateMaterialExpressionGuid(true,false);
        M->GetExpressionCollection().AddExpression(Node);
        return Node;
    }

    UMaterialExpression* Source(UMaterial* M, FName Param, const FString& Type, int32 Y, int32& Port)
    {
        const int32 X = -1520;
        Port=0;
        if (Type==TEXT("World") || Type==TEXT("Original"))
        {
            auto* P = Add<UMaterialExpressionWorldPosition>(M,X,Y);
            P->WorldPositionShaderOffset = Type==TEXT("Original") ? WPT_ExcludeAllShaderOffsets : WPT_Default;
            return P;
        }
        if (Type==TEXT("Object")) return Add<UMaterialExpressionObjectPositionWS>(M,X,Y);
        if (Type==TEXT("Eye")) return Add<UMaterialExpressionCameraVectorWS>(M,X,Y);
        if (Type==TEXT("CameraOrigin")) return Add<UMaterialExpressionCameraPositionWS>(M,X,Y);
        if (Type==TEXT("SceneInput") || Type==TEXT("Depth"))
        {
            if (M->MaterialDomain!=MD_PostProcess) return nullptr;
            auto* Sample=Add<UMaterialExpressionSceneTexture>(M,X,Y);
            Sample->SceneTextureId=Type==TEXT("Depth")?PPI_SceneDepth:PPI_PostProcessInput0;
            return Sample;
        }
        if (Type==TEXT("VN")) return Add<UMaterialExpressionVertexNormalWS>(M,X,Y);
        if (Type==TEXT("Time")) return Add<UMaterialExpressionTime>(M,X,Y);
        if (Type==TEXT("UV") || Type==TEXT("UV1"))
        {
            auto* UV = Add<UMaterialExpressionTextureCoordinate>(M,X,Y);
            UV->CoordinateIndex = Type==TEXT("UV1") ? 1 : 0;
            return UV;
        }
        if (Type==TEXT("Vertex") || Type==TEXT("Alpha"))
        {
            Port = Type==TEXT("Alpha") ? 4 : 0;
            return Add<UMaterialExpressionVertexColor>(M,X,Y);
        }
        if (Type.StartsWith(TEXT("S:")))
        {
            auto* F = Add<UMaterialExpressionScalarParameter>(M,X,Y);
            F->ParameterName=Param;
            F->DefaultValue=FCString::Atof(*Type.Mid(2));
            F->UpdateParameterGuid(true,false);
            return F;
        }
        if (Type.StartsWith(TEXT("V:")))
        {
            auto* C = Add<UMaterialExpressionVectorParameter>(M,X,Y);
            C->ParameterName=Param;
            TArray<FString> V;
            Type.Mid(2).ParseIntoArray(V,TEXT(","));
            if (V.Num()!=3) return nullptr;
            C->DefaultValue=FLinearColor(FCString::Atof(*V[0]),FCString::Atof(*V[1]),FCString::Atof(*V[2]),1.f);
            C->UpdateParameterGuid(true,false);
            return C;
        }
        if (Type.StartsWith(TEXT("Dynamic:T_")))
        {
            const FString ID=Type.Mid(8);
            auto* Texture=Add<UMaterialExpressionTextureObjectParameter>(M,X,Y);
            Texture->ParameterName=Param;
            Texture->Texture=LoadObject<UTexture2D>(nullptr,*(TEXT("/Game/LeMorne/Textures/")+ID+TEXT(".")+ID));
            if (!Texture->Texture) return nullptr;
            Texture->AutoSetSampleType();
            Texture->UpdateParameterGuid(true,false);
            return Texture;
        }
        if (Type.StartsWith(TEXT("T_")))
        {
            auto* T=Add<UMaterialExpressionTextureObject>(M,X,Y);
            T->Texture=LoadObject<UTexture2D>(nullptr,*(TEXT("/Game/LeMorne/Textures/")+Type+TEXT(".")+Type));
            if (!T->Texture) return nullptr;
            T->AutoSetSampleType();
            return T;
        }
        return nullptr;
    }

    struct FSocket { EMaterialProperty Property; ECustomMaterialOutputType Type; };
    const TMap<FString,FSocket> Ports={
        {TEXT("Albedo"),{MP_BaseColor,CMOT_Float3}}, {TEXT("Glow"),{MP_EmissiveColor,CMOT_Float3}},
        {TEXT("Nrm"),{MP_Normal,CMOT_Float3}}, {TEXT("Rough"),{MP_Roughness,CMOT_Float1}},
        {TEXT("Spec"),{MP_Specular,CMOT_Float1}}, {TEXT("Cover"),{MP_OpacityMask,CMOT_Float1}},
        {TEXT("Cavity"),{MP_AmbientOcclusion,CMOT_Float1}}, {TEXT("Alpha"),{MP_Opacity,CMOT_Float1}},
        {TEXT("LightThrough"),{MP_SubsurfaceColor,CMOT_Float3}}, {TEXT("Bend"),{MP_WorldPositionOffset,CMOT_Float3}},
        {TEXT("Parallax"),{MP_Refraction,CMOT_Float2}}, {TEXT("Metal"),{MP_Metallic,CMOT_Float1}},
        {TEXT("Scatter"),{MP_MAX,CMOT_Float3}}, {TEXT("Absorb"),{MP_MAX,CMOT_Float3}},
        {TEXT("Phase"),{MP_MAX,CMOT_Float1}}, {TEXT("Bottom"),{MP_MAX,CMOT_Float3}},
        {TEXT("Transmit"),{MP_MAX,CMOT_Float3}}, {TEXT("Coverage"),{MP_MAX,CMOT_Float1}}
    };

    bool Node(UMaterial* M, const FSpec& Block, int32 Y, UMaterialExpressionSingleLayerWaterMaterialOutput* Water,
              UMaterialExpressionThinTranslucentMaterialOutput* Glass)
    {
        auto* Code=Add<UMaterialExpressionCustom>(M,-820,Y);
        Code->Description=Block->GetStringField(TEXT("label"));
        Code->Code=Block->GetStringField(TEXT("code"));
        Code->Inputs.Reset();
        Code->AdditionalOutputs.Reset();
        for (const auto& Entry : Block->GetObjectField(TEXT("inputs"))->Values)
        {
            int32 Port=0;
            FCustomInput In;
            In.InputName=FName(*Entry.Key);
            auto* Expr=Source(M,In.InputName,Entry.Value->AsString(),Y,Port);
            if (!Expr || !Expr->GetOutputs().IsValidIndex(Port))
            {
                UE_LOG(LogTemp,Error,TEXT("SHORE %s invalid input %s : %s port %d"), *M->GetName(),*Entry.Key,*Entry.Value->AsString(),Port);
                return false;
            }
            In.Input.Connect(Port,Expr);
            Code->Inputs.Add(In);
            Y+=240;
        }
        const auto& Out=Block->GetArrayField(TEXT("outputs"));
        TArray<FExpressionInput*> Targets;
        for (const auto& Item : Out)
        {
            const FString ID=Item->AsString();
            const FSocket* Socket=Ports.Find(ID);
            if (!Socket) return false;
            FExpressionInput* Target=nullptr;
            if (Socket->Property!=MP_MAX) Target=M->GetExpressionInputForProperty(Socket->Property);
            else if (Water)
            {
                if (ID==TEXT("Scatter")) Target=&Water->ScatteringCoefficients;
                if (ID==TEXT("Absorb")) Target=&Water->AbsorptionCoefficients;
                if (ID==TEXT("Phase")) Target=&Water->PhaseG;
                if (ID==TEXT("Bottom")) Target=&Water->ColorScaleBehindWater;
            }
            else if (Glass)
            {
                if (ID==TEXT("Transmit")) Target=&Glass->TransmittanceColor;
                if (ID==TEXT("Coverage")) Target=&Glass->SurfaceCoverage;
            }
            if (!Target) return false;
            if (Targets.IsEmpty()) Code->OutputType=Socket->Type;
            else
            {
                FCustomOutput OutPin;
                OutPin.OutputName=FName(*ID);
                OutPin.OutputType=Socket->Type;
                Code->AdditionalOutputs.Add(OutPin);
            }
            Targets.Add(Target);
        }
        Code->RebuildOutputs();
        if (Code->GetOutputs().Num()!=Targets.Num()) return false;
        for (int32 i=0;i<Targets.Num();i++) Targets[i]->Connect(i,Code);
        return true;
    }
}

UMaterial* UShoreWorkshop::BuildMaterial(const FString& Specification)
{
    using namespace ShoreGraph;
    FSpec Spec;
    if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Specification),Spec) || !Spec) return nullptr;
    const FString Name=Spec->GetStringField(TEXT("name"));
    const FString Kind=Spec->GetStringField(TEXT("kind"));
    if (!Name.StartsWith(TEXT("M_"))) return nullptr;
    for (auto Letter : Name) if (!(FChar::IsAlnum(Letter) || Letter == '_')) return nullptr;
    const FString Path=TEXT("/Game/LeMorne/Materials/")+Name;
    UMaterial* M=nullptr;
    if (FPackageName::DoesPackageExist(Path)) M=LoadObject<UMaterial>(nullptr,*(Path+TEXT(".")+Name));
    if (!M)
    {
        auto* Pkg=CreatePackage(*Path);
        Pkg->FullyLoad();
        M=NewObject<UMaterial>(Pkg,*Name,RF_Public|RF_Standalone|RF_Transactional);
        FAssetRegistryModule::AssetCreated(M);
    }
    M->PreEditChange(nullptr);
    for (const auto& Pair:Ports)
    {
        if (Pair.Value.Property!=MP_MAX)
        {
            if (auto* In=M->GetExpressionInputForProperty(Pair.Value.Property)) *In=FExpressionInput();
        }
    }
    M->GetExpressionCollection().Empty();
    const bool Ocean=Kind==TEXT("water"), Leaves=Kind==TEXT("leaves"), Dome=Kind==TEXT("sky");
    const bool Projector=Kind==TEXT("sunbank"),Lens=Kind==TEXT("waterlens"),Visor=Kind==TEXT("visor"),Silver=Kind==TEXT("silver"),Flame=Kind==TEXT("flame");
    M->MaterialDomain=Lens || Visor ? MD_PostProcess : Projector ? MD_LightFunction : MD_Surface;
    if (Lens)
    {
        // Keep the game colour buffer in its native pre-exposed HDR units.
        // Only radiance newly integrated along the ray needs that scale.
        M->BlendableLocation=BL_SceneColorBeforeDOF;
        M->bDisablePreExposureScale=true;
        M->bIsBlendable=false;
    }
    if (Visor)
    {
        // Fixed to the head: after the image is settled and developed, or
        // the history would smear its edge whenever the head turned.
        M->BlendableLocation=BL_SceneColorAfterTonemapping;
        M->bIsBlendable=false;
    }
    M->bIsSky=Dome;
    M->TwoSided=Spec->GetBoolField(TEXT("double"));
    M->BlendMode=Flame ? BLEND_Additive : Silver ? BLEND_Translucent : Spec->GetBoolField(TEXT("mask")) ? BLEND_Masked : BLEND_Opaque;
    M->OpacityMaskClipValue=.34f;
    M->SetShadingModel(Dome || Projector || Lens || Visor || Flame ? MSM_Unlit : Leaves ? MSM_TwoSidedFoliage :
                       Ocean ? MSM_SingleLayerWater : Silver ? MSM_ThinTranslucent : MSM_DefaultLit);
    if (Silver)
    {
        // A single, two-sided carrier. The print and the rubbing beneath
        // it must share depth of field, not two stacked copies of the dye.
        M->TranslucencyLightingMode=TLM_SurfacePerPixelLighting;
        M->TranslucencyPass=MTP_BeforeDOF;
        M->bOutputTranslucentVelocity=true;
    }
    // Burning gas hides nothing behind it. It only adds its own light.
    if (Flame) M->TranslucencyPass=MTP_BeforeDOF;
    M->bTangentSpaceNormal=!Spec->GetBoolField(TEXT("world_normal"));
    M->SetUsageByFlag(MATUSAGE_InstancedStaticMeshes,Spec->GetBoolField(TEXT("instance")));
    M->SetUsageByFlag(MATUSAGE_Nanite,Spec->GetBoolField(TEXT("nanite")));
    bool Skeletal=false;
    if(Spec->TryGetBoolField(TEXT("skeletal"),Skeletal))M->SetUsageByFlag(MATUSAGE_SkeletalMesh,Skeletal);
    M->bAutomaticallySetUsageInEditor=true;
    if (Ocean || Silver) M->RefractionMethod=RM_2DOffset;
    auto* Water=Ocean ? Add<UMaterialExpressionSingleLayerWaterMaterialOutput>(M,-300,900) : nullptr;
    auto* Glass=Silver ? Add<UMaterialExpressionThinTranslucentMaterialOutput>(M,-300,900) : nullptr;
    int32 Y=-260;
    for (const auto& Block:Spec->GetArrayField(TEXT("blocks")))
    {
        if (!Node(M,Block->AsObject(),Y,Water,Glass))
        {
            UE_LOG(LogTemp,Error,TEXT("SHORE graph failed: %s"),*Name);
            return nullptr;
        }
        Y+=350+240*Block->AsObject()->GetObjectField(TEXT("inputs"))->Values.Num();
    }
    if (Glass && (!Glass->TransmittanceColor.IsConnected() || !Glass->SurfaceCoverage.IsConnected()))return nullptr;
    M->PostEditChange();
    M->MarkPackageDirty();
    UE_LOG(LogTemp,Display,TEXT("SHORE authored %s"),*Name);
    return M;
}
