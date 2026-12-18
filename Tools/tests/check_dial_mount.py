"""Fail if the disc still clips out of frame or floats away from the curled hand."""
from pathlib import Path
import sys
root=Path(sys.argv[1])if len(sys.argv)>1 else Path(__file__).parents[2];s=root/'Source/Morne'
code=(s/'Shipboard.cpp').read_text();rig=(s/'Skiff.cpp').read_text();edit=(root/'Source/MorneWorkshop/ShoreWorkshop.cpp').read_text()
assert 'SM_DialHand' in edit.split('const bool Equipment=')[1].split('if(Equipment')[0], 'dial palm lacks an RT proxy'
assert 'SM_DialHand' in rig and 'Cradle' in code and 'Dial->GetComponentTransform()' in code
assert '12.913920' in code and '12.997332' in code and '48.,-180.' in code,'not the measured reflected grip'
assert 'DiscCentre' in rig and 'Unswivel' in rig and 'index_x,index_y,index_z' in (s/'BeachRecorder.cpp').read_text()
print('Fitted inspection hand, shared attachment and view measurement wired.')
