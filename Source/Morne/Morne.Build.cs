using UnrealBuildTool;

public class Morne : ModuleRules
{
    public Morne(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        // A clean checkout would merge these files and an edited one would not.
        // Compile them one by one in both, so names can only clash for everyone.
        bUseUnity = false;
        bool Relay = Target.Configuration != UnrealTargetConfiguration.Shipping &&
                     Target.Configuration != UnrealTargetConfiguration.Test &&
                     (Target.Platform == UnrealTargetPlatform.Linux || Target.Platform == UnrealTargetPlatform.Win64 || Target.Platform == UnrealTargetPlatform.Mac) &&
                     System.IO.File.Exists(System.IO.Path.Combine(ModuleDirectory, "../../Plugins/PlayRelay/PlayRelay.uplugin"));
        PrivateDefinitions.Add("WITH_PLAYRELAY=" + (Relay ? "1" : "0"));
        if (Relay) PrivateDependencyModuleNames.Add("PlayRelay");
        PublicDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine", "InputCore" });
        PrivateDependencyModuleNames.AddRange(new[] { "ImageCore", "ImageWrapper", "Json", "RHI", "RenderCore", "Renderer", "Slate", "SlateCore", "AudioMixer" });
    }
}
