#include "Downwind.h"
#include "BeachWalker.h"
#include "Fieldwork.h"
#include "Spur.h"
#include "ShoreSound.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Dom/JsonObject.h"
#include "Engine/World.h"
#include "Math/RotationMatrix.h"

namespace
{
    constexpr double Takeoff=-87.08958486;
    FVector AtWing(double X,double Y){return FVector(X,Y,24630.);}
}

bool FDownwind::Plant()
{
    Bag=T.Piece(TEXT("SM_SailBag"));Post=T.Piece(TEXT("SM_SailPole"));Vane=T.Piece(TEXT("SM_SailVane"));
    Cloth=T.Piece(TEXT("SM_SailWing"));Lines=T.Piece(TEXT("SM_SailLines"));Gear=T.Piece(TEXT("SM_SailGear"));
    for(auto& Hand:Grip)Hand=T.Piece(TEXT("SM_BrakeHand"));
    if(!Bag || !Post || !Vane || !Cloth || !Lines || !Gear || !Grip[0] || !Grip[1])return false;
    Webbing=Gear->CreateDynamicMaterialInstance(0);
    if(!Webbing)return false;
    Gear->SetEvaluateWorldPositionOffsetInRayTracing(true);
    Gear->SetBoundsScale(1.65f);
    auto PlantPoint=[this](FVector& At,FVector* Surface=nullptr)
    {
        float Z=0;
        if(!W.GroundAt(At,Z,Surface) || FMath::Abs(Z-24630.f)>24.f)return false;
        At.Z=Z;return true;
    };
    FVector Root=AtWing(-15227,79715),Pack=AtWing(-15269,79690),Up;
    Kneel=AtWing(-15317.56,79668.96);Runway=AtWing(-15360,79763);Lip=AtWing(-15345,79450);
    if(!PlantPoint(Root) || !PlantPoint(Pack,&Up) || !PlantPoint(Kneel) || !PlantPoint(Runway) || !PlantPoint(Lip))return false;
    if(Up.Z<.95 || FMath::Abs(Lip.Z-24619.)>6.)return false;
    Bag->SetWorldLocationAndRotation(Pack-Up*.85,FRotationMatrix::MakeFromZX(Up,FRotator(0,-82.,0).Vector()).ToQuat());
    Packed=Bag->GetComponentTransform();
    for(auto* Part:{Post,Vane}){Part->SetWorldLocationAndRotation(Root,FRotator(0,87.,0));Part->SetHiddenInGame(false);}
    Vane->SetBoundsScale(1.13f);
    Reset();
    UE_LOG(LogTemp,Display,TEXT("LEMURIA launch: %.2f cm to lip at %.2f"),FVector::Dist2D(Runway,Lip),Lip.Z);
    return true;
}

void FDownwind::Stow()
{
    Sail=false;Check=false;Lifting=false;
    SaddleError=Clearance=Brake[0]=Brake[1]=0.;
    Bag->SetWorldTransform(Packed);
    for(auto* Piece:{Cloth,Lines,Gear,Grip[0],Grip[1]})Piece->SetHiddenInGame(true);
    Bag->SetHiddenInGame(OnStrand);
    T.Stow();
}

void FDownwind::Reset()
{
    Trip=FTrip();Resume=OnStrand=false;Error=Reach=StepDistance=0.;Stow();
}

void FDownwind::Prewarm(int32 At)
{
    // Aircraft and hand materials must actually draw. Exercise them here
    // without arming the flight, moving time, or touching the notebook.
    if(At==101)W.Place(Runway.X,Runway.Y,-39.,-43.);
    if(At==104){Check=true;W.Aim=FRotator(-9.,-47.,0);}
    if(At==108)W.Aim=FRotator(75.,Takeoff,0);
    if(At==111)Stow();
    // The first distant view of the swash from the sea can require a
    // permutation the grove, summit and packed canopy have never drawn.
    // Use the seaward camera only before input admission, not a player warp.
    Landfall=(At>=112 && At<121)?At-111:0;
    if(At==112)UE_LOG(LogTemp,Display,TEXT("LEMURIA off-clock landfall"));
}

bool FDownwind::Allows(const FVector& Point) const
{
    if(Point.Y<79000.)return true;
    return FVector::DistSquared2D(Point,Post->GetComponentLocation())>FMath::Square(26.) &&
        (OnStrand || FVector::DistSquared2D(Point,Bag->GetComponentLocation())>FMath::Square(43.));
}

bool FDownwind::Reachable() const
{
    if(OnStrand || T.Scrambling() || Active() || W.Field->AtRest())return false;
    const FVector P=W.GetActorLocation(),At=Bag->GetComponentLocation()+FVector(0,0,26.);
    if(FVector::Dist2D(P,At)>194. || FMath::Abs(P.Z-At.Z)>69. || FVector::Dist2D(P,Runway)>193.)return false;
    // Approach the accessible side of the handle, never step through the
    // bag, the camera or the pole to make a scripted reach possible.
    const FVector Flat=P-Kneel;
    const auto Clear=[&](const FVector& Q,double Radius)
    {
        const double U=FMath::Clamp(FVector::DotProduct(Q-Kneel,Flat)/FMath::Max(1.,Flat.SizeSquared()),0.,1.);
        return FVector::DistSquared2D(Q,Kneel+U*Flat)>Radius*Radius;
    };
    if(!Clear(Packed.GetLocation(),42.) || !Clear(Post->GetComponentLocation(),26.) || !Clear(AtWing(-15454,79641),44.))return false;
    if(W.Aim.Vector().Dot((At-W.Eye).GetSafeNormal())<.79)return false;
    return !W.GetWorld()->LineTraceTestByChannel(W.Eye,At,ECC_Visibility,FCollisionQueryParams(SCENE_QUERY_STAT(CheckBag),true,&W));
}

FString FDownwind::Use()
{
    if(Active())
    {
        const bool Retry=Trip.Missed();
        if(!Trip.Undo())return TEXT("under_load");
        // Retry is a deliberate action after a miss, never a landing event.
        if(Retry)W.Place(Runway.X,Runway.Y,-37.,-44.);
        else{W.FlatVelocity=FVector::ZeroVector;W.Pace=0.;}
        T.Belt=true;Stow();
        if(W.Sound)W.Sound->Rig(4);
        return {};
    }
    if(!Reachable())return TEXT("out_of_reach");
    if(!Trip.Begin(W.Field->Log().Exposed(1),true))return TEXT("missing_pair");
    W.Touring=false;W.Field->StopSteering();Rest=W.GetActorLocation();StartView=W.Aim;
    W.FlatVelocity=FVector::ZeroVector;W.Pace=0.;Resume=false;T.Belt=true;
    if(W.Sound)W.Sound->Rig(6);
    UE_LOG(LogTemp,Display,TEXT("LEMURIA fitting the wing"));
    return {};
}

void FDownwind::Suspend()
{
    Resume=false;
    if(Trip.Staged())Trip.Released=false;
}

void FDownwind::GroundStep(const FVector& Point,float Dt)
{
    FVector P=Point;float Z=0;
    if(!W.GroundAt(P,Z))return;
    P.Z=Z;
    const FVector Delta=P-W.GetActorLocation();
    W.Ground=Z;W.SetActorLocation(P);
    W.FlatVelocity=FVector(Delta.X,Delta.Y,0.)/FMath::Max(.001f,Dt);
    W.Pace=FMath::Clamp(float(W.FlatVelocity.Size2D()/140.),0.f,1.15f);
    W.Stride+=Delta.Size2D()*PI/58.;
}

void FDownwind::Fit()
{
    const double Age=Trip.Age;
    const double Face=Lemuria::Settle(Age/1.09);
    const double Turn=Lemuria::Settle((Age-1.76)/1.51);
    W.Crouch=Lemuria::Settle((Age-.39)/.79)*(1.-Lemuria::Settle((Age-1.55)/1.10));
    W.Aim.Pitch=FMath::Lerp(FMath::Lerp(StartView.Pitch,-65.,Face),-11.,Lemuria::Settle((Age-1.48)/1.35));
    W.Aim.Yaw=StartView.Yaw+FMath::FindDeltaAngleDegrees(StartView.Yaw,8.)*Face+(Takeoff-8.)*Turn;
}

void FDownwind::ClearAir()
{
    const auto& S=Trip.Wing;
    const FVector Point(S.X*100.,S.Y*100.,S.Z*100.);
    float Z=0;bool Soft=false;
    const bool Ground=W.GroundAt(Point,Z,nullptr,&Soft);
    // The lip is a sloping triangle rather than the flight datum. Preserve
    // its small offset until the rear boot has left the last piece of rock.
    FVector P=Point;P.Z+=(Lip.Z-24619.)*(1.-Lemuria::Settle(S.Time/.29));
    const bool Contact=Ground && S.Time>.20 && P.Z<=Z;
    if(Contact && Soft && Trip.CanLand())
    {
        P.Z=Z;Trip.Touch();Rest=P;StepDistance=0.;OnStrand=true;
        Stop=Lemuria::FRunout(S.Speed,0.,0.);
        if(W.Sound)W.Sound->Rig(5);
        W.ResetWake();
        UE_LOG(LogTemp,Display,TEXT("LEMURIA on sand: %.2f m of flight, %.2f m/s"),S.Distance,S.Speed);
    }
    else if(Contact || S.Z<.02 || (S.Z<.8 && S.Speed>6. && S.Y>6.))
    {
        Trip.Miss();
        if(W.Sound)W.Sound->Rig(1);
        UE_LOG(LogTemp,Display,TEXT("LEMURIA missed approach; release and retry at the bag"));
        return;
    }
    W.Aim.Yaw+=FMath::RadiansToDegrees(S.Yaw-LastYaw);LastYaw=S.Yaw;
    W.SetActorLocation(P);W.Ground=P.Z;W.FlatVelocity=FVector::ZeroVector;W.Pace=0;
}

void FDownwind::Step(float Dt,double Forward,double Across)
{
    const bool Attended=!W.StreamMix || W.Remote.Awake;
    const double OldTime=Trip.Age;const bool Fitting=Trip.Phase==FTrip::EPhase::Fit;
    const bool InAir=Trip.Flying();
    Trip.Step(Dt,Forward,Across,Resume,Attended);Resume=false;
    if(Trip.Rollout())Stop=Lemuria::FRunout(Trip.Wing.Speed,OldTime,Trip.Age);
    if(!Attended || Trip.Missed())
    {
        if(Fitting)Fit();
        return;
    }
    W.Crouch=0;
    if(!Active())
    {
        W.Pace=0;W.FlatVelocity=FVector::ZeroVector;
        T.Belt=false;Stow();
        if(W.Sound)W.Sound->Rig(4);
        return;
    }
    if(Trip.Phase==FTrip::EPhase::Fit)
    {
        if(W.Sound && OldTime<1.27 && Trip.Age>=1.27)W.Sound->Rig(3);
        if(W.Sound && OldTime<2.77 && Trip.Age>=2.77)W.Sound->Rig(7);
        const FVector Approach=FMath::Lerp(Rest,Kneel,Lemuria::Settle(Trip.Age/1.12));
        GroundStep(FMath::Lerp(Approach,Runway,Lemuria::Settle((Trip.Age-1.55)/1.39)),Dt);Fit();
    }
    else if(Trip.Staged())
    {
        if(Fitting){StepDistance=0.;W.Aim=FRotator(-11.,Takeoff,0);}
        const double Amount=Trip.Run*Trip.Run;
        const double Distance=FVector::Dist2D(Runway,Lip)*Amount;
        if(FMath::FloorToInt(Distance/52.)>FMath::FloorToInt(StepDistance/52.))++W.Steps;
        GroundStep(FMath::Lerp(Runway,Lip,Amount),Dt);StepDistance=Distance;
    }
    else if(Trip.Flying())
    {
        if(!InAir)
        {
            LastYaw=Trip.Wing.Yaw;
            if(W.Sound)W.Sound->Rig(1);
            UE_LOG(LogTemp,Display,TEXT("LEMURIA off the lip"));
        }
        ClearAir();
    }
    else if(Trip.Rollout())
    {
        const auto Direction=FRotator(0,Bearing(),0).Vector();
        GroundStep(Rest+Direction*Stop.Forward,Dt);
        if(W.Sound && OldTime<1.15 && Trip.Age>=1.15)W.Sound->Rig(6);
    }
}

const TCHAR* FDownwind::PhaseName() const
{
    switch(Trip.Phase)
    {
        case FTrip::EPhase::Fit:return TEXT("fit");
        case FTrip::EPhase::Ready:return TEXT("ready");
        case FTrip::EPhase::Free:return TEXT("free");
        case FTrip::EPhase::Rollout:return TEXT("rollout");
        case FTrip::EPhase::Missed:return TEXT("missed");
        default:return TEXT("foot");
    }
}

void FDownwind::Describe(FJsonObject& Out) const
{
    const bool Ready=Reachable();
    Out.SetBoolField(TEXT("by_wing"),Ready);
    Out.SetStringField(TEXT("wing"),PhaseName());
    if(!Active())
    {
        if(Ready && W.Field->Log().Exposed(1))Out.SetStringField(TEXT("objective"),TEXT("Fit the wing at the windsock."));
        return;
    }
    Out.SetStringField(TEXT("stage"),TEXT("windward"));
    Out.SetNumberField(TEXT("course"),FMath::RadiansToDegrees(Trip.Wing.Yaw));
    Out.SetNumberField(TEXT("bank"),FMath::RadiansToDegrees(Trip.Wing.Roll));
    Out.SetNumberField(TEXT("airspeed"),Airspeed());
    Out.SetNumberField(TEXT("travelled"),Trip.Wing.Distance);
    Out.SetNumberField(TEXT("run"),Trip.Run);
    Out.SetNumberField(TEXT("flare"),Trip.Wing.Flare);
    Out.SetBoolField(TEXT("assisted"),Trip.Guide);
    Out.SetStringField(TEXT("objective"),Trip.Missed()?TEXT("Release the wing to retry the approach."):
        Trip.Flying()?TEXT("Land clear of the trees on the west strand."):
        Trip.Rollout()?TEXT("Gather the wing."):TEXT("Release, then run toward the water."));
}

void FDownwind::Record(FString& Rows,int32 Frame) const
{
    const auto& S=Trip.Wing;
    const auto Bundle=Bag->GetComponentLocation();
    Rows+=FString::Printf(TEXT("%d,%s,%d,%d,%.5f,%.6f,%.5f,%.7f,%.5f,%.6f,%d,%d,%d,%.6f,%.5f,%.5f,%.5f,%d,%d,%.6f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f"),
        Frame,PhaseName(),int(Trip.Active()),W.Field->Log().Count(),Trip.Run,S.Time,S.Distance,S.Yaw,S.Roll,S.Flare,
        int(Sail),int(T.Belt),int(Trip.Guide),Error,Reach,S.Speed,S.Sink,int(!Bag->bHiddenInGame),int(Lifting),
        SaddleError,Bundle.Y,Bundle.Z,Clearance,Brake[0],Brake[1],CuffGap,HeadGap);
    // The projected silhouette alone cannot tell an overlap from a
    // penetration. Preserve the actual transforms for a triangle check.
    for(const auto* Part:{T.Arms[1].Forearm,T.Arms[1].Sleeve})
    {
        if(!Lifting){Rows+=TEXT(",0,0,0,0,0,0,0,0,0,0,0,0");continue;}
        const auto M=Part->GetComponentTransform().GetRelativeTransform(Bag->GetComponentTransform()).ToMatrixWithScale();
        for(int32 I=0;I<3;++I)
            Rows+=FString::Printf(TEXT(",%.8f,%.8f,%.8f,%.8f"),M.M[0][I],M.M[1][I],M.M[2][I],M.M[3][I]);
    }
    Rows+=TEXT("\n");
}
