#include "Skiff.h"
#include "Apron.h"
#include "BeachWalker.h"
#include "Spur.h"
#include "ShoreStand.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace
{
    // Keys couple the blade twist to the sweep. The tips fold back during
    // recovery. A sinusoidal hinge alone sweeps them through the shell.
    FQuat FlipperPose(double Side,double Phase)
    {
        struct FStroke {double At,Lift,Aft,Feather;};
        static constexpr FStroke P[]={
            {0.,44.,-20.,17.},{.10,1.,-7.,26.},{.20,-53.,7.,23.},{.30,-66.,23.,10.},
            {.39,-61.,34.,2.},{.49,-53.,19.,-9.},{.58,-41.,6.,-13.},{.72,4.,-10.,-11.},
            {.86,43.,-21.,-8.},{.93,45.,-22.,5.},{1.,44.,-20.,17.}};
        int32 I=1;
        while(I+1<int32(UE_ARRAY_COUNT(P)) && P[I].At<Phase)++I;
        const auto& A=P[I-1];const auto& B=P[I];
        const double U=(Phase-A.At)/(B.At-A.At);
        const auto Rad=[U](double Left,double Right){return FMath::DegreesToRadians(FMath::Lerp(Left,Right,U));};
        return FQuat(FVector::UpVector,Side*Rad(A.Aft,B.Aft))*FQuat(FVector::ForwardVector,Side*Rad(A.Lift,B.Lift))*
               FQuat(FVector::RightVector,Rad(A.Feather,B.Feather));
    }
}

bool FSkiff::PrepareReef()
{
    TArray<uint8> Bytes;
    if(!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Field/Swim.reef"))) ||
       !Garden.Load(Bytes.GetData(),Bytes.Num(),Chart))return false;
    TArray<FTransform> Rows[6];
    for(int32 I=0;I<Garden.Count();++I)
    {
        const auto& P=Garden[I];
        // The placements use actual facet intersections, not the smoothed
        // normals. Only check the coarser navigation envelope here.
        if(FMath::Abs(P.Z+Chart.Depth(P.X,P.Y))>.012)return false;
        Rows[P.Kind].Emplace(FRotator(P.Pitch,P.Yaw,P.Roll),FVector(P.X,P.Y,P.Z)*100.,FVector(P.Scale));
    }
    for(int32 Kind=0;Kind<6;++Kind)
    {
        const auto Name=FString::Printf(TEXT("SM_Garden%d"),Kind);
        const auto Path=FString::Printf(TEXT("/Game/LeMorne/Meshes/%s.%s"),*Name,*Name);
        auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
        if(!Mesh)return false;
        auto* Patch=W.GetWorld()->SpawnActor<AShoreStand>();
        if(!Patch || Patch->Plant(Mesh,Rows[Kind],Kind==5?1850.f:4900.f,true,false,false)!=Rows[Kind].Num())return false;
        Rows[Kind].Reset();
    }
    // Broken older generations are rooted in the same bank facets, not
    // scattered again at run time or added to the navigation surface.
    Lemuria::FApron Ledge;
    if(!FFileHelper::LoadFileToArray(Bytes,*(FPaths::ProjectContentDir()/TEXT("Field/Apron.foot"))) ||
       !Ledge.Load(Bytes.GetData(),Bytes.Num(),Garden))return false;
    for(int32 I=0;I<Ledge.Count();++I)
    {
        const auto& P=Ledge[I];
        Rows[P.Kind].Emplace(FRotator(P.Pitch,P.Yaw,P.Roll),FVector(P.X,P.Y,P.Z)*100.,FVector(P.Scale));
    }
    for(int32 Kind=0;Kind<6;++Kind)
    {
        const auto Name=FString::Printf(TEXT("SM_Apron%d"),Kind);
        const auto Path=FString::Printf(TEXT("/Game/LeMorne/Meshes/%s.%s"),*Name,*Name);
        auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
        if(!Mesh)return false;
        auto* Patch=W.GetWorld()->SpawnActor<AShoreStand>();
        if(!Patch || Patch->Plant(Mesh,Rows[Kind],2350.f,true,false,false)!=Rows[Kind].Num())return false;
    }
    UE_LOG(LogTemp,Display,TEXT("LEMURIA buried ledges %d"),Ledge.Count());
    for(int32 I=0;I<=Lemuria::FVisitors::Turtle;++I)
    {
        const TCHAR* Name=I==Lemuria::FVisitors::Turtle?TEXT("SM_Chelonia"):
            I<Lemuria::FVisitors::School?TEXT("SM_Shoal0"):TEXT("SM_Shoal1");
        Animals[I]=T.Piece(Name);if(!Animals[I])return false;
        if(I<Lemuria::FVisitors::Turtle)Animals[I]->SetBoundsScale(1.3f);
    }
    Paddles[0]=T.Piece(TEXT("SM_CheloniaPort"));Paddles[1]=T.Piece(TEXT("SM_CheloniaStarboard"));
    if(!Paddles[0] || !Paddles[1])return false;
    UE_LOG(LogTemp,Display,TEXT("LEMURIA reef %d fixed, %d swimming"),Garden.Count(),int32(Visitors.Swarm.size()));
    return true;
}

void FSkiff::ReefPose(double Dt)
{
    const auto& H=Crew.Hull;
    const FVector P=W.Eye*.01;
    const bool Close=FVector::DistSquared2D(P,FVector(-422.,-580.,0.))<FMath::Square(69.) && P.Z<31.;
    // Life continues without an observer. Outside the visibility range
    // update only the compact model, not forty-one primitive transforms.
    Visitors.Tick(Chart,Dt,{P.X,P.Y,P.Z},{H.X,H.Y,H.Z},Swimmer.Active && Swimmer.Wet);
    if(!Close && !AtReef)return;
    for(int32 I=0;I<=Lemuria::FVisitors::Turtle;++I)
    {
        const auto& S=Visitors.Swarm[I];
        auto* Part=Animals[I];
        if(Close!=AtReef)Part->SetHiddenInGame(!Close);
        const auto Body=FTransform(FRotator(S.Pitch,S.Yaw,S.Roll),FVector(S.X,S.Y,S.Z)*100.,FVector(S.Scale));
        if(Close)Part->SetWorldTransform(Body);
        if(I!=Lemuria::FVisitors::Turtle)continue;
        for(int32 J=0;J<2;++J)
        {
            if(Close!=AtReef)Paddles[J]->SetHiddenInGame(!Close);
            if(!Close)continue;
            const double Side=J?1.:-1.;
            const FTransform Arm(FlipperPose(Side,S.Stroke),FVector(35.8,Side*17.6,-4.3));
            Paddles[J]->SetWorldTransform(Arm*Body);
        }
    }
    AtReef=Close;
}

bool FSkiff::RehearsePass()
{
    // Recorder-only initial conditions: an anchored launch at the shelf,
    // equipment still in its rack. No interaction is performed here.
    Crew.State=EState::Deck;Crew.Hull.Rider=1.;Crew.X=-52.;Crew.Y=-30.;Crew.Z=16.5;
    Crew.Hull.X=-414.;Crew.Hull.Y=-568.;Crew.Hull.Yaw=-2.2;
    PreviousYaw=Crew.Hull.Yaw;Crew.Tread=FBoard::Steps;
    W.FlatVelocity=FVector::ZeroVector;W.Pace=W.Stride=W.Crouch=0.;
    W.Aim=W.View=FRotator(-24.,FMath::RadiansToDegrees(Crew.Hull.Yaw)+90.,0.);
    const auto Root=FrameAtSea().TransformPosition(FVector(Crew.X,Crew.Y,Crew.Z));
    W.SetActorLocation(Root);W.Ground=Root.Z;W.Eye=Root+FVector(0,0,159.);
    return ClearDrop();
}

bool FSkiff::RehearseReef()
{
    // Called only by the isolated shoal visibility study. Keep a fixed
    // observation point for matched light / attenuation comparisons.
    const double Depth=Garden.Depth(Chart,-422.,-580.);
    if(Depth<4.2 || !Swimmer.Enter(-422.,-580.,-2.55,Depth,true))return false;
    Visitors=Lemuria::FVisitors();Swimmer.Time=1.;Aquatic=1.;TrimYaw=-122.;
    W.SetActorLocation(FVector(-42200.,-58000.,-303.));W.Ground=-100.*Depth;
    W.Aim=W.View=FRotator(-5.,TrimYaw,0.);W.Eye=FVector(-42200.,-58000.,-255.);
    W.FlatVelocity=FVector::ZeroVector;W.Pace=W.Stride=W.Crouch=0.;W.ResetWake();
    return true;
}

void FSkiff::School(FString& Rows,int32 Frame) const
{
    for(int32 I=0;I<=Lemuria::FVisitors::Turtle;++I)
    {
        const auto* Part=Animals[I];const auto& S=Visitors.Swarm[I];
        const auto P=Part->GetComponentLocation();const auto R=Part->GetComponentRotation();
        Rows+=FString::Printf(TEXT("%d,%d,%d,%d,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.8f\n"),
            Frame,I,S.Kind,int(!Part->bHiddenInGame),P.X,P.Y,P.Z,R.Pitch,R.Yaw,R.Roll,S.Stroke);
    }
}
