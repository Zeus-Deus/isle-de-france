#include "ShoreWorkshop.h"
#include "WorkerImport.h"
#include "Engine/SkeletalMesh.h"
#include "AssetCompilingManager.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "ImageCore.h"
#include "ImageUtils.h"
#include "Materials/Material.h"
#include "Engine/BlendableInterface.h"
#include "MaterialDomain.h"
#include "Materials/MaterialExpressionCustom.h"
#include "Materials/MaterialExpressionTextureObject.h"
#include "Materials/MaterialExpressionThinTranslucentMaterialOutput.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Misc/SecureHash.h"
#include "MeshDescription.h"
#include "MeshDescriptionBuilder.h"
#include "Misc/FileHelper.h"
#include "PhysicsEngine/BodySetup.h"
#include "StaticMeshAttributes.h"
#include "StaticMeshResources.h"

namespace
{
    // Do not point the reimporter at the user's other content.
    template<typename T> T* Owned(const FString& Dir, const FString& Name)
    {
        if (Name.IsEmpty()) return nullptr;
        for (auto Letter : Name)
        {
            if (!(FChar::IsAlnum(Letter) || Letter == '_')) return nullptr;
        }
        const FString Path = TEXT("/Game/LeMorne/") + Dir + TEXT("/") + Name;
        if (FPackageName::DoesPackageExist(Path))
        {
            return LoadObject<T>(nullptr, *(Path + TEXT(".") + Name));
        }
        UPackage* Pkg = CreatePackage(*Path);
        if (T* InMemory = FindObject<T>(Pkg,*Name)) return InMemory;
        Pkg->FullyLoad();
        T* Obj = NewObject<T>(Pkg,*Name,RF_Public|RF_Standalone|RF_Transactional);
        FAssetRegistryModule::AssetCreated(Obj);
        return Obj;
    }

    struct FShorePoint
    {
        FVector3f Position, Normal;
        FVector3f Tangent;
        float BitangentSign;
        FVector2f Texture, Extra;
        FVector3f Color;
        float Alpha;
    };
    static_assert(sizeof(FShorePoint)==18*4);
}

UStaticMesh* UShoreWorkshop::BuildMesh(const FString& Name, const FString& File, UMaterialInterface* Material, bool Nanite, bool Collision)
{
    TArray<uint8> Bytes;
    if (!Material || !FFileHelper::LoadFileToArray(Bytes,*File) || Bytes.Num()<16) return nullptr;
    const uint32* Head = reinterpret_cast<const uint32*>(Bytes.GetData());
    const uint32 NV = Head[1], NT = Head[2];
    if (Head[0]!=0x314d5349 || !NV || !NT || Bytes.Num()!=16+int64(NV)*int64(sizeof(FShorePoint))+int64(NT)*12) return nullptr;
    const auto* Verts = reinterpret_cast<const FShorePoint*>(Bytes.GetData()+16);
    const auto* Tri = reinterpret_cast<const uint32*>(Verts+NV);
    FMeshDescription Description;
    FStaticMeshAttributes Attributes(Description);
    Attributes.Register();
    FMeshDescriptionBuilder Builder;
    Builder.SetMeshDescription(&Description);
    Builder.SetNumUVLayers(2);
    Builder.ReserveNewVertices(NV);
    Description.ReserveNewVertexInstances(NT*3);
    Description.ReserveNewTriangles(NT);
    Description.ReserveNewPolygons(NT);
    const FName Slot(TEXT("Surface"));
    const FPolygonGroupID Group = Builder.AppendPolygonGroup(Slot);
    Builder.SuspendMeshDescriptionIndexing();
    for (uint32 i=0;i<NV;++i)
    {
        if (Verts[i].Position.ContainsNaN() || Verts[i].Normal.ContainsNaN()) return nullptr;
        Builder.AppendVertex(FVector(Verts[i].Position)*100.);
    }
    for (uint32 i=0;i<NT;++i)
    {
        FVertexInstanceID Corners[3];
        for (uint32 j=0;j<3;++j)
        {
            const uint32 Index = Tri[3*i+j];
            if (Index>=NV) return nullptr;
            const FShorePoint& Pt = Verts[Index];
            const FVertexInstanceID C = Builder.AppendInstance(FVertexID(int32(Index)));
            Builder.SetInstanceTangentSpace(C, FVector(Pt.Normal), FVector(Pt.Tangent), Pt.BitangentSign);
            Builder.SetInstanceUV(C, FVector2D(Pt.Texture), 0);
            Builder.SetInstanceUV(C, FVector2D(Pt.Extra), 1);
            Builder.SetInstanceColor(C, FVector4f(Pt.Color, Pt.Alpha));
            Corners[j] = C;
        }
        // MeshDescription's front side is clockwise; retain the measured normals and UVs.
        Builder.AppendTriangle(Corners[0], Corners[2], Corners[1], Group);
    }
    Builder.ResumeMeshDescriptionIndexing();
    UStaticMesh* Mesh = Owned<UStaticMesh>(TEXT("Meshes"), Name);
    if (!Mesh) return nullptr;
    Mesh->PreEditChange(nullptr);
    Mesh->SetNumSourceModels(1);
    Mesh->GetStaticMaterials().Reset();
    Mesh->GetStaticMaterials().Add(FStaticMaterial(Material,Slot,Slot));
    auto& Settings = Mesh->GetSourceModel(0).BuildSettings;
    Settings.bRecomputeNormals = false;
    Settings.bRecomputeTangents = false;
    Settings.bGenerateLightmapUVs = false;
    Settings.bUseFullPrecisionUVs = true;
    Settings.bUseHighPrecisionTangentBasis = true;
    Settings.bRemoveDegenerates = true;
    Settings.DistanceFieldResolutionScale = Name.StartsWith(TEXT("SM_Sea")) || Name.Contains(TEXT("Dome")) ? 0.f : 1.f;
    // Both mounts opt out of ray visibility. Single-layer water renders the
    // displaced surface; building an acceleration structure for the *flat*
    // transfer would only pin a full-resolution, unreferenced ocean LOD.
    if(Name==TEXT("SM_SeaBay") || Name==TEXT("SM_SeaCrossing") || Name==TEXT("SM_Swell"))
        Mesh->bSupportRayTracing=false;
    // A flame is added light. No ray should ever hit it.
    if(Name==TEXT("SM_MarketFire"))Mesh->bSupportRayTracing=false;
    if(Name==TEXT("SM_Tropicbird"))
    {
        // A flat rest mesh cannot bound a wingbeat. In local cm, cover
        // both joint lengths about each pivot, including the tail fan.
        // check_plume_bounds verifies these against every authored point.
        Mesh->SetNegativeBoundsExtension(FVector(1.,3.,40.));
        Mesh->SetPositiveBoundsExtension(FVector(27.,3.,41.));
    }
    if(Name==TEXT("SM_PicPic"))
    {
        // The wing unfolds from the UV chart. Its excursion about the
        // foot fits in 12 cm; the supporting branches do not move.
        Mesh->SetNegativeBoundsExtension(FVector(12.));
        Mesh->SetPositiveBoundsExtension(FVector(12.));
    }
    Mesh->GetNaniteSettings().bEnabled = Nanite;
    if (Nanite && (Name==TEXT("SM_Beach") || Name==TEXT("SM_Strand")))
    {
        // The entire lagoon shares this mesh. Auto precision rounds the shallow tracks
        // away on kilometre-wide bounds. Use sub-millimetre positions on the rendered skin.
        // The separate, non-rendered walking mesh is authoritative for physics.
        auto& Surface=Mesh->GetNaniteSettings();
        Surface.PositionPrecision=4;
        Surface.FallbackTarget=ENaniteFallbackTarget::PercentTriangles;
        Surface.FallbackPercentTriangles=.19f;
        Surface.FallbackRelativeError=.1f;
    }
    else if (Nanite && Collision)
    {
        // Give collision-bearing rock ledges a denser physics and ray tracing proxy.
        auto& Proxy=Mesh->GetNaniteSettings();
        Proxy.FallbackTarget=ENaniteFallbackTarget::PercentTriangles;
        Proxy.FallbackPercentTriangles=.32f;
        Proxy.FallbackRelativeError=0.f;
    }
    Mesh->CreateMeshDescription(0,MoveTemp(Description));
    Mesh->CommitMeshDescription(0);
    // The last LOD in each BLAS group stays resident even when packed.
    // Keep the full-detail hands and hardware intact in the player's reach;
    // only use the light proxy below ~25 pixels at the field station.
    const bool Equipment=Name.StartsWith(TEXT("SM_Sail")) || Name.StartsWith(TEXT("SM_Launch")) ||
        Name.StartsWith(TEXT("SM_Case")) || Name.StartsWith(TEXT("SM_SplitFig")) ||
        Name.StartsWith(TEXT("SM_Fluke")) || Name==TEXT("SM_RunningBoard") ||
        Name.StartsWith(TEXT("SM_Sounding")) || Name==TEXT("SM_TorchHand") || Name==TEXT("SM_DiverTorch") ||
        Name==TEXT("SM_HelmHand") || Name==TEXT("SM_RailHand") || Name==TEXT("SM_DialHand") || Name==TEXT("SM_DepthBody") ||
        Name.StartsWith(TEXT("SM_Chelonia")) || Name.StartsWith(TEXT("SM_Garden")) || Name.StartsWith(TEXT("SM_Shoal")) ||
        Name==TEXT("SM_RecoveredCamera") || Name==TEXT("SM_EdgeGrip") || Name==TEXT("SM_BrakeHand") ||
        Name==TEXT("SM_ScullHand") || Name==TEXT("SM_CrankHand") || Name.StartsWith(TEXT("SM_LooseFin")) ||
        Name==TEXT("SM_ReturnPickup") || Name==TEXT("SM_Returns") || Name==TEXT("SM_Ornata") ||
        Name==TEXT("SM_MeasureStreet") || Name.StartsWith(TEXT("SM_DryGarden")) ||
        Name==TEXT("SM_Undercroft") || Name.StartsWith(TEXT("SM_Freight")) ||
        Name==TEXT("SM_WashPass") || Name==TEXT("SM_GlassTurn") || Name.StartsWith(TEXT("SM_Row")) ||
        Name==TEXT("SM_BreadOven") || Name==TEXT("SM_MarkedLoaf") || Name==TEXT("SM_OvenStock") ||
        Name==TEXT("SM_WindRack") || Name.StartsWith(TEXT("SM_Market")) || Name==TEXT("SM_WaterJar") ||
        Name==TEXT("SM_FilterHearth") || Name.StartsWith(TEXT("SM_BearHand"));
    if(Equipment && !Nanite && !Collision && NT>=32000)
    {
        auto& Distant=Mesh->AddSourceModel();
        Distant.BuildSettings=Mesh->GetSourceModel(0).BuildSettings;
        Distant.ReductionSettings.BaseLODModel=0;
        Distant.ReductionSettings.PercentTriangles=.14f;
        Distant.ScreenSize.Default=.03125f;
        Mesh->GetSourceModel(0).ScreenSize.Default=1.f;
        Mesh->SetAutoComputeLODScreenSize(false);
    }
    Mesh->SetLightMapCoordinateIndex(0);
    Mesh->CreateBodySetup();
    Mesh->GetBodySetup()->CollisionTraceFlag = Collision ? CTF_UseComplexAsSimple : CTF_UseSimpleAsComplex;
    Mesh->GetBodySetup()->InvalidatePhysicsData();
    Mesh->PostEditChange();
    Mesh->MarkPackageDirty();
    UE_LOG(LogTemp,Display,TEXT("SHORE mesh %s verts=%u triangles=%u Nanite=%d"),*Name,NV,NT,Nanite);
    return Mesh;
}

UTexture2D* UShoreWorkshop::BuildTexture(const FString& Name, const FString& File, const FString& Mode)
{
    FImage Image;
    if (!FImageUtils::LoadImage(*File,Image)) return nullptr;
    UTexture2D* Tex = Owned<UTexture2D>(TEXT("Textures"),Name);
    if (!Tex) return nullptr;
    Tex->PreEditChange(nullptr);
    const bool bHDR = Mode == TEXT("hdr");
    const bool bFoliage = Mode == TEXT("leaves");
    const bool bNormal = Mode == TEXT("normal");
    const bool bField = Mode == TEXT("field");
    const bool bCascade = Mode == TEXT("cascade");
    Tex->Source.Init(Image);
    Tex->SRGB = Mode == TEXT("color") || bFoliage;
    // Independent signed channels drive WPO and surface normals. No BC fit
    // across foam and water elevation; a coupled error makes the beach move.
    Tex->CompressionSettings = bField || bCascade ? TC_VectorDisplacementmap : bHDR ? TC_HDR_Compressed : bNormal ? TC_Normalmap : TC_BC7;
    Tex->NeverStream=bField || bCascade;
    Tex->LODGroup = bHDR ? TEXTUREGROUP_Skybox : bNormal ? TEXTUREGROUP_WorldNormalMap : TEXTUREGROUP_World;
    Tex->AddressX = TA_Wrap;
    Tex->AddressY = bHDR ? TA_Clamp : TA_Wrap;
    Tex->bDoScaleMipsForAlphaCoverage = bFoliage;
    Tex->AlphaCoverageThresholds = FVector4(0,0,0,bFoliage ? .34f : 0.f);
    Tex->MipGenSettings = bField ? TMGS_NoMipmaps : bNormal || bHDR || bCascade ? TMGS_SimpleAverage : TMGS_Sharpen2;
    Tex->VirtualTextureStreaming = false;
    Tex->PostEditChange();
    Tex->MarkPackageDirty();
    UE_LOG(LogTemp,Display,TEXT("SHORE texture %s %dx%d %s"), *Name, Image.SizeX, Image.SizeY,*Mode);
    return Tex;
}

FString UShoreWorkshop::InspectSource(UObject* Asset)
{
    if (!IsValid(Asset) || !Asset->GetPathName().StartsWith(TEXT("/Game/LeMorne/"))) return TEXT("{}");
    auto Data=MakeShared<FJsonObject>();
    Data->SetStringField(TEXT("name"),Asset->GetName());
    if (USkeletalMesh* Figure=Cast<USkeletalMesh>(Asset))
    {
        if (!InspectWorker(*Figure,*Data))return TEXT("{}");
    }
    else if (UStaticMesh* Mesh=Cast<UStaticMesh>(Asset))
    {
        if (Mesh->GetNumSourceModels()==0) return TEXT("{}");
        const auto* Initial=Mesh->GetMeshDescription(0);
        if (!Initial) return TEXT("{}");
        Data->SetNumberField(TEXT("triangles"),Initial->Triangles().Num());
        // A re-sculpt can leave all counts unchanged. Read the actual LOD0
        // source in vertex order, including all sub-centimetre shore relief.
        static_assert(sizeof(FVector3f)==12);
        TArray<FVector3f> Positions;
        Positions.Reserve(Initial->Vertices().Num());
        for (const FVertexID Vertex : Initial->Vertices().GetElementIDs())
            Positions.Add(Initial->GetVertexPosition(Vertex));
        Data->SetStringField(TEXT("position_checksum"),FMD5::HashBytes(
            reinterpret_cast<const uint8*>(Positions.GetData()),uint64(Positions.Num())*sizeof(FVector3f)));
        Data->SetBoolField(TEXT("nanite"),Mesh->GetNaniteSettings().bEnabled);
        Data->SetBoolField(TEXT("support_ray_tracing"),Mesh->bSupportRayTracing);
        if(Mesh->GetName()==TEXT("SM_Tropicbird") || Mesh->GetName()==TEXT("SM_PicPic"))
        {
            const FBox Box=Mesh->GetBoundingBox();
            TArray<TSharedPtr<FJsonValue>> Limits;
            for(const FVector& End:{Box.Min,Box.Max})
                for(int32 Axis=0;Axis<3;++Axis)Limits.Add(MakeShared<FJsonValueNumber>(End[Axis]));
            Data->SetArrayField(TEXT("flight_bounds_cm"),Limits);
        }
        if(Mesh->GetName()==TEXT("SM_Strand"))
        {
            Data->SetNumberField(TEXT("position_precision"),Mesh->GetNaniteSettings().PositionPrecision);
            Data->SetNumberField(TEXT("fallback_fraction"),Mesh->GetNaniteSettings().FallbackPercentTriangles);
        }
        if(Mesh->GetNumSourceModels()>1)
        {
            const auto* Render=Mesh->GetRenderData();
            if(!Render || Render->LODResources.Num()<2)return TEXT("{}");
            TArray<TSharedPtr<FJsonValue>> Counts;
            for(const auto& Detail:Render->LODResources)
                Counts.Add(MakeShared<FJsonValueNumber>(Detail.GetNumTriangles()));
            Data->SetArrayField(TEXT("render_triangles"),Counts);
            Data->SetNumberField(TEXT("switch_size"),Render->ScreenSize[1].Default);
        }
        // A material-driven repair can leave geometry *identical*. Read the
        // extra channel and all four colour/wind components. This importer
        // splits UV seams before creating the corners.
        const bool Registration=Mesh->GetName()==TEXT("SM_ProofGlass") || Mesh->GetName()==TEXT("SM_ProofRub");
        if (Registration || Mesh->GetName().StartsWith(TEXT("SM_Filao")))
        {
            const FStaticMeshConstAttributes Original(*Initial);
            const auto UV=Original.GetVertexInstanceUVs();
            const auto Color=Original.GetVertexInstanceColors();
            if (UV.GetNumChannels()<2) return TEXT("{}");
            TArray<FVector2f> Aux;
            TArray<FVector4f> Pigment;
            Aux.SetNumZeroed(Positions.Num()); Pigment.SetNumZeroed(Positions.Num());
            TBitArray<> Used(false,Positions.Num());
            for (const FVertexInstanceID Wedge : Initial->VertexInstances().GetElementIDs())
            {
                const int32 ID=Initial->GetVertexInstanceVertex(Wedge).GetValue();
                const auto Extra=UV.Get(Wedge,Registration?0:1);
                const auto Tint=Color[Wedge];
                if (!Used.IsValidIndex(ID) || (Used[ID] && (Aux[ID]!=Extra || Pigment[ID]!=Tint))) return TEXT("{}");
                Aux[ID]=Extra; Pigment[ID]=Tint; Used[ID]=true;
            }
            if (Used.Contains(false)) return TEXT("{}");
            Data->SetStringField(Registration?TEXT("proof_uv"):TEXT("uv_aux_checksum"),FMD5::HashBytes(
                reinterpret_cast<const uint8*>(Aux.GetData()),uint64(Aux.Num())*sizeof(FVector2f)));
            Data->SetStringField(TEXT("tint_checksum"),FMD5::HashBytes(
                reinterpret_cast<const uint8*>(Pigment.GetData()),uint64(Pigment.Num())*sizeof(FVector4f)));
        }
        Data->SetStringField(TEXT("material"),GetNameSafe(Mesh->GetMaterial(0)));
    }
    else if (UMaterial* M=Cast<UMaterial>(Asset))
    {
        Data->SetNumberField(TEXT("expressions"),M->GetExpressions().Num());
        Data->SetBoolField(TEXT("mask"),M->BlendMode==BLEND_Masked);
        Data->SetBoolField(TEXT("double"),M->TwoSided);
        if(M->GetUsageByFlag(MATUSAGE_SkeletalMesh))Data->SetBoolField(TEXT("skeletal"),true);
        Data->SetBoolField(TEXT("sun_domain"),M->MaterialDomain==MD_LightFunction);
        Data->SetBoolField(TEXT("wet_domain"),M->MaterialDomain==MD_PostProcess && M->BlendableLocation==BL_SceneColorBeforeDOF);
        Data->SetBoolField(TEXT("pre_exposed"),M->MaterialDomain==MD_PostProcess && M->bDisablePreExposureScale);
        Data->SetBoolField(TEXT("refraction_uv"),M->RefractionMethod==RM_2DOffset);
        TArray<TSharedPtr<FJsonValue>> Codes;
        for (auto& Expression : M->GetExpressions())
        {
            if (const auto* Custom=Cast<UMaterialExpressionCustom>(Expression.Get()))
                Codes.Add(MakeShared<FJsonValueString>(FMD5::HashAnsiString(*Custom->Code)));
        }
        Data->SetArrayField(TEXT("shader_digests"),Codes);
        if (M->GetName()==TEXT("M_ProofGlass"))
        {
            // A shader digest survives a broken or crossed output. Trace
            // both special pins and opacity back to the same piece of film.
            Data->SetBoolField(TEXT("silver_layer"),M->MaterialDomain==MD_Surface &&
                M->BlendMode==BLEND_Translucent && M->GetShadingModels().HasShadingModel(MSM_ThinTranslucent) &&
                M->TranslucencyPass==MTP_BeforeDOF && M->TranslucencyLightingMode==TLM_SurfacePerPixelLighting &&
                M->bOutputTranslucentVelocity);
            const auto* Alpha=M->GetExpressionInputForProperty(MP_Opacity);
            const auto* Code=Alpha?Cast<UMaterialExpressionCustom>(Alpha->Expression):nullptr;
            bool Film=false,Ports=false;
            if (Code && Alpha->OutputIndex==4 && Code->AdditionalOutputs.Num()==6)
            {
                for (const auto& In:Code->Inputs)if (In.InputName==TEXT("Silver"))
                {
                    const auto* Image=Cast<UMaterialExpressionTextureObject>(In.Input.Expression);
                    Film=Image && Image->Texture && Image->Texture->GetPathName()==TEXT("/Game/LeMorne/Textures/T_ProofSilver.T_ProofSilver");
                }
                for (const auto& Node:M->GetExpressions())
                {
                    const auto* Layer=Cast<UMaterialExpressionThinTranslucentMaterialOutput>(Node.Get());
                    if (!Layer)continue;
                    Ports=Layer->TransmittanceColor.Expression==Code && Layer->TransmittanceColor.OutputIndex==5 &&
                          Layer->SurfaceCoverage.Expression==Code && Layer->SurfaceCoverage.OutputIndex==6 &&
                          Code->AdditionalOutputs[4].OutputName==TEXT("Transmit") &&
                          Code->AdditionalOutputs[5].OutputName==TEXT("Coverage");
                }
            }
            Data->SetBoolField(TEXT("silver_ports"),Film && Ports);
        }
    }
    else if (UTexture2D* Tex=Cast<UTexture2D>(Asset))
    {
        Data->SetBoolField(TEXT("srgb"),Tex->SRGB);
        Data->SetBoolField(TEXT("exact"),Tex->CompressionSettings==TC_VectorDisplacementmap && Tex->MipGenSettings==TMGS_NoMipmaps);
        Data->SetBoolField(TEXT("resident"),Tex->NeverStream);
        Data->SetBoolField(TEXT("raw_mips"),Tex->CompressionSettings==TC_VectorDisplacementmap && Tex->MipGenSettings==TMGS_SimpleAverage);
        Data->SetNumberField(TEXT("w"),Tex->Source.GetSizeX());
        Data->SetNumberField(TEXT("h"),Tex->Source.GetSizeY());
        // Source mip, not an RHI readback of compressed runtime blocks.
        TArray64<uint8> Pixels;
        if (Tex->Source.GetFormat()==TSF_BGRA8 && Tex->Source.GetMipData(Pixels,0))
            Data->SetStringField(TEXT("pixel_checksum"),FMD5::HashBytes(Pixels.GetData(),Pixels.Num()));
    }
    FString Output;
    FJsonSerializer::Serialize(Data,TJsonWriterFactory<TCHAR,TCondensedJsonPrintPolicy<TCHAR>>::Create(&Output));
    return Output;
}

int32 UShoreWorkshop::Drain()
{
    FAssetCompilingManager::Get().FinishAllCompilation();
    return FAssetCompilingManager::Get().GetNumRemainingAssets();
}
