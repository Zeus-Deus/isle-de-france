"""Keep the hull's forcing paired to the same chart as wave displacement."""
from pathlib import Path
import sys,struct
from PIL import Image
import numpy as np
source,field=map(Path,sys.argv[1:]);assert field.is_file(),'no physical wave map'
q=np.asarray(Image.open(source/'T_Sounding.png'))
raw=field.read_bytes();assert struct.unpack_from('<4siiII',raw)==(b'CAP1',-800,-1056,1088,1120)
# The chart is R/G: optical thickness proxy and crest energy. Not a depth sounder.
assert raw[20:]==np.ascontiguousarray(q[736:1856,1248:2336,:2]).tobytes()
print('Crest and attenuation pairs match the whole operating area.')
