#include "ShoreStand.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"

AShoreStand::AShoreStand()
{
    Plants=CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>(TEXT("Patch"));
    SetRootComponent(Plants);
    Plants->SetMobility(EComponentMobility::Static);
    Plants->SetCanEverAffectNavigation(false);
}

int32 AShoreStand::Plant(UStaticMesh* Mesh,const TArray<FTransform>& Instances,float ViewDistance,bool Shadows,bool Traceable,bool Collision)
{
    if (!Mesh || Instances.IsEmpty()) return 0;
    Plants->Modify();
    Plants->ClearInstances();
    Plants->SetStaticMesh(Mesh);
    Plants->SetCollisionProfileName(Collision ? TEXT("BlockAll") : TEXT("NoCollision"));
    Plants->SetCollisionEnabled(Collision ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
    Plants->SetCastShadow(Shadows);
    Plants->SetVisibleInRayTracing(Traceable);
    Plants->bAffectDistanceFieldLighting=Traceable;
    Plants->SetCullDistances(int32(ViewDistance*.86f),int32(ViewDistance));
    Plants->bAutoRebuildTreeOnInstanceChanges=false;
    Plants->AddInstances(Instances,false,true,false);
    Plants->bAutoRebuildTreeOnInstanceChanges=true;
    Plants->BuildTreeIfOutdated(false,true);
    return Plants->GetInstanceCount();
}
