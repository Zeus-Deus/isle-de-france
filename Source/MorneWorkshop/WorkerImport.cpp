#include "WorkerImport.h"
#include "ShoreWorkshop.h"
#include "Animation/Skeleton.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "BoneWeights.h"
#include "Dom/JsonObject.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInterface.h"
#include "MeshDescriptionBuilder.h"
#include "Misc/FileHelper.h"
#include "Misc/SecureHash.h"
#include "ReferenceSkeleton.h"
#include "Rendering/SkeletalMeshModel.h"
#include "SkeletalMeshAttributes.h"
#include "StaticToSkeletalMeshConverter.h"

namespace
{
    // WRK1 is an editor interchange, not a second runtime asset format.
    struct FJointRecord
    {
        ANSICHAR Label[32];
        int32 Parent;
        FVector3f Pivot;
    };
    struct FPatternPoint
    {
        FVector3f Position,Normal;
        FVector2f Texture;
        FVector3f Dye;
        float Rough;
        uint32 Surface;
        uint8 Joint[4],Weight[4];
    };
    static_assert(sizeof(FJointRecord)==48 && sizeof(FPatternPoint)==60);

    bool Unit(float X){return X>=0.f && X<=1.f;}
    bool ValidPoint(const FPatternPoint& V,uint32 Bones)
    {
        if(V.Position.ContainsNaN() || V.Position.SizeSquared()>10.f || V.Normal.ContainsNaN() ||
           FMath::Abs(V.Normal.SizeSquared()-1.f)>.001f || !Unit(V.Texture.X) || !Unit(V.Texture.Y) ||
           !Unit(V.Dye.X) || !Unit(V.Dye.Y) || !Unit(V.Dye.Z) || !Unit(V.Rough) || V.Surface>7)return false;
        int32 Sum=0;
        for(int32 I=0;I<4;++I)
        {
            if(V.Joint[I]>=Bones || (I && V.Weight[I]>V.Weight[I-1]))return false;
            for(int32 J=0;J<I;++J)if(V.Weight[I] && V.Joint[I]==V.Joint[J])return false;
            Sum+=V.Weight[I];
        }
        return Sum==255;
    }

    bool BindBones(FSkeletalMeshAttributes& Attributes,FReferenceSkeleton& Ref,const FJointRecord* Joint,int32 Count)
    {
        FReferenceSkeletonModifier Modifier(Ref,nullptr);
        TSet<FName> Bound;
        Attributes.ReserveNewBones(Count);
        for(int32 I=0;I<Count;++I)
        {
            const FJointRecord& B=Joint[I];
            if(!B.Label[0] || B.Label[31] || B.Pivot.ContainsNaN() || B.Pivot.SizeSquared()>9.f ||
               (I==0 ? B.Parent!=-1 : B.Parent<0 || B.Parent>=I))return false;
            const FString Label(ANSI_TO_TCHAR(B.Label));
            for(auto Ch:Label)if(!FChar::IsAlnum(Ch) && Ch!='_')return false;
            const FName Key(*Label);
            if(Key.IsNone() || Bound.Contains(Key) || (!I && (Label!=TEXT("Root") || !B.Pivot.IsZero())))return false;
            Bound.Add(Key);
            const FVector Pivot=FVector(B.Pivot)*100.;
            const FVector Parent=I ? FVector(Joint[B.Parent].Pivot)*100. : FVector::ZeroVector;
            const FTransform Local(Pivot-Parent);
            Modifier.Add(FMeshBoneInfo(Key,Label,B.Parent),Local);
            const FBoneID ID=Attributes.CreateBone();
            Attributes.GetBoneNames().Set(ID,Key);
            Attributes.GetBoneParentIndices().Set(ID,B.Parent);
            Attributes.GetBonePoses().Set(ID,Local);
        }
        return true;
    }

    template<class T> T* NewFigure(const FString& Path,const FString& Name)
    {
        auto* Package=CreatePackage(*(Path+Name));
        Package->FullyLoad();
        if(FindObject<UObject>(Package,*Name))return nullptr;
        return NewObject<T>(Package,*Name,RF_Public|RF_Standalone|RF_Transactional);
    }
    template<class T> FString Digest(const TArray<T>& Items)
    {
        return FMD5::HashBytes(reinterpret_cast<const uint8*>(Items.GetData()),uint64(Items.Num())*sizeof(T));
    }
}

USkeletalMesh* UShoreWorkshop::BuildWorker(const FString& Name,const FString& File,UMaterialInterface* Material)
{
    if(!Material || !Material->GetUsageByFlag(MATUSAGE_SkeletalMesh) || !Name.StartsWith(TEXT("SK_")) ||
        Name.Len()<=3 || Name.Len()>48)return nullptr;
    for(auto Letter:Name)if(!FChar::IsAlnum(Letter) && Letter!='_')return nullptr;
    const FString Root=TEXT("/Game/LeMorne/Figures/"),RigName=TEXT("Rig_")+Name.Mid(3);
    if(FPackageName::DoesPackageExist(Root+Name) || FPackageName::DoesPackageExist(Root+RigName))return nullptr;
    TArray<uint8> Bytes;
    if(!FFileHelper::LoadFileToArray(Bytes,*File) || Bytes.Num()<16 || FMemory::Memcmp(Bytes.GetData(),"WRK1",4))return nullptr;
    const uint32* Header=reinterpret_cast<const uint32*>(Bytes.GetData());
    const uint32 NV=Header[1],NT=Header[2],NB=Header[3];
    if(NV==0 || NV>200000 || NT==0 || NT>400000 || NB<2 || NB>255 ||
       Bytes.Num()!=16+int64(NB)*48+int64(NV)*60+int64(NT)*12)return nullptr;
    const auto* Joints=reinterpret_cast<const FJointRecord*>(Bytes.GetData()+16);
    const auto* Verts=reinterpret_cast<const FPatternPoint*>(Joints+NB);
    const auto* Tri=reinterpret_cast<const uint32*>(Verts+NV);
    for(uint32 I=0;I<NV;++I)if(!ValidPoint(Verts[I],NB))return nullptr;
    for(uint32 I=0;I<NT*3;I+=3)
    {
        const uint32 A=Tri[I],B=Tri[I+1],C=Tri[I+2];
        if(A>=NV || B>=NV || C>=NV || A==B || A==C || B==C ||
           Verts[A].Surface!=Verts[B].Surface || Verts[A].Surface!=Verts[C].Surface)return nullptr;
    }
    FMeshDescription Description;
    FSkeletalMeshAttributes Attributes(Description);
    Attributes.Register();
    FReferenceSkeleton Ref;
    if(!BindBones(Attributes,Ref,Joints,int32(NB)))return nullptr;
    FMeshDescriptionBuilder Builder;
    Builder.SetMeshDescription(&Description);
    Builder.SetNumUVLayers(2);
    Builder.ReserveNewVertices(NV);
    Description.ReserveNewVertexInstances(NT*3);
    Description.ReserveNewTriangles(NT);
    Description.ReserveNewPolygons(NT);
    const FName Slot(TEXT("Workwear"));
    const FPolygonGroupID Group=Builder.AppendPolygonGroup(Slot);
    Builder.SuspendMeshDescriptionIndexing();
    auto Skin=Attributes.GetVertexSkinWeights();
    for(uint32 I=0;I<NV;++I)
    {
        const auto& V=Verts[I];
        const FVertexID ID=Builder.AppendVertex(FVector(V.Position)*100.);
        TArray<UE::AnimationCore::FBoneWeight,TInlineAllocator<4>> Influences;
        for(int32 J=0;J<4 && V.Weight[J];++J)Influences.Emplace(V.Joint[J],V.Weight[J]);
        // Already decreasing, unique and normalised in the packet. Raw keeps
        // equal-weight finger seams in their original deterministic order.
        Skin.SetRaw(ID,Influences);
    }
    for(uint32 I=0;I<NT;++I)
    {
        FVertexInstanceID Corners[3];
        for(uint32 J=0;J<3;++J)
        {
            const uint32 K=Tri[3*I+J];
            const auto& V=Verts[K];
            const FVertexInstanceID ID=Builder.AppendInstance(FVertexID(int32(K)));
            Attributes.GetVertexInstanceNormals().Set(ID,V.Normal);
            Builder.SetInstanceUV(ID,FVector2D(V.Texture),0);
            Builder.SetInstanceUV(ID,FVector2D(V.Rough,V.Surface),1);
            Builder.SetInstanceColor(ID,FVector4f(V.Dye,1.f));
            Corners[J]=ID;
        }
        Builder.AppendTriangle(Corners[0],Corners[2],Corners[1],Group);
    }
    Builder.ResumeMeshDescriptionIndexing();
    USkeletalMesh* Mesh=NewFigure<USkeletalMesh>(Root,Name);
    if(!Mesh)return nullptr;
    Mesh->SetHasVertexColors(true);
    Mesh->SetVertexColorGuid(FGuid::NewGuid());
    TArray<const FMeshDescription*> Models{&Description};
    TArray<FSkeletalMaterial> Materials{FSkeletalMaterial(Material,Slot,Slot)};
    FStaticToSkeletalMeshConverter::FInitializationParams Settings;
    Settings.Materials=Materials;
    Settings.bRecomputeTangents=true;
    Settings.bRecomputeNormals=false;
    if(!FStaticToSkeletalMeshConverter::InitializeSkeletalMeshFromMeshDescriptions(Mesh,Models,Ref,Settings))return nullptr;
    USkeleton* Rig=NewFigure<USkeleton>(Root,RigName);
    if(!Rig || !Rig->MergeAllBonesToBoneTree(Mesh,false))return nullptr;
    Mesh->SetSkeleton(Rig);
    Mesh->GetLODInfo(0)->BuildSettings.bUseFullPrecisionUVs=true;
    Mesh->GetLODInfo(0)->BuildSettings.bUseHighPrecisionTangentBasis=true;
    Rig->PostEditChange();Mesh->PostEditChange();
    FAssetRegistryModule::AssetCreated(Rig);FAssetRegistryModule::AssetCreated(Mesh);
    Rig->MarkPackageDirty();Mesh->MarkPackageDirty();
    return Mesh;
}

bool InspectWorker(USkeletalMesh& Mesh,FJsonObject& Report)
{
    const auto* Model=Mesh.GetImportedModel();
    const auto* Rig=Mesh.GetSkeleton();
    if(!Rig || !Model || Model->LODModels.Num()!=1 || Mesh.GetMaterials().Num()!=1)return false;
    const FMeshDescription* Source=Mesh.GetMeshDescription(0);
    if(!Source)return false;
    const FSkeletalMeshConstAttributes Original(*Source);
    const auto Skin=Original.GetVertexSkinWeights();
    const auto UV=Original.GetVertexInstanceUVs();
    const auto Color=Original.GetVertexInstanceColors();
    const auto Normal=Original.GetVertexInstanceNormals();
    const auto& Ref=Mesh.GetRefSkeleton();
    const auto& Skeleton=Rig->GetReferenceSkeleton();
    if(!Skin.IsValid() || UV.GetNumChannels()!=2 || Ref.GetRawBoneNum()!=Skeleton.GetRawBoneNum() ||
       Ref.GetRawBoneNum()!=Original.GetNumBones() || Ref.GetRawBoneNum()>255)return false;
    TArray<FJointRecord> Bones;
    TArray<FVector> Pivots;
    for(int32 I=0;I<Ref.GetRawBoneNum();++I)
    {
        const auto& B=Ref.GetRawRefBoneInfo()[I];
        const auto& Pose=Ref.GetRawRefBonePose()[I];
        if(B.Name!=Skeleton.GetRawRefBoneInfo()[I].Name || B.ParentIndex!=Skeleton.GetRawRefBoneInfo()[I].ParentIndex ||
           !Pose.Equals(Skeleton.GetRawRefBonePose()[I]) || !Pose.GetRotation().IsIdentity() ||
           !Pose.GetScale3D().Equals(FVector::OneVector))return false;
        const FVector Global=Pose.GetTranslation()+(I ? Pivots[B.ParentIndex] : FVector::ZeroVector);
        Pivots.Add(Global);
        FJointRecord Joint{};
        FCStringAnsi::Strncpy(Joint.Label,TCHAR_TO_ANSI(*B.Name.ToString()),32);
        Joint.Parent=B.ParentIndex;Joint.Pivot=FVector3f(Global*.01);
        Bones.Add(Joint);
    }
    TArray<FPatternPoint> Pattern;
    Pattern.SetNumZeroed(Source->Vertices().Num());
    for(const FVertexID V:Source->Vertices().GetElementIDs())
    {
        const int32 I=V.GetValue();
        if(!Pattern.IsValidIndex(I))return false;
        auto& P=Pattern[I];
        P.Position=Source->GetVertexPosition(V);
        int32 J=0;
        for(const auto Weight:Skin.Get(V))
        {
            if(J>=4 || Weight.GetBoneIndex()>=Ref.GetRawBoneNum() || Weight.GetRawWeight()%257)return false;
            P.Joint[J]=uint8(Weight.GetBoneIndex());P.Weight[J]=uint8(Weight.GetRawWeight()/257);++J;
        }
    }
    TBitArray<> Used(false,Pattern.Num());
    for(const FVertexInstanceID Wedge:Source->VertexInstances().GetElementIDs())
    {
        const int32 I=Source->GetVertexInstanceVertex(Wedge).GetValue();
        if(!Pattern.IsValidIndex(I))return false;
        auto& V=Pattern[I];
        const auto Extra=UV.Get(Wedge,1);
        const auto Dye=Color[Wedge];
        const FVector3f Pigment(Dye.X,Dye.Y,Dye.Z);
        if(Dye.W!=1.f || Extra.Y<0.f || Extra.Y>7.f || Extra.Y!=FMath::FloorToFloat(Extra.Y))return false;
        if(Used[I] && (V.Normal!=Normal[Wedge] || V.Texture!=UV.Get(Wedge,0) || V.Rough!=Extra.X ||
                      V.Surface!=uint32(Extra.Y) || V.Dye!=Pigment))return false;
        V.Normal=Normal[Wedge];V.Texture=UV.Get(Wedge,0);V.Dye=Pigment;
        V.Rough=Extra.X;V.Surface=uint32(Extra.Y);Used[I]=true;
    }
    if(Used.Contains(false))return false;
    TArray<uint32> Faces;
    for(const FTriangleID ID:Source->Triangles().GetElementIDs())
    {
        const auto T=Source->GetTriangleVertices(ID);
        Faces.Add(T[0].GetValue());Faces.Add(T[2].GetValue());Faces.Add(T[1].GetValue());
    }
    const auto& Built=Model->LODModels[0];
    if(Built.Sections.Num()!=1 || Built.Sections[0].MaterialIndex!=0)return false;
    Report.SetStringField(TEXT("material"),GetNameSafe(Mesh.GetMaterials()[0].MaterialInterface.Get()));
    Report.SetStringField(TEXT("rig"),Rig->GetName());
    Report.SetNumberField(TEXT("bones"),Bones.Num());
    Report.SetNumberField(TEXT("vertices"),Pattern.Num());
    Report.SetNumberField(TEXT("triangles"),Faces.Num()/3);
    Report.SetNumberField(TEXT("built_triangles"),Built.Sections[0].NumTriangles);
    Report.SetNumberField(TEXT("built_uvs"),Built.NumTexCoords);
    Report.SetNumberField(TEXT("built_bones"),Built.Sections[0].BoneMap.Num());
    Report.SetBoolField(TEXT("dye"),Mesh.GetHasVertexColors());
    Report.SetStringField(TEXT("joints_checksum"),Digest(Bones));
    Report.SetStringField(TEXT("pattern_checksum"),Digest(Pattern));
    Report.SetStringField(TEXT("faces_checksum"),Digest(Faces));
    return true;
}
