#pragma once
#include "CoreMinimal.h"
#include "WindStand.h"

class UStaticMeshComponent;
class FJsonObject;

// Removable drying machinery. Damage here must not close the market walk,
// leave an unsupported basket in the air or let a missing fan make noise.
struct FWindWorks
{
    bool Mount(TFunctionRef<UStaticMeshComponent*(const TCHAR*)> Piece,const FTransform& Frame);
    bool Ready() const {return Parts.Num()==Lemuria::FWindStand::Count;}
    void Draw(const Lemuria::FWindRig& Rig,const FTransform& Frame);
    void Hide();
    void Describe(FJsonObject& Out,const FTransform& Frame,const FVector& Eye,
                  TFunctionRef<bool(FVector)> InFrame) const;
private:
    TArray<UStaticMeshComponent*> Parts;
    Lemuria::FWindRig Last{};
    bool Visible=false;
};
