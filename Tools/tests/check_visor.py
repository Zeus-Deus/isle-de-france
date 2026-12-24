"""The mask's rim: one opening, clear in the middle, the same on both sides.

usage: check_visor.py ART
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import label

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root/'Tools/expedition'))
import visor

grey = np.asarray(Image.open(Path(sys.argv[1])/'T_MaskRim.png'))[..., 0]/255
w, h = visor.SIZE
assert grey.shape == (h, w)
assert (abs(grey-grey[:, ::-1]) < .01).all(), 'the mask sits crooked'
tall = round(w*9/16)
worn = grey[(h-tall)//2:(h+tall)//2]
assert worn[tall//4:, w//5:-w//5].max() == 0, 'rubber in front of what the diver is looking at'
print('worn, it covers %.1f%% of the view' % (100*worn.mean()))
assert .04 < worn.mean() < .14, 'unseen, or in the way'
_, n = label(grey < .9)
assert n == 1, ('light through the rubber', n)
code = (root/'Tools/expedition/shaders/visor.hlsl').read_text()
f = np.tan(np.radians(visor.FOV/2))
for v in (2*f, h/w*2*f):
    assert '%.6f' % v in code, ('the shader reads the map at another scale', '%.6f' % v)
graph = (root/'Source/MorneWorkshop/ShoreGraph.cpp').read_text()
assert 'BL_SceneColorAfterTonemapping' in graph
boat = (root/'Source/Morne/Skiff.cpp').read_text()
assert boat.count('Visor(9.);') == 2 and 'Crew.Kit.Phase(3.47,3.95)' in boat, 'the rim does not follow the mask'
