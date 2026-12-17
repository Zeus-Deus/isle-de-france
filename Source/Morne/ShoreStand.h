#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ShoreStand.generated.h"

/** An editable, culled patch of one species or wrack type in the saved level. */
UCLASS()
class MORNE_API AShoreStand : public AActor
{
    GENERATED_BODY()
public:
    AShoreStand();
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Shore")
    TObjectPtr<class UHierarchicalInstancedStaticMeshComponent> Plants;
    UFUNCTION(BlueprintCallable, Category="Shore")
    int32 Plant(UStaticMesh* Mesh, const TArray<FTransform>& Instances, float ViewDistance, bool Shadows, bool Traceable, bool Collision);
};
