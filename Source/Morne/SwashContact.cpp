#include "BeachWalker.h"
#include "Skiff.h"
#include "Wader.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Engine/World.h"

namespace
{
constexpr int32 Across=256, Landward=64, Phases=512, HeaderBytes=24;
constexpr int32 Cells=Across*Landward;
constexpr float Period=24.f, Cell=.125f;

// Physical mean surface, not the tiny wind-derived ripples. Eight tap
// reconstruction in game metres. The grid repeats only in the time axis.
float ReadLevel(const TArray<uint8>& Grid,double X,double Y,double Seconds)
{
    const double U=FMath::Clamp((X+16.)/Cell-.5,0.,double(Across-1));
    const double V=FMath::Clamp((Y+5.25)/Cell-.5,0.,double(Landward-1));
    const int32 J=FMath::Min(Across-2,FMath::FloorToInt(U));
    const int32 K=FMath::Min(Landward-2,FMath::FloorToInt(V));
    const double T=FMath::Fmod(Seconds,double(Period))*(Phases/Period);
    const int32 I=FMath::FloorToInt(T);
    const auto Frame=[&](int32 N)
    {
        const uint8* P=Grid.GetData()+HeaderBytes+(N%Phases)*Cells+K*Across+J;
        const double A=double(P[0])+(double(P[1])-P[0])*(U-J);
        const double B=double(P[Across])+(double(P[Across+1])-P[Across])*(U-J);
        return A+(B-A)*(V-K);
    };
    return float((FMath::Lerp(Frame(I),Frame(I+1),T-I)/255.-.5)*50.);
}
}

bool ABeachWalker::LoadSwash()
{
    static_assert(sizeof(int32)==4 && sizeof(float)==4);
    const FString File=FPaths::ProjectContentDir()/TEXT("Field/Runup.hgt");
    if (!FFileHelper::LoadFileToArray(Runup, *File) || Runup.Num()!=HeaderBytes+Cells*Phases) return false;
    const int32 Dimensions[3]={Across,Landward,Phases};
    const float Params[2]={Period,Cell};
    return FMemory::Memcmp(Runup.GetData(),"SEA1",4)==0 &&
        FMemory::Memcmp(Runup.GetData()+4,Dimensions,sizeof(Dimensions))==0 &&
        FMemory::Memcmp(Runup.GetData()+16,Params,sizeof(Params))==0;
}

void ABeachWalker::UpdateWaterContact(int32 I,float Dt,const FVector& Ankle,const FVector& Knee,const FVector& Hip)
{
    FFoot& F=Feet[I];
    const FVector P=F.Down*.01;
    const double Time=GetWorld()->GetTimeSeconds();
    const double Coverage=Crossflow ? (1.-FMath::SmoothStep(12.45,15.77,FMath::Abs(P.X)))*
        FMath::SmoothStep(-5.09,-2.62,P.Y)*(1.-FMath::SmoothStep(2.2,2.67,P.Y)):0.;
    // Retain the original swash in the inlet. Away from the run-up atlas
    // both the ladder and the body ride the same long-period displacement.
    const double Bay=Launch && P.Z<.65 && P.Y<4.?Launch->SurfaceAt(P.X,P.Y,Time)*100.:0.;
    F.Surface=float((1.-Coverage)*Bay)+(Coverage>0.?float(Coverage)*ReadLevel(Runup,P.X,P.Y,Time):0.f);
    F.Press=F.Down;
    if(Launch && F.Surface-F.Down.Z>11.)
    {
        const auto Hit=Lemuria::FWader::Contact(P.X,P.Y,P.Z,Ankle.X*.01,Ankle.Y*.01,Ankle.Z*.01,
            Knee.X*.01,Knee.Y*.01,Knee.Z*.01,Hip.X*.01,Hip.Y*.01,Hip.Z*.01,F.Surface*.01);
        F.Press=FVector(Hit.X,Hit.Y,Hit.Z)*100.;
    }
    const float Cover=FMath::Clamp(F.Surface-float(F.Down.Z),0.f,46.f);
    // Material remembers its last immersion relative to the moving foot. The
    // wet band drains slowly after leaving the sea; a lifted shoe is not dry.
    F.Damp=FMath::Max(Cover,F.Damp*FMath::Exp(-Dt/14.5f));
    const FVector Point=F.Press*.01;
    const FVector V=Dt>0.f && F.HasHistory ? (Point-F.Previous)/Dt : FVector::ZeroVector;
    F.Previous=Point;
    F.HasHistory=true;
    if (Water && Immerse)
    {
        static const FName Base[]={TEXT("AnkleL"),TEXT("AnkleR")};
        static const FName Motion[]={TEXT("MotionL"),TEXT("MotionR")};
        Water->SetVectorParameterValue(Base[I],FLinearColor(Point.X,Point.Y,Point.Z,1.f));
        const FVector Flat=V.GetClampedToMaxSize2D(3.1);
        Water->SetVectorParameterValue(Motion[I],FLinearColor(Flat.X,Flat.Y,FMath::DegreesToRadians(F.Yaw),1.f));
    }
    if (Wicking)
    {
        const FLinearColor Level(P.Z,F.Damp*.01f,F.Surface*.01f,1.f);
        for (int32 J=0;J<2;++J) Garments[2*I+J]->SetVectorParameterValue(TEXT("Wick"),Level);
    }
}
