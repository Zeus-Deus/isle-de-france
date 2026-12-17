using UnrealBuildTool;

public class MorneEditorTarget : TargetRules
{
    public MorneEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.V8;
        IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
        ExtraModuleNames.Add("Morne");
        ExtraModuleNames.Add("MorneWorkshop");
    }
}
