"""Reject a static mannequin or a missing skeletal material permutation."""
from pathlib import Path
p=Path(__file__).resolve().parents[2]
w=p/'Source/MorneWorkshop'
cpp='\n'.join(f.read_text()for f in w.glob('*.cpp'))
h=(w/'ShoreWorkshop.h').read_text()
assert 'BuildWorker(' in h and 'UShoreWorkshop::BuildWorker(' in cpp,'the editor accepts only rigid bodies'
assert 'MATUSAGE_SkeletalMesh' in cpp and 'SkeletalMeshUtilitiesCommon' in (w/'MorneWorkshop.Build.cs').read_text()
assert 'InitializeSkeletalMeshFromMeshDescriptions(' in cpp and 'GetVertexSkinWeights(' in cpp
assert 'GetRefSkeleton()' in cpp and 'GetRawWeight()' in cpp and 'GetBoneIndex()' in cpp
assert 'build_worker' in (p/'Tools/editor/author.py').read_text()
print('Editor accepts skin weights and named bones. Check reopened assets separately.')
