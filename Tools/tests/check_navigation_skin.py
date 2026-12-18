"""An expedition uses one continuous surface, without swapping West Shore on disk."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2]
w=(root/'Source/Morne/BeachWalker.cpp').read_text();f=(root/'Source/Morne/Fieldwork.cpp').read_text()
assert 'SM_Strand' in w and 'SM_SeaBay' in w,'still drawing the obsolete offshore shoal and coarse skin'
assert 'SM_SeaCrossing' in f and 'SM_Swell' in f
assert 'if(Expedition' in w and 'SM_Beach' in w and 'SM_Contact' in w
assert 'SetMaterial(0,W.Water)' in f,'the offshore grid must share the same live wave and wake parameters'
print('Surface routing found; inspect both water and ground in-engine.')
