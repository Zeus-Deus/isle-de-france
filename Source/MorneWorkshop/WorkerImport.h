#pragma once

class USkeletalMesh;
class FJsonObject;

// Read both the saved source and the actual built sections.
bool InspectWorker(USkeletalMesh& Mesh,FJsonObject& Report);
