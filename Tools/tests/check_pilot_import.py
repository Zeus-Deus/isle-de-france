"""Keep the original contact beach's precision and mesh budget in the expedition."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
x=(root/'Source/MorneWorkshop/ShoreWorkshop.cpp').read_text()
granularity=x.split('Surface.PositionPrecision=4;')[0].rsplit('if (Nanite',1)[1]
assert 'SM_Strand' in granularity and 'SM_Beach' in granularity,'expedition beach lost original Nanite precision'
for key in ('SM_Fluke','SM_RunningBoard','SM_Launch','SM_Sail','SM_Case','SM_Chelonia','SM_Garden','SM_HelmHand','SM_RailHand','SM_DialHand','SM_DepthBody','SM_Sounding','SM_TorchHand','SM_DiverTorch','SM_ScullHand','SM_Returns','SM_DryGarden','SM_Ornata'):
    assert key in x.split('const bool Equipment=')[1].split('if(Equipment')[0],key+' bypasses the residency policy'
print('Same Nanite shore precision, extended resident proxy policy. Check the reopened data separately.')
