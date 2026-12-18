#pragma once
#include "CoreMinimal.h"
#include "Windward.h"

class ABeachWalker;
class FSpur;
class FJsonObject;
class UStaticMeshComponent;
class UMaterialInstanceDynamic;

// One body, one camera. Ground and sail share the very same load-bearing
// arms, shoes and waist loop as the climb. Only the head follows free-look.
class FDownwind
{
public:
    FDownwind(ABeachWalker& Walker,FSpur& Trail):W(Walker),T(Trail){}
    bool Plant();
    void Reset();
    void Prewarm(int32 At);
    bool Allows(const FVector& Point) const;
    bool Reachable() const;
    FString Use();
    void Guide() { Resume=true; }
    void Suspend();
    bool Active() const { return Trip.Active(); }
    bool Landed() const { return OnStrand && !Sail; }
    bool ComingDown() const { return OnStrand && Trip.Rollout(); }
    bool Carried() const { return Trip.Flying() || Trip.Missed(); }
    bool OwnsFeet() const { return Carried() || Trip.Staged(); }
    bool RunningOut() const { return Trip.Rollout() && Trip.Age<1.53; }
    double Bearing() const { return FMath::RadiansToDegrees(LastYaw); }
    Lemuria::FRunout::FPlant Footfall(int32 Index) const { return Stop.Sole(Index); }
    float Airspeed() const { return Carried()?float(Trip.Wing.Speed):0.f; }
    void Step(float Dt,double Forward,double Across);
    void Pose();
    void Describe(FJsonObject& Out) const;
    void Record(FString& Rows,int32 Frame) const;
private:
    using FTrip=Lemuria::FDeparture;
    ABeachWalker& W;
    FSpur& T;
    FTrip Trip;
    Lemuria::FRunout Stop;
    int32 Landfall=0;
    UStaticMeshComponent *Bag=nullptr,*Post=nullptr,*Vane=nullptr,*Cloth=nullptr,*Lines=nullptr,*Gear=nullptr,*Grip[2]={};
    UMaterialInstanceDynamic* Webbing=nullptr;
    FTransform Packed=FTransform::Identity;
    FVector Kneel=FVector::ZeroVector;
    const FVector Saddle=FVector(0.,5.3,35.9);
    double Brake[2]={},SaddleError=0.,Clearance=0.;
    double CuffGap=0.,HeadGap=0.;
    bool Lifting=false;
    FVector Rest=FVector::ZeroVector,Runway=FVector::ZeroVector,Lip=FVector::ZeroVector;
    FRotator StartView=FRotator::ZeroRotator;
    double Error=0.,Reach=0.,StepDistance=0.,LastYaw=0.;
    bool Resume=false,Sail=false,Check=false,OnStrand=false;
    void Stow();
    void GroundStep(const FVector& Point,float Dt);
    void Fit();
    void ClearAir();
    void Carry();
    void ArmTo(int32 Index,const FVector& Shoulder,const FVector& Wrist,const FQuat& Knuckle,const FVector& Pole,const FVector& Across);
    void SuspendBody(const FQuat& Heading,double Weight);
    void Riser(const FTransform& Rig,double Load);
    const TCHAR* PhaseName() const;
};
