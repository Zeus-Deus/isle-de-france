#pragma once
#include "CoreMinimal.h"
#include "ProofWindow.h"

class UMaterialInstanceDynamic;
class UStaticMeshComponent;

// A loose copy would give a false reading. The plate, the two fixed pulls
// and the small roll form a single optional kit; the street does not need it.
struct FProofWorks
{
    bool Mount(TFunctionRef<UStaticMeshComponent*(const TCHAR*)> Piece,const FTransform& Room);
    bool Ready() const {return Page!=nullptr;}
    void Hide();
    void Draw(double Angle,const Lemuria::FPressRoll& Roll);
    bool Aligned(double Angle) const;
    bool Legible(const Lemuria::FPressRoll& Roll) const;
    double Angle() const;
    const UStaticMeshComponent* Target(bool Bench) const {return Bench?Latch:Paper;}
    FVector Centre() const;
    double Mark() const;
private:
    TArray<UStaticMeshComponent*> Pieces;
    UStaticMeshComponent *Bed=nullptr,*Pulls=nullptr,*Hinge=nullptr,*Plate=nullptr,*Latch=nullptr,*Paper=nullptr,*Legs=nullptr;
    UMaterialInstanceDynamic* Page=nullptr;
    FTransform Base,Stop,Window,Floor;
    bool Shown=false;
    double Last=-1.;
    FTransform Rotated(double Degrees) const;
};
