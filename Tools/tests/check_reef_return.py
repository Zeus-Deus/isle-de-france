"""A fringing reef must curl into the bay, not stop at an atlas border."""
from pathlib import Path
import sys,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d
p=Path(sys.argv[1]);img=np.array(Image.open(p/'T_Sounding.png').convert('RGB')).astype(float)/255.;depth=img[...,0]**2*29.
# From the high tripod the north return used to form two straight edges.
x,y=2048,1792;rows=np.arange(-401,117,6);area=depth[y+rows,x+1131:x+2010];sel=gaussian_filter1d(area,8,axis=1)<17.
edge=1131+np.array([np.flatnonzero(i)[-1]if i.any()else 0 for i in sel]);std=float(np.std(edge));print('North bank m: 10,50,90 / SD',np.percentile(edge,[10,50,90]),round(std,2))
assert np.ptp(edge)>185 and std>49 and np.max(edge)<1972,'rectangular reef shelf'
assert np.quantile(abs(np.diff(edge)),.91)<65,'ripped contour'
