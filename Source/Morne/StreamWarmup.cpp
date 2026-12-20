#include "BeachWalker.h"
#include "Fieldwork.h"
#include "Spur.h"
#include "Downwind.h"
#include "Skiff.h"
#include "AssetCompilingManager.h"
#include "ContentStreaming.h"
#include "HAL/IConsoleManager.h"
#include "RenderingThread.h"
#if WITH_EDITOR
#include "IAssetCompilingManager.h"
#endif

// A cold camera can make a new material permutation visible long after the
// starting grove has settled. Use real draws of the bindings and both sides
// of the island, not a timed delay in the browser. The adapter does not exist
// yet. No observations, saves or playtime come from this pass.
void ABeachWalker::PrepareStream()
{
    const int32 At=StreamWarm++;
    if(Field)Field->Prewarm(At);
    if(At==0)Aim=FRotator(8,83,0);
    if(At==9)Aim=FRotator(-35,-74,0);
    if(At==21)Aim=FRotator(-84,65,0);
    if(At==29)Arrive(false);
    if(Spur)
    {
        Spur->Prewarm(At);
        Spur->PreviewStrand(At);
        Spur->PreviewRail(At);
        const auto Preview=[this](double Distance,double Yaw,double Pitch)
        {
            const FVector Seat=Spur->AtDistance(Distance);
            Place(Seat.X,Seat.Y,Yaw,Pitch);
        };
        if(At==66)Preview(780.32,60.7,-7.7);
        if(At==74)Preview(791.,122.,-4.);
        if(At==81)Preview(1005.,90.,21.);
        if(At==87)Preview(1242.,33.,-10.);
        if(At==93)Preview(1308.,-100.57,-8.89);
        if(At==97)Preview(1308.,-55.,-13.);
    }
    if(Sail)Sail->Prewarm(At);
    if(Launch)Launch->Prewarm(At);
    if(At==111){Arrive(false);Steps=0;Clock=0;}
    if(Launch && At==FSkiff::SettleAt){Arrive(false);Steps=0;Clock=0;}
    if(At==53 || At==108 || At==123 || (Launch && At==FSkiff::SettleAt+5))
    {
        FlushRenderingCommands();
#if WITH_EDITOR
        FAssetCompilingManager::Get().FinishAllCompilation();
#endif
        IStreamingManager::Get().StreamAllResources(4.f);
#if WITH_EDITOR
        FAssetCompilingManager::Get().FinishAllCompilation();
#endif
    }
    if(At<(Launch?FSkiff::SettleAt+6:124))return;
    int32 Pending=0;
#if WITH_EDITOR
    Pending=FAssetCompilingManager::Get().GetNumRemainingAssets();
#endif
    StreamClean=Pending?0:StreamClean+1;
    if(StreamClean<24)return;
    const auto* Pipeline=IConsoleManager::Get().FindConsoleVariable(TEXT("r.RayTracing.NonBlockingPipelineCreation"));
    UE_LOG(LogTemp,Display,TEXT("LEMURIA live admission draws=%d pending=%d clean=%d nonblocking=%d"),StreamWarm,Pending,StreamClean,Pipeline?Pipeline->GetInt():-1);
    FieldRelay=ISurveyRelay::Open(*this);StreamArmed=true;
    UE_LOG(LogTemp,Display,TEXT("LEMURIA stream prewarm complete %d"),int(FieldRelay.IsValid()));
}

void ABeachWalker::MonitorStream()
{
#if WITH_EDITOR
    const auto& Manager=FAssetCompilingManager::Get();
    const int32 Jobs=Manager.GetNumRemainingAssets();
    if(Jobs && Jobs!=PendingWork)
    {
        for(const auto* M:Manager.GetRegisteredManagers())
        {
            const int32 Count=M->GetNumRemainingAssets();
            if(Count)UE_LOG(LogTemp,Warning,TEXT("LEMURIA late work: %s (%d) at %.1f, %.1f"),*M->GetAssetTypeName().ToString(),Count,GetActorLocation().X,GetActorLocation().Y);
        }
    }
    PendingWork=Jobs;
#endif
}
