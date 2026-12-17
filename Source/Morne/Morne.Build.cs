using UnrealBuildTool;

public class Morne : ModuleRules
{
    public Morne(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore" });
        PrivateDependencyModuleNames.AddRange(new[] { "ImageCore", "ImageWrapper", "Json", "RHI", "RenderCore", "Renderer", "Slate", "SlateCore", "AudioMixer" });
    }
}
