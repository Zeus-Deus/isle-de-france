using UnrealBuildTool;

public class MorneWorkshop : ModuleRules
{
    public MorneWorkshop(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        bUseUnity = false;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "Morne" });
        PrivateDependencyModuleNames.AddRange(new[] { "AnimationCore", "SkeletalMeshDescription", "SkeletalMeshUtilitiesCommon" });
        PrivateDependencyModuleNames.AddRange(new[] { "UnrealEd", "AssetRegistry", "Json", "ImageCore", "MeshDescription", "MeshConversion", "StaticMeshDescription", "PhysicsCore", "RenderCore", "RHI", "MaterialEditor", "Projects" });
    }
}
