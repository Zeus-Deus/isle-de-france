#include "BeachWalker.h"
#include "StepBath.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "RHITypes.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

namespace
{
using FPool=Shore::FStepBath;
constexpr int32 StepSide=FPool::N;
struct FWakeUpload
{
    FUpdateTextureRegion2D Box{0,0,0,0,StepSide,StepSide};
    FColor Texel[FPool::Cells];
};
}

void ABeachWalker::PrepareWake()
{
    if (!Water || !Immerse || FParse::Param(FCommandLine::Get(),TEXT("MorneStillWake"))) return;
    WakeGrid=MakeShared<Shore::FStepBath>();
    TArray<FColor> Flat;
    Flat.Init(FColor(128,128,128,0),FPool::Cells);
    WakePage=UTexture2D::CreateTransient(StepSide,StepSide,PF_B8G8R8A8,NAME_None,
        MakeArrayView(reinterpret_cast<const uint8*>(Flat.GetData()),int64(Flat.Num())*sizeof(FColor)));
    if(!WakePage){WakeGrid.Reset();UE_LOG(LogTemp,Error,TEXT("SHORE no surface wake page"));return;}
    WakePage->SRGB=false;
    WakePage->NeverStream=true;
    WakePage->Filter=TF_Bilinear;
    WakePage->AddressX=WakePage->AddressY=TA_Clamp;
    WakePage->UpdateResource();
    Water->SetTextureParameterValue(TEXT("StepSea"),WakePage);
    if(Beach) Beach->SetTextureParameterValue(TEXT("StepSea"),WakePage);
}

void ABeachWalker::SetWakeOrigin(const FLinearColor& Origin)
{
    Water->SetVectorParameterValue(TEXT("StepOrigin"),Origin);
    if(Beach) Beach->SetVectorParameterValue(TEXT("StepOrigin"),Origin);
}

void ABeachWalker::ResetWake()
{
    if (!WakeGrid) return;
    WakeGrid->Reset();
    WakeClamps=WakeUploads=WakeTicks=0;WakePeak=0.f;
    SetWakeOrigin(FLinearColor(0,0,0,0));
}

void ABeachWalker::UpdateWake(float Dt)
{
    if(!WakeGrid || !BodyLoaded || Dt<=0.f)return;
    auto& Pool=*WakeGrid;
    const auto Current=[&](int32 Leg)
    {
        const auto& F=Feet[Leg];
        const double Az=FMath::DegreesToRadians(F.Yaw);
        return FPool::FContact{float(.01*F.Press.X),float(.01*F.Press.Y),float(.01*(F.Surface-F.Press.Z)),
            float(FMath::Cos(Az)),float(FMath::Sin(Az))};
    };
    const auto L=Current(0),R=Current(1);
    const bool HadWake=Pool.Active();
    Pool.Recenter((L.X+R.X)*.5f,(L.Y+R.Y)*.5f);
    Pool.Advance(Dt,L,R);
    if(!Pool.Active())
    {
        if(HadWake) SetWakeOrigin(FLinearColor(0,0,0,0));
        return;
    }
    // No readback. The render thread owns this small immutable image until
    // it has copied it to the GPU. R=height; GB=world slope; all signed.
    FWakeUpload* Copy=new FWakeUpload;
    FMemory::Memset(Copy->Texel,128,sizeof(Copy->Texel));
    const auto Encode=[](float X){return uint8(FMath::Clamp(FMath::RoundToInt(X)+128,1,255));};
    const float* H=Pool.Field();
    for(int32 J=1;J<StepSide-1;++J)for(int32 I=1;I<StepSide-1;++I)
    {
        const int32 K=J*StepSide+I;
        constexpr float Inv=200.f/(2.f*FPool::Dx);
        Copy->Texel[K]=FColor(Encode(H[K]*1984.f),Encode(Inv*(H[K+1]-H[K-1])),
            Encode(Inv*(H[K+StepSide]-H[K-StepSide])),255);
    }
    WakePage->UpdateTextureRegions(0,1,&Copy->Box,StepSide*4,4,
        reinterpret_cast<uint8*>(Copy->Texel),[Copy](uint8*,const FUpdateTextureRegion2D*){delete Copy;});
    SetWakeOrigin(FLinearColor(Pool.X0*FPool::Dx,Pool.Y0*FPool::Dx,1.f,1.f));
    ++WakeUploads;
    WakeTicks=Pool.Ticks;WakeClamps=Pool.Clamps;WakePeak=Pool.Peak*100.f;
}
