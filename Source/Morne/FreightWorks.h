#pragma once
#include "CoreMinimal.h"
#include "BrakeRig.h"

class FJsonObject;
class UStaticMeshComponent;
struct FIntakeCrew;

// A single optional bay: its flights, shaft and brake either all mount or
// both holes in the intake are plated over. The clock lives in FFilterRun.
struct FFreightWorks
{
    using FPiece=TFunctionRef<UStaticMeshComponent*(const TCHAR*)>;
    bool Mount(FPiece Piece,const FTransform& Frame);
    bool Seal(FPiece Piece,const FTransform& Frame);
    void Hide();
    void Draw(const Lemuria::FBrakeRig& Rig,const FTransform& Frame);
    void Describe(FJsonObject& Out,const FIntakeCrew& Crew,const FTransform& Frame,
                  const FVector& Eye,TFunctionRef<bool(FVector)> InFrame) const;
private:
    TArray<UStaticMeshComponent*> Pieces;
    UStaticMeshComponent *Bed=nullptr,*Rings=nullptr,*Wheel=nullptr,*Shoe=nullptr;
    UStaticMeshComponent *Left=nullptr,*Right=nullptr,*Fork=nullptr,*Hatch=nullptr;
    bool Visible=false;
    void Clear();
    UStaticMeshComponent* Add(FPiece Piece,const TCHAR* Name,const TCHAR* Material,const FTransform& Frame);
};
