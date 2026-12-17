#include "BeachWalker.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "RHITypes.h"

namespace
{
    // One point-sampled texel per 6.25 cm cell. RG stores the signed offset from
    // the stamp to this cell's centre in 1/512 m units, B yaw and A handedness.
    // The full-resolution sole is sampled separately, not painted into this page.
    constexpr int32 PageWidth=2048, PageHeight=512, Patch=7;
    struct FUpload
    {
        FUpdateTextureRegion2D Area;
        TArray<FColor> Data;
    };
    void Send(UTexture2D* Target,FUpload* U)
    {
        // The render thread owns this immutable copy until the update executes.
        Target->UpdateTextureRegions(0,1,&U->Area,U->Area.Width*4,4,
            reinterpret_cast<uint8*>(U->Data.GetData()),
            [U](uint8*,const FUpdateTextureRegion2D*){delete U;});
    }
}

void ABeachWalker::PrepareSand()
{
    if (!Beach || FParse::Param(FCommandLine::Get(),TEXT("MorneNoPrints"))) return;
    PageCells.SetNumZeroed(PageWidth*PageHeight);
    const auto Data=MakeArrayView(reinterpret_cast<const uint8*>(PageCells.GetData()),int64(PageCells.Num())*4);
    ImpressionPage=UTexture2D::CreateTransient(PageWidth,PageHeight,PF_B8G8R8A8,NAME_None,Data);
    if (!ImpressionPage) return;
    ImpressionPage->SRGB=false;
    ImpressionPage->Filter=TF_Nearest;
    ImpressionPage->NeverStream=true;
    ImpressionPage->UpdateResource();
    Beach->SetTextureParameterValue(TEXT("Impressions"),ImpressionPage);
    Beach->SetScalarParameterValue(TEXT("LiveGround"),1.f);
}

void ABeachWalker::ClearMarks()
{
    if (!ImpressionPage) return;
    PrintCount=0;
    FMemory::Memzero(PageCells.GetData(),PageCells.Num()*sizeof(FColor));
    FUpload* U=new FUpload;
    U->Area=FUpdateTextureRegion2D(0,0,0,0,PageWidth,PageHeight);
    U->Data=PageCells;
    Send(ImpressionPage,U);
}

void ABeachWalker::Stamp(int32 Leg)
{
    const auto& F=Feet[Leg];
    const double Angle=FMath::DegreesToRadians(F.Yaw);
    const double C=FMath::Cos(Angle),S=FMath::Sin(Angle);
    const int32 CX=FMath::RoundToInt((64.+(F.Down.X+6.6*C)*.01)*512.);
    const int32 CY=FMath::RoundToInt(( 8.+(F.Down.Y+6.6*S)*.01)*512.);
    const int32 L=CX/32-Patch/2, T=CY/32-Patch/2;
    if (L<0 || T<0 || L+Patch>PageWidth || T+Patch>PageHeight) return;
    const uint8 Heading=uint8(FMath::RoundToInt(F.Yaw*256./360.) & 255);
    FUpload* U=new FUpload;
    U->Area=FUpdateTextureRegion2D(L,T,0,0,Patch,Patch);
    U->Data.Reserve(Patch*Patch);
    for (int32 J=T;J<T+Patch;++J) for (int32 I=L;I<L+Patch;++I)
    {
        const int32 X=I*32+16-CX, Y=J*32+16-CY;
        FColor& Cell=PageCells[J*PageWidth+I];
        // Keep the neighbours outside the contact envelope when stepping in place.
        if (FMath::Abs(C*X+S*Y)<103 && FMath::Abs(-S*X+C*Y)<58)
            Cell=FColor(uint8(X+128),uint8(Y+128),Heading,Leg ? 255:96);
        U->Data.Add(Cell);
    }
    Send(ImpressionPage,U);
    ++PrintCount;
}
