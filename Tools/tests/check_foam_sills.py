"""Native sheet rim survey. Round-trip the vertical collar used to feed
breaking wavelets. Compare a selection of known rocks with calm water and
keep the air front clear of the deep lagoon. No circular foam billboard.
"""
from pathlib import Path
import sys,numpy as np,cv2
p=Path(sys.argv[1]);assert (p/'T_WetRim.png').is_file(),'no rock elevation field'
a=cv2.imread(str(p/'T_WetRim.png'),-1);assert a.shape==(1024,4096,4)
h=(a[:,:,2].astype('f')/255.-.5)*.8;coverage=a[:,:,3].astype('f')/255.;z=np.load(p/'channel-profile.npz');x,y=z['x'],z['y'];i=((x+16)*128).astype(int);j=((y+5.25)*128).astype(int);u=h[j[:,None],i[None,:]];c=coverage[j[:,None],i[None,:]]
relief=z['bed']-z['ground'];peak=(relief>.173)&(z['bed']>.125)&(z['ground']<.16);low=(relief<.004)&(z['ground']<-.11)
print('Median crest and offshore distance-mask fractions',np.median(u[peak]),np.mean(c[peak]>.3),np.mean(c[low]>.3));assert np.median(u[peak])>.091 and np.mean(c[peak]>.3)>.86 and np.mean(c[low]>.3)<.085
r=coverage[350:800,1270:2550];print('Bare entrance coverage and gradient variation',np.mean(r>.7),np.std(np.diff(r,axis=0)));assert np.mean(r>.7)<.18
assert np.std(a[:,:,0])>7 and np.std(a[:,:,1])>7
