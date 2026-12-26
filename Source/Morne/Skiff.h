#pragma once
#include "FirstLead.h"
#include "CoreMinimal.h"
#include "Crew.h"
#include "Wheelwash.h"
#include "Footing.h"
#include "Swimmer.h"
#include "Homing.h"
#include "Rising.h"
#include "Refuge.h"
#include "WorkLight.h"
#include "ContactDial.h"
#include "PoolWake.h"
#include "Quay.h"
#include "Garden.h"
#include "DryGarden.h"
#include "Visitors.h"
#include "LagoonLife.h"
#include "Knock.h"
#include "WardDesk.h"
#include "ProofWindow.h"
#include "Portage.h"

class ABeachWalker;
class FSpur;
class FJsonObject;
struct FIntakeWorks;
struct FPortageMount;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;
class USpotLightComponent;
class UPointLightComponent;
class UTexture2D;

// A vessel carried by the same world and the same camera as the beach.
// Local hardware and deck contacts are in centimetres, +X forward, +Y right.
class FSkiff
{
public:
    FSkiff(ABeachWalker& Walker,FSpur& Trail):W(Walker),T(Trail){}
    bool Plant();
    void Reset();
    void Suspend();
    void Cancel();
    static constexpr int32 SettleAt=421;
    void Prewarm(int32 At);
    bool On() const {return Crew.On();}
    bool Swimming() const {return Swimmer.Active;}
    bool Running() const {return Crew.Running();}
    bool Fitting() const {return Crew.Kit.Busy();}
    bool HasTools() const {return Swimming() && Swimmer.Equipped && Crew.Kit.Worn();}
    bool HandsFull() const {return SpareCarry.Occupied();}
    bool ToggleTorch();
    void CheckDepth(bool Held){Inspecting=Held && HasTools() && !HandsFull();}
    bool CanWade(const FVector& Point,float Z) const;
    bool Near() const;
    bool SentBack() const {return Sent && !On() && !Swimming();}
    Lemuria::FLaunchLead Lead() const;
    double LadderX() const;
    bool Allows(const FVector& Point) const;
    bool Floor(const FVector& Point,float& Z,FVector* Normal,bool* IsSand) const;
    bool Readable() const;
    double SurfaceAt(double X,double Y,double Time) const
    {
        if(!Court.Inside)return Wave(X,Y,Time);
        const auto Point=Lemuria::FWeir::Local(X,Y);
        if(Point.X>72. || Lemuria::FGlassRow::Beside(Point.X,Point.Y))
            return Lemuria::FRefuge::Surface(Point.X,Point.Y,Time);
        return Swimmer.Surface;
    }
    FString Use();
    FString Follow(const FString& Target);
    FString Route() const;
    bool Step(float Dt,const FVector& Walk,bool Sink,bool Rise);
    void Pose(float Dt);
    void Describe(FJsonObject& Out) const;
    void Record(FString& Rows,int32 Frame) const;
    void RecordKit(FString& Rows,int32 Frame) const;
    void Sounding(FString& Rows,int32 Frame) const;
    void RecordGauge(FString& Rows,int32 Frame) const;
    void School(FString& Rows,int32 Frame) const;
    bool RehearseReef();
    bool RehearsePass();
    bool RehearseCourt();
    bool RehearseCity(double X,double Y,double Yaw,double Level=1.94);
    double BedAt(double X,double Y) const {return Chart.Sand(X,Y);}
    void RecordCourt(FString& Rows,int32 Frame) const;
    bool InCourt() const {return Court.Inside;}
    int32 CourtLeg() const {return Court.Target;}
    void RehearseLanding();
private:
    using FDriver=Lemuria::FCrew;
    using EState=FDriver::EState;
    using EStop=FDriver::EStop;
    using FBoard=Lemuria::FBoarding;
    ABeachWalker& W;
    FSpur& T;
    TArray<uint8> Bottom,Surface,Inlet;
    Lemuria::FPilotChart Chart;
    Lemuria::FFetch Wave;
    Lemuria::FSwimmer Swimmer;
    TArray<uint8> Tongue;
    Lemuria::FOverhang Shelf;
    Lemuria::FRefuge Court;
    Lemuria::FContactDial Receiver;
    Lemuria::FPoolWake Ripples;
    UMaterialInstanceDynamic* StillWater=nullptr;
    UStaticMeshComponent *Pickup=nullptr,*Vane=nullptr;
    int32 ResponseFrame=-1;
    UStaticMeshComponent *Slide[2]={},*Toggle[2]={};
    TArray<UStaticMeshComponent*> Stone;
    TArray<UPointLightComponent*> Returns;
    double MaskLift=0.,DryStep=0.,HandleGap=-1.;
    bool InWorks=false,OnStair=false,Clasped=false;
    Lemuria::FDryGarden DryGardenLogic;
    UStaticMeshComponent *GardenBody=nullptr,*GardenTools=nullptr,*GardenChannel=nullptr;
    UStaticMeshComponent *GardenFlow=nullptr,*GardenSalt=nullptr,*GardenHandle[2]={};
    UStaticMeshComponent *GardenShutter=nullptr,*GardenLift=nullptr,*GardenStreet=nullptr;
    UMaterialInstanceDynamic* GardenMaterial=nullptr;
    bool GardenShown=false;
    double GardenWet=0.,GardenCrust=0.;
    double Stowage=0.;
    Lemuria::FQuay QuayGait;
    Lemuria::FSprint Dash;
    bool PrepareCourt();
    bool PrepareGarden();
    void WarmCourt(int32 At);
    void CourtPose(double Dt);
    void ReadBars(double Dt);
    void CourtStep(double Dt);
    void QuayFoot(int32 Id,FVector& Ankle,FQuat& Shoe,double& TreadLift,bool& Planted) const;
    bool CanWind() const;
    const UStaticMeshComponent* LoadedHandle() const;
    void GateHand(FVector& Wrist,FQuat& Hand,FVector& Shoulder);
    double GripGap() const;
    void FinClip(int32 Id,const FTransform& Sole,const FTransform& Waist);
    FTransform RaisedMask() const;
    void Unseal(const FVector& Shoulder,const FVector& Wrist,const FQuat& Hand,const FVector& Hinge);
    void WornMask();
    void CourtSound();
    void DescribeCourt(FJsonObject& Out) const;
    void GardenPose(double Dt);
    bool UseGarden();
    void GardenVisibility(bool Show);
    void SetWorks(bool Show);
    TSharedPtr<FIntakeWorks> Works;
    Lemuria::FKnock Knock;
    Lemuria::FWardDesk WardDesk;
    Lemuria::FProofWindow CopyWindow;
    Lemuria::FProofBench CopyBench;
    bool Copying() const {return CopyWindow.Busy() || CopyBench.Busy();}
    void CancelCopy(){CopyWindow.Cancel();CopyBench.Cancel();}
    bool CopyPose(double Dt,bool Show,bool Attended,double Gap);
    void DescribeCopy(FJsonObject& Out) const;
    FTransform DeskFrame(int32 Id) const;
    int32 PressIndex() const;
    bool PrepareIntake();
    void ResetIntake();
    void WarmIntake(int32 At);
    void IntakePose(double Dt);
    FString UseIntake();
    void OvenPose(double Dt,bool Show,bool Attended);
    FString UseOven();
    bool OvenWindow(bool& Face,bool& Mark) const;
    bool CanAskBaker() const;
    void DescribeOven(FJsonObject& Out) const;
    bool DeskReach(int32 Id) const;
    double DeskGap() const;
    void DeskArm(FVector& Shoulder,FVector& Wrist,FQuat& Hand,FVector& Hinge) const;
    void DescribeIntake(FJsonObject& Out) const;
    Lemuria::FPortage SpareCarry;
    TSharedPtr<FPortageMount> Goods;
    void MountPortage();
    void ResetPortage();
    void WarmPortage(int32 At);
    void HideBearHands();
    FTransform SlingFrame() const;
    void BearArm(int32 Id,FVector Shoulder,FVector Wrist,FQuat Hand,FVector Hinge);
    Lemuria::FPortage::FView PortageView() const;
    Lemuria::FPortage::FFit CarriedGap() const;
    void DrawPortage(const Lemuria::FFilterRun& Run,bool Show);
    void DescribePortage(FJsonObject& Out,const Lemuria::FPortage::FFit& Bearing) const;
    UStaticMeshComponent *Scull[2]={};
    UStaticMeshComponent *Blade[2]={};
    UStaticMeshComponent *Boot[2]={},*Loose[2]={};
    UStaticMeshComponent* CrankGrip=nullptr;
    UStaticMeshComponent* Folding[3]={};
    int32 PullSkin=0;
    UStaticMeshComponent* FaceShadow=nullptr;
    UStaticMeshComponent *DepthBody=nullptr,*DepthNeedle=nullptr,*DepthAir=nullptr;
    UStaticMeshComponent *Torch=nullptr,*TorchHand=nullptr;
    USpotLightComponent* Beam=nullptr;
    bool Inspecting=false,LightOn=false;
    double LiftGauge=0.,DrawLamp=0.,LampPower=0.,DepthM=0.;
    Lemuria::FWorkLight Spot;
    double LampOutput() const {return LampPower*Spot.Lumens/2140.;}
    bool PrepareTools();
    void PrewarmDive();
    void DiveOff();
    void DivePose(double Dt);
    void SeatPointers(const FTransform& Arm,double Gas);
    void SeatTorch(const FTransform& GripAt,double Power);
    void DiveArm(int32 Id,const FVector& Shoulder,const FVector& Wrist,const FQuat& Palm,const FVector& Hinge);
    void StandShadow();
    double AirLeft=1.;
    bool ToRail=false,ToReef=false,SwimLook=false;
    bool ToLadder=false; // afloat off the beach, on the way to the moored launch
    bool FarSide=false;  // on foot on her far side: the ladder is behind the hull
    bool Behind(const FVector& Point) const;
    Lemuria::FHoming Homing;
    Lemuria::FRising Rising;
    FVector RiseShift=FVector::ZeroVector;
    void GetUp(const FVector& Head);
    void Rise(float Dt);
    // The last swimming pose, from the eyes, and the way out of it.
    FTransform LowHip,LowShoe[2],LowHand[2];
    FVector LowKnee[2],LowElbow[2];
    double LowYaw=0.;
    bool RiseArms=false;
    void RisePose();
    FRotator LastGaze=FRotator::ZeroRotator;
    EStop AlignTo=EStop::None;
    double LookTime=0.;
    bool Plunge();
    bool ClearDrop() const;
    void Fins(bool Show);
    bool LensIn=false,VisorIn=false;
    double Aquatic=0.,WaterAudio=0.,TrimYaw=0.,TrimPitch=0.;
    bool PrepareSwim();
    bool SwimStep(float Dt,FVector Walk,bool Down,bool Up);
    void SwimPose(float Dt);
    void WaterLens(bool Active);
    void Visor(double Above);
    Lemuria::FLagoonLife Lagoon;
    struct FLagoonView
    {
        int32 Site=-1;
        UStaticMeshComponent* Fish[Lemuria::FLagoonLife::School+1]={};
        UMaterialInstanceDynamic* Skin[Lemuria::FLagoonLife::School+1]={};
    };
    FLagoonView LagoonViews[2];
    void PrepareLagoon();
    void LagoonPose(double Dt);
    void DescribeLagoon(FJsonObject& Out) const;
    Lemuria::FGarden Garden;
    Lemuria::FVisitors Visitors;
    UStaticMeshComponent *Animals[Lemuria::FVisitors::Turtle+1]={},*Paddles[2]={};
    UStaticMeshComponent* Cleaner=nullptr;
    UMaterialInstanceDynamic* Stripe=nullptr;
    bool AtReef=false;
    bool PrepareReef();
    void WarmCleaner();
    void DescribeReef(FJsonObject& Out) const;
    void ReefPose(double Dt);
    FDriver Crew;
    Lemuria::FWheelwash Wash;
    TWeakObjectPtr<UTexture2D> Image;
    FTransform FrameAtSea() const;
    FTransform Waterline() const;
    // All these components belong to the pawn, not a second passenger actor.
    UStaticMeshComponent *Shell=nullptr,*Buoy=nullptr,*Rack=nullptr,*Bottle=nullptr,*Demand=nullptr,*Mask=nullptr;
    UStaticMeshComponent* BottleGrip=nullptr;
    UStaticMeshComponent* TabGrip[2]={};
    double BuckleGap[2]={};
    UMaterialInstanceDynamic* HoseSkin=nullptr;
    FVector SocketShift=FVector::ZeroVector;
    void RackPose(const FTransform& Craft);
    void OutfitPose();
    void FittingArm(int32 Id,const FVector& Shoulder,const FTransform& Craft);
    UStaticMeshComponent *Lift=nullptr,*Motor=nullptr,*Prop=nullptr,*Dials[3]={},*Wheel=nullptr,*Throttle=nullptr,*Compass=nullptr;
    UStaticMeshComponent *Board=nullptr,*Arrow=nullptr,*Slate=nullptr,*Box=nullptr,*Lid=nullptr,*Tongues[2]={},*Dial=nullptr,*Camera=nullptr;
    UStaticMeshComponent *HelmHand=nullptr,*Rail[2]={},*Cradle=nullptr,*Spent=nullptr,*Cords=nullptr;
    FTransform DialSeat() const;
    double Roof=0.,Film=0.,OffHold=0.,PreviousYaw=0.,Grip=0.,ArmSpan=0.,HeadGap=0.,Pencil=0.;
    double Stance=90.,Card=0.,Telltale=0.,Turn=0.,TrailPeak=0.,Lifting=0.;
    int32 Uploaded=0;
    bool ToBoat=false,InPreview=false,Released=false,WasAboard=false,Sent=false;
    int32 SeaCheck=0,DeckFoot=0;
    FRotator Enter=FRotator::ZeroRotator;
    FVector RestEye=FVector::ZeroVector,PrevDeck=FVector::ZeroVector;
    FVector FirstSole[2]={},LocalSole[2]={};
    double FirstYaw[2]={};
    // At the bottom of the ladder, heels and hips leave together. Retain
    // the actual last articulated pose rather than just the shoe headings.
    FTransform FreeShoe[2],FreeHip;
    double CastOff=0.,TurnFrom=90.;
    void ChangeTrim();
    Lemuria::FFooting FromDeck;
    double RailGap=0.,CatchGap[2]={},Uncurl[2]={.65,.65};
    Lemuria::FFooting DeckGait;
    void Mechanism();
    void Flood(float Dt);
    void Body(float Dt);
    void HideGrips();
    void Camera26(const FTransform& Craft);
    static FVector AtJoint(const FVector& A,const FVector& B,const FVector& Pole,double Lower,double Upper);
    void Sleeve(int32 Id,UStaticMeshComponent* Hand,const FVector& Shoulder,const FTransform& Target,const FVector& Pole,const FVector& Y);
    void Tread(float Dt,double Yaw);
    const TCHAR* PhaseName() const;
    bool Faces(const FVector& Target,double Dot) const;
    bool PilotOnFoot(float Dt,const FVector& Walk);
};
