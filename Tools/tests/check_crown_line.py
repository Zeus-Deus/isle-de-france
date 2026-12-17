"""A broken plateau, not a row of summits. Test the apparent skyline of the
whole west massif on production positions, not a contour painted into its sky.
Preserve the surveyed summit height separately from a projecting rim.
"""
from pathlib import Path
import sys, numpy as np
out=Path(sys.argv[1])
pp=np.vstack([np.load(out/('SM_Brabant'+k+'.npz'))['p']for k in ('North','South')]);x,y,z=pp.T
assert 552<z.max()<562
for origin in (0,-23,27):
 a=np.rad2deg(np.arctan2(origin-x,y));e=np.rad2deg(np.arctan2(z-1.6,np.hypot(x-origin,y)))
 angles=np.arange(-27,3,.25)+np.rad2deg(np.arctan2(origin,930))
 s=np.array([e[np.abs(a-az)<.23].max()for az in angles])
 width=np.sum(s>s.max()-.9)*.25;rough=np.std(np.diff(s,2))
 print('Eye x, crest degrees, high rim width, plateau spread, breakup',origin,np.round([s.max(),width,np.std(s),rough],3))
 assert 26.4<s.max()<27.85 and width>8.6 and np.std(s)<.833,'pointed crown instead of broad steps'
 assert .063<rough<.269,'flat or damaged rim'
