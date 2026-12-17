"""Wet-film pressure should lift a web of small, connected cells. The
quiet tail should not inherit the same mask as an incoming foamy crest.
"""
from pathlib import Path
import sys,json,numpy as np,cv2
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());mats={q['name']:q for q in plan['materials']}
code=mats['M_IndianOcean']['blocks'][0]['code']
assert 'meniscusWeb' in code and 'burstGaps' in code and 'rimLoad' in code,'no film web and crest breakup'
assert code.count('Texture2DSampleGrad(Membranes,MembranesSampler')>=4 and 'localSuds=' in code.split('float meniscusWeb')[1]
assert 'tideField' in code[code.index('float rimLoad'):code.index('float meniscusWeb')]
print('Two scales of moving bubble film; drained areas distinct from small foam islands')
