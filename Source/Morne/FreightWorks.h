#pragma once
#include "CoreMinimal.h"
#include "BrakeRig.h"

class FJsonObject;
class UPointLightComponent;
class UStaticMeshComponent;
struct FIntakeCrew;

// A single optional bay: its flights, shaft and brake either all mount or
// both holes in the intake are plated over. The clock lives in FFilterRun.
struct FFreightWorks
{
    using FPiece=TFunctionRef<UStaticMeshComponent*(const TCHAR*)>;
    bool Mount(FPiece Piece,const FTransform& Frame);
    bool OpenRow(FPiece Piece,const FTransform& Frame);
    void DisplayRow(bool Show);
    bool RowFloor(const FTransform& Frame) const;
    bool RowLight(const FVector& Eye) const;
    UStaticMeshComponent* Round() const {return RowShown?Bread:nullptr;}
    UStaticMeshComponent* LoosePiece() const {return RowShown?Fruit:nullptr;}
    bool Seal(FPiece Piece,const FTransform& Frame);
    void Clear();
    void Hide();
    void Draw(const Lemuria::FBrakeRig& Rig,const FTransform& Frame);
    void Describe(FJsonObject& Out,const FIntakeCrew& Crew,const FTransform& Frame,
                  const FVector& Eye,TFunctionRef<bool(FVector)> InFrame) const;
private:
    TArray<UStaticMeshComponent*> Pieces;
    TArray<UStaticMeshComponent*> RowPieces,Flags;
    TArray<UPointLightComponent*> Lamps;
    UStaticMeshComponent *Closed=nullptr,*Bread=nullptr,*Fruit=nullptr;
    bool RowShown=false;
    void ClearRow();
    UStaticMeshComponent *Bed=nullptr,*Rings=nullptr,*Wheel=nullptr,*Shoe=nullptr;
    UStaticMeshComponent *Left=nullptr,*Right=nullptr,*Fork=nullptr,*Hatch=nullptr;
    bool Visible=false;
    UStaticMeshComponent* Add(FPiece Piece,const TCHAR* Name,const TCHAR* Material,const FTransform& Frame);
};
