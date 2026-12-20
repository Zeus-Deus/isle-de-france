#pragma once
#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "ShoreWorkshop.generated.h"

class USkeletalMesh;

/** Editor-only import path. The cooked game does not depend on the authoring workspace. */
UCLASS()
class MORNEWORKSHOP_API UShoreWorkshop : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()
public:
    UFUNCTION(BlueprintCallable, Category="Le Morne|Workshop")
    static UStaticMesh* BuildMesh(const FString& Name, const FString& File, UMaterialInterface* Material, bool Nanite, bool Collision);

    /** A first import produces a mesh and a separate, named skeleton. */
    UFUNCTION(BlueprintCallable, Category="Le Morne|Workshop")
    static USkeletalMesh* BuildWorker(const FString& Name, const FString& File, UMaterialInterface* Material);

    UFUNCTION(BlueprintCallable, Category="Le Morne|Workshop")
    static UTexture2D* BuildTexture(const FString& Name, const FString& File, const FString& Mode);

    UFUNCTION(BlueprintCallable, Category="Le Morne|Workshop")
    static UMaterial* BuildMaterial(const FString& Specification);

    /** Read original MeshDescription, not the decimated ray-tracing proxy. */
    UFUNCTION(BlueprintCallable, Category="Le Morne|Workshop")
    static FString InspectSource(UObject* Asset);

    UFUNCTION(BlueprintCallable, Category="Le Morne|Workshop")
    static int32 Drain();
};
