#include "SurveyRelay.h"
#include "BeachWalker.h"

#if WITH_PLAYRELAY
#include "PlayRelay.h"
#include "Fieldwork.h"
#include "Downwind.h"
#include "Skiff.h"
#include "ShoreSound.h"
#include "StreamPacing.h"
#include "RenderingThread.h"
#include "RHICommandList.h"
#include <atomic>
#include "HAL/IConsoleManager.h"
#include "AssetCompilingManager.h"
#include "Dom/JsonValue.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/App.h"
#include "Engine/World.h"

namespace
{
// Slate draws -RenderOffscreen into a texture. No native Present means no
// swapchain throttle. Mark the previous view before rendering the next one;
// the CPU tick alone can look healthy even with a long queue on the GPU.
struct FSurveyFrameTail
{
    std::atomic<int32> Pending{0};
    FGPUFenceRHIRef Marks[3];

    void Mark(FRHICommandListImmediate& Commands)
    {
        int32 Busy=0;
        FGPUFenceRHIRef* Free=nullptr;
        for(auto& Fence:Marks)
        {
            if(Fence && (Fence->NumPendingWriteCommands.GetValue()!=0 || !Fence->Poll()))++Busy;
            else if(!Free)Free=&Fence;
        }
        Pending.store(Busy,std::memory_order_relaxed);
        if(!Free)return;
        if(!Free->IsValid())*Free=RHICreateGPUFence(TEXT("LemuriaFrameTail"));
        else (*Free)->Clear();
        if(Free->IsValid())Commands.WriteGPUFence(*Free);
    }
};
}

// A development adapter, never a second movement simulation. No console,
// arbitrary actor lookup, private inventory or warp through the player port.
class FSurveyRelay final : public ISurveyRelay, public PlayRelay::IWorld
{
    using FObject=PlayRelay::FObject;
    using FEvent=PlayRelay::FEvent;
    using Keys=FSurveyInput;
    ABeachWalker& W;
    uint32 Buttons=0,Edges=0,Toggle=0,Direction=0,Extra=0;
    int32 DX=0,DY=0;
    double Until=0,ToYaw=0,ToPitch=0;
    bool Turning=false;
    FString Goal;
    FString ApproachGoal,FaceGoal;
    FEvent Receipt;
    double LastPacket=0;
    double WakeUntil=0;
    float LimitFPS=0;
    Lemuria::FStreamPacing Pace;
    IConsoleVariable* Scale=nullptr;
    IConsoleVariable* FrameLimit=nullptr;
    TSharedPtr<FSurveyFrameTail,ESPMode::ThreadSafe> Tail;
    double LastDrain=-10.;
    bool Approaching=false,CameraGoal=false,StreamAudio=false;
    TArray<int16> Stereo;
    PlayRelay::FSession Session;

    void Set(uint32 Mask,uint32 State)
    {
        Edges|=State&Mask&~Buttons;
        Buttons=(Buttons&~Mask)|(State&Mask);
    }
public:
    explicit FSurveyRelay(ABeachWalker& Walker) : W(Walker), Session(TEXT("LEMURIA"),*this,60) {}
    bool Open(const FString& Ticket)
    {
        WakeUntil=FPlatformTime::Seconds()+5.;
        if(W.StreamMix)FrameLimit=IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS"));
        if(FrameLimit)LimitFPS=FrameLimit->GetFloat();
        if(W.StreamMix && FParse::Param(FCommandLine::Get(),TEXT("LemuriaBudget")))
        {
            Scale=IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"));
            if(Scale)Pace=Lemuria::FStreamPacing(FMath::RoundToInt(Scale->GetFloat()));
            if(FrameLimit && LimitFPS>10.f && FApp::CanEverRender() &&
                FParse::Param(FCommandLine::Get(),TEXT("RenderOffscreen")))
                Tail=MakeShared<FSurveyFrameTail,ESPMode::ThreadSafe>();
        }
        PlayRelay::FMechanic Controls{TEXT("fieldwork"),3,{
            {TEXT("walk"),TEXT("Walk for up to 2.5 seconds. Cancel to stop."),true,TEXT("choice"),
                {TEXT("forward"),TEXT("back"),TEXT("left"),TEXT("right")},TEXT("completed")},
            // Precision bearings are a direct act, not arbitrary entity IDs.
            {TEXT("look"),TEXT("Face sea, hill, feet, level, left or right; or yaw:pitch in degrees."),true},
            {TEXT("face"),TEXT("Turn to a named bearing. Wait for the turn before continuing."),true,TEXT("choice"),
                {TEXT("sea"),TEXT("hill"),TEXT("feet"),TEXT("level"),TEXT("left"),TEXT("right")},TEXT("faced")},
            {TEXT("crouch"),TEXT("Toggle crouch"),false},
            {TEXT("guide"),TEXT("Start or stop the beach walk"),false},
            {TEXT("approach"),TEXT("Walk towards an exposed field camera"),true,TEXT("entity"),{},TEXT("completed")},
            {TEXT("interact"),TEXT("Look through a visible camera within reach. Use the shutter separately."),true,TEXT("entity")},
            {TEXT("follow"),TEXT("Follow inland or shore. By the boat: boat to wade, case, wheel, bottle or rail on deck; pass, reef or shore at the helm. With both photos and the case, inland continues from the cut. In the water inland follows one leg; shore returns to the rail. Manual steering cancels."),true,TEXT("choice"),
                {TEXT("inland"),TEXT("shore"),TEXT("boat"),TEXT("case"),TEXT("wheel"),TEXT("bottle"),TEXT("rail"),TEXT("pass"),TEXT("reef")},TEXT("completed")},
            {TEXT("use"),TEXT("Turn a page, operate a camera, clip to a line or fit the wing. Move forward to climb or launch. Steer with left/right and follow shore to resume flight assistance. Also operate the case, gear, rails, helm or a pull you face within reach."),false},
            {TEXT("read"),TEXT("Open or fold the packet, leave a camera, or approach the bottle on deck."),false},
            {TEXT("signal"),TEXT("With the book open, unfold the field set. Answer Noemie's current message or close without sending. Wait for signal_ready."),true,TEXT("choice"),
                {TEXT("open"),TEXT("first"),TEXT("second"),TEXT("close")}},
            {TEXT("dive"),TEXT("When swimming, kick down for two seconds. Without a cylinder you float back up."),false,TEXT("none"),{},TEXT("stroke_ended")},
            {TEXT("rise"),TEXT("When swimming, kick towards the surface for up to four seconds."),false,TEXT("none"),{},TEXT("stroke_ended")},
            {TEXT("gauge"),TEXT("With the kit in the water, lift the depth and air dial for two seconds."),false,TEXT("none"),{},TEXT("stroke_ended")},
            {TEXT("lamp"),TEXT("With the kit in the water, draw or put away the torch."),false},
            {TEXT("light"),TEXT("Toggle dynamic GI"),false},
            {TEXT("return"),TEXT("Return to the first beach position"),false}
        },[](IWorld& World,const FString& Name,const FString& Target){return World.Act(Name,Target);}};
        StreamAudio=W.StreamMix && FParse::Param(FCommandLine::Get(),TEXT("PlayRelayAudio"));
        return Session.Register(MoveTemp(Controls)) && Session.Connect(Ticket,W.StreamMix);
    }
    virtual FObject Observe() const override
    {
        const FVector Loc=W.GetActorLocation();
        auto Out=MakeShared<FJsonObject>();
        auto Body=MakeShared<FJsonObject>();
        Body->SetNumberField(TEXT("x"),Loc.X);
        Body->SetNumberField(TEXT("y"),Loc.Y);
        Body->SetNumberField(TEXT("z"),Loc.Z);
        Out->SetObjectField(TEXT("self"),Body);
        Out->SetArrayField(TEXT("entities"),TArray<TSharedPtr<FJsonValue>>());
        Out->SetNumberField(TEXT("yaw"),FRotator::NormalizeAxis(W.Aim.Yaw));
        Out->SetNumberField(TEXT("pitch"),W.Aim.Pitch);
        Out->SetNumberField(TEXT("eye_height"),W.Height);
        Out->SetNumberField(TEXT("steps"),W.Steps);
        Out->SetNumberField(TEXT("sun"),W.DayAngle);
        Out->SetBoolField(TEXT("gi"),!W.CompareDirect);
        Out->SetBoolField(TEXT("tour"),W.Touring);
        Out->SetStringField(TEXT("goal"),Turning && !FaceGoal.IsEmpty()?FaceGoal:Goal);
        int32 Pending=0;
#if WITH_EDITOR
        Pending=FAssetCompilingManager::Get().GetNumRemainingAssets();
#endif
        Out->SetNumberField(TEXT("pending"),Pending);
        if(Scale)Out->SetNumberField(TEXT("scene_percent"),Scale->GetFloat());
        Out->SetBoolField(TEXT("rendering"),FApp::CanEverRender());
        auto UI=MakeShared<FJsonObject>();
        UI->SetBoolField(TEXT("menu"),false);
        Out->SetObjectField(TEXT("ui"),UI);
        Out->SetStringField(TEXT("objective"),TEXT("West shore"));
        if(W.Field)W.Field->Describe(Out.Get());
        return Out;
    }
    virtual FEvent Act(const FString& Name,const FString& Target) override
    {
        WakeUntil=FPlatformTime::Seconds()+8.;
        if(Name==TEXT("lamp") || Name==TEXT("gauge") || Name==TEXT("dive") || Name==TEXT("rise"))
        {
            if(!W.Launch || !W.Launch->Swimming())return FEvent::Refuse(TEXT("not_swimming"));
            if(W.Launch->HandsFull())return FEvent::Refuse(TEXT("under_load"));
            if((Name==TEXT("lamp") || Name==TEXT("gauge")) && !W.Launch->HasTools())return FEvent::Refuse(TEXT("no_kit"));
            if(Name==TEXT("lamp"))
            {
                if(!W.Launch->ToggleTorch())return FEvent::Refuse(TEXT("no_kit"));
                return {TEXT("applied"),Name,{},{}};
            }
            if(Direction)return FEvent::Refuse(TEXT("busy"));
            Toggle&=~Keys::Low;
            Direction=Name==TEXT("dive")?Keys::Low:Name==TEXT("rise")?Keys::Secondary:Keys::Focus;
            Until=FPlatformTime::Seconds()+(Name==TEXT("rise")?4.:2.);
            Goal=Name;
            return {TEXT("started"),Name,{},{}};
        }
        if(W.Field && Name==TEXT("read"))
        {
            if(W.Launch && (W.Launch->Swimming() || W.Launch->Running()))return FEvent::Refuse(TEXT("under_load"));
            W.Field->Read();return {TEXT("applied"),Name,{},{}};
        }
        if(W.Field && Name==TEXT("signal"))
        {
            const FString Reason=W.Field->Signal(Target);
            if(!Reason.IsEmpty())return FEvent::Refuse(Reason);
            return {TEXT("applied"),Target,{},{}};
        }
        if(W.Field && (Name==TEXT("use") || Name==TEXT("interact")))
        {
            if(Name==TEXT("interact") && !W.Field->CanUseCamera(Target))return FEvent::Refuse(TEXT("out_of_reach"),Target);
            const FString Reason=W.Field->Use();
            if(!Reason.IsEmpty())return FEvent::Refuse(Reason);
            return {TEXT("applied"),Target.IsEmpty()?Name:Target,{},{}};
        }
        if(W.Field && (Name==TEXT("approach") || Name==TEXT("follow")))
        {
            const FString Reason=Name==TEXT("follow")?W.Field->Follow(Target):W.Field->Approach(Target);
            if(!Reason.IsEmpty())return FEvent::Refuse(Reason,Target);
            CameraGoal=Name==TEXT("approach");Approaching=true;ApproachGoal=Target;
            Turning=false;Direction=0;Goal.Reset();return {TEXT("started"),Target,{},{}};
        }
        if(Name==TEXT("walk"))
        {
            uint32 D=0;
            if(Target==TEXT("forward")) D=Keys::Forward;
            else if(Target==TEXT("back")) D=Keys::Back;
            else if(Target==TEXT("left")) D=Keys::West;
            else if(Target==TEXT("right")) D=Keys::East;
            else return FEvent::Refuse(TEXT("invalid_target"));
            Direction=D; Until=FPlatformTime::Seconds()+2.5;
            Goal=Target;
            return {TEXT("started"),Target,{},{}};
        }
        if(Name==TEXT("look") || Name==TEXT("face"))
        {
            double Y=W.Aim.Yaw,P=-6;
            if(Target==TEXT("feet")) P=-84;
            else if(Target==TEXT("left")) Y-=90;
            else if(Target==TEXT("right")) Y+=90;
            else if(Target==TEXT("sea")) Y=-90;
            else if(Target==TEXT("hill")){Y=90;P=12;}
            else if(Target!=TEXT("level"))
            {
                FString A,B;
                if(!Target.Split(TEXT(":"),&A,&B) || !A.IsNumeric() || !B.IsNumeric()) return FEvent::Refuse(TEXT("invalid_target"));
                Y=FCString::Atod(*A);P=FCString::Atod(*B);
                if(!FMath::IsFinite(Y) || !FMath::IsFinite(P) || FMath::Abs(Y)>360 || P>86 || P< -89) return FEvent::Refuse(TEXT("invalid_target"));
            }
            FaceGoal=Name==TEXT("face")?Target:FString();
            ToYaw=Y;ToPitch=P; Turning=true;
            return {TEXT("started"),Target,{},{}};
        }
        if(Name==TEXT("crouch"))
        {
            if(W.Launch && W.Launch->Swimming())return FEvent::Refuse(TEXT("under_load"));
            Toggle^=Keys::Low;
        }
        else if(Name==TEXT("light")) Edges|=Keys::Bounce;
        else if(Name==TEXT("guide")) {Clear();Edges|=Keys::Guide;}
        else if(Name==TEXT("return")) {Clear();Edges|=Keys::Home;}
        else return FEvent::Refuse(TEXT("unsupported"));
        return {TEXT("applied"),Name,{},{}};
    }
    void Clear()
    {
        if(W.Field) W.Field->StopSteering();
        Approaching=false;
        Buttons=Edges=Direction=Toggle=Extra=0; DX=DY=0; Turning=false; Goal.Reset();FaceGoal.Reset();Receipt={};
    }
    virtual void Cancel() override
    {
        Clear();W.Touring=false;WakeUntil=0.;
        if(W.Sail)W.Sail->Suspend();
        if(W.Launch)W.Launch->Suspend();
    }
    virtual FEvent Step(uint8 Input) override
    {
        Set(0x7fffff,uint32(Input)|Extra);
        FEvent Result=MoveTemp(Receipt);Receipt={};return Result;
    }
    virtual bool SupportsFirstPerson() const override {return true;}
    virtual void HumanInput(const PlayRelay::FHumanInput& Input) override
    {
        static_assert(Keys::FromAux(PlayRelay::Crouch)==Keys::Low && Keys::FromAux(PlayRelay::Jump)==Keys::Secondary &&
            Keys::FromAux(PlayRelay::Sprint)==Keys::Brisk && Keys::FromAux(PlayRelay::Primary)==Keys::Use &&
            Keys::FromAux(PlayRelay::Secondary)==Keys::Focus);
        Extra=Keys::FromAux(Input.Aux);
        DX=FMath::Clamp(DX+Input.DX,-4096,4096);DY=FMath::Clamp(DY-Input.DY,-4096,4096);
        WakeUntil=FPlatformTime::Seconds()+1.;
    }
    virtual void AfterMix() override
    {
        // One sample clock regardless of controller steps, idle cap and
        // number of listeners. Never replay a stale block after a stall.
        if(!StreamAudio || !Session.IsConnected())return;
        const double Now=FPlatformTime::Seconds();
        // A 130 ms frame is only 5 ms too late for the reader. Supply
        // its whole fresh interval, not another 50 ms startup packet.
        if(LastPacket<=0. || Now-LastPacket>.25)LastPacket=Now-.05;
        else if(Now-LastPacket>.125)LastPacket=Now-.125;
        const int32 Count=FMath::FloorToInt((Now-LastPacket)*48000.);
        if(Count<1)return;
        // Paint appends, so the recorder can also assemble a take. The
        // streaming path must submit only the new samples on each draw.
        Stereo.Reset();W.Sound->Paint(Count,Stereo);LastPacket+=double(Count)/48000.;
        Session.SubmitAudio(Stereo,48000);
    }
    virtual FSurveyInput Read(float Dt,APlayerController& PC) override
    {
        float X=0,Y=0; PC.GetInputMouseDelta(X,Y);
        bool Native=FMath::Abs(X)+FMath::Abs(Y)>.01f || FMath::Abs(PC.GetInputAnalogKeyState(EKeys::Gamepad_LeftY))>.1f;
        for (const FKey& K:{EKeys::W,EKeys::S,EKeys::A,EKeys::D,EKeys::LeftControl,EKeys::C,EKeys::E,EKeys::N,EKeys::J,EKeys::Q,EKeys::SpaceBar,EKeys::F7,EKeys::LeftMouseButton,EKeys::RightMouseButton,EKeys::Up,EKeys::Down,EKeys::Left,EKeys::Right})
            Native|=PC.IsInputKeyDown(K);
        Session.Tick(Dt,0,PC.WasInputKeyJustPressed(EKeys::F8),Native);
        FSurveyInput Result;
        if(!Session.IsConnected()) return Result;
        if(Approaching && W.Field && W.Field->Route().IsEmpty())
        {
            Approaching=false;
            if(CameraGoal && !W.Field->CanUseCamera(ApproachGoal))Receipt=FEvent::Refuse(TEXT("target_lost"),ApproachGoal);
            else Receipt={TEXT("completed"),ApproachGoal,{},{}};
        }
        // The last strap closes after the normal idle window. Finish this
        // transfer without needing another input; handoff clears WakeUntil
        // and suspends the loaded hands until control returns.
        Result.Awake=Native || W.Touring || Direction || Turning || Approaching || FPlatformTime::Seconds()<WakeUntil ||
                     (WakeUntil>0. && W.Launch && W.Launch->Fitting());
        if(Scale)
        {
            const int32 Target=Pace.Sample(FPlatformTime::Seconds(),Result.Awake);
            if(!FMath::IsNearlyEqual(float(Target),Scale->GetFloat()))
                Scale->Set(float(Target),ECVF_SetByConsole);
        }
        if(FrameLimit)
        {
            float Ceiling=LimitFPS;
            if(Tail)
            {
                // The render command owns only its markers, not this pawn,
                // the viewer or the adapter. A full ring skips the marker.
                const int32 Pending=Tail->Pending.load(std::memory_order_relaxed);
                ENQUEUE_RENDER_COMMAND(LemuriaFrameTail)([State=Tail](FRHICommandListImmediate& Commands)
                {
                    State->Mark(Commands);
                });
                const double Now=FPlatformTime::Seconds();
                Ceiling=Pace.Budget(Now,Pending,FMath::FloorToInt(LimitFPS));
                if(Pending>=2 && Now-LastDrain>=10.)
                {
                    LastDrain=Now;
                    UE_LOG(LogTemp,Display,TEXT("LEMURIA offscreen drain: %d pending markers, cap %.0f"),Pending,Ceiling);
                }
            }
            if(!Result.Awake && (Ceiling<=0.f || Ceiling>10.f))Ceiling=10.f;
            if(!FMath::IsNearlyEqual(FrameLimit->GetFloat(),Ceiling))FrameLimit->Set(Ceiling,ECVF_SetByConsole);
        }
        const bool WaterStroke=Direction==Keys::Low || Direction==Keys::Secondary || Direction==Keys::Focus;
        if(W.Launch && W.Launch->Swimming())Toggle&=~Keys::Low;
        if(Direction && (FPlatformTime::Seconds()>=Until || (WaterStroke && (!W.Launch || !W.Launch->Swimming()))))
        {
            Direction=0;Receipt={WaterStroke?TEXT("stroke_ended"):TEXT("completed"),Goal,{},{}};Goal.Reset();
        }
        // An entire Shift + J tap can fit between two render frames.
        Result.Held=Buttons|Direction|Toggle|Edges;
        Result.Pressed=Edges;Edges=0;
        const float Zoom=W.Field ? W.Field->ZoomScale():1.f;
        Result.X=DX*Zoom; Result.Y=DY*Zoom; DX=DY=0;
        if(Turning)
        {
            const double A=FMath::FindDeltaAngleDegrees(W.Aim.Yaw,ToYaw),B=ToPitch-W.Aim.Pitch;
            const double Limit=Dt*104.;
            Result.X+=FMath::Clamp(A,-Limit,Limit)/.105;
            Result.Y+=FMath::Clamp(B,-Limit,Limit)/.102;
            if(FMath::Max(FMath::Abs(A),FMath::Abs(B))<Limit)
            {
                Turning=false;
                if(FaceGoal.IsEmpty())Receipt={TEXT("completed"),TEXT("look"),{},{}};
                else Receipt={TEXT("faced"),FaceGoal,{},{}};
            }
        }
        return Result;
    }
};
#endif

TSharedPtr<ISurveyRelay> ISurveyRelay::Open(ABeachWalker& Walker)
{
#if WITH_PLAYRELAY
    FString Ticket;
    if(Walker.GetWorld()->WorldType==EWorldType::Game && !FParse::Param(FCommandLine::Get(),TEXT("PlayRelayAuto")) &&
        FParse::Value(FCommandLine::Get(),TEXT("PlayRelay="),Ticket))
    {
        auto Driver=MakeShared<FSurveyRelay>(Walker);
        if(Driver->Open(Ticket)) return Driver;
        UE_LOG(LogTemp,Error,TEXT("LEMURIA PlayRelay connection refused"));
    }
#endif
    return nullptr;
}
