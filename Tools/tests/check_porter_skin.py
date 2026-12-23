"""Tavi is one colour: the painted face and the skin round it agree where they meet.

usage: check_porter_skin.py FITTED_DIR
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

d = Path(sys.argv[1])
with np.load(d/'Tavi.npz') as z:
    z = {k: z[k] for k in z.files}
with Image.open(d/'T_Tavi.png') as im:
    tex = np.asarray(im.convert('RGB'), float)/255
tex = np.where(tex <= .04045, tex/12.92, ((tex+.055)/1.055)**2.4)
uv = z['uv']*2048
skin = z['surface'] == 0
front = skin & (uv < 1012).all(1)
px = np.clip(uv.astype(int), 0, 2047)
# Grain is finer than a vertex: average a small patch, not one texel.
tone = np.mean([tex[np.clip(px[:, 1]+j, 0, 2047), np.clip(px[:, 0]+i, 0, 2047)] for i in range(-6, 7, 3) for j in range(-6, 7, 3)], 0)*z['albedo']
rest = skin & ~front
gap, near = cKDTree(z['p'][front]).query(z['p'][rest])
meet = gap < .0015
assert meet.sum() > 40, ('the charts no longer meet', meet.sum())
a, b = tone[rest][meet], tone[front][near[meet]]
ratio = np.median(a, 0)/np.median(b, 0)
light = np.array([.2126, .7152, .0722])
step = np.log2((a@light)/(b@light))
print('meeting points', meet.sum(), 'rest/face', ratio.round(3), 'light step in stops, median %.2f, worst tenth %.2f' % (np.median(step), np.percentile(abs(step), 90)))
face = np.median(tone[front], 0)
print('face', face.round(3), 'light %.3f' % (face@light))
assert (abs(ratio-1) < .10).all(), ('a mask of another colour', ratio)
assert abs(np.median(step)) < .10 and np.percentile(abs(step), 90) < .45, 'an edge round the face'
assert .07 < face@light < .13 and face[0]/face[1] < 2.6, ('too dark to read, or dyed', face)
print('One skin.')
