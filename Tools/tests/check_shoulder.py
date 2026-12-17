"""A boulder should be seated in a small pressure trough. Lit sand a
handspan away should keep its old character. Measure the actual projected
boundary, not an arbitrary screen rectangle or an unrelated hero shot.
"""
from pathlib import Path
import sys,json,numpy as np,cv2
from scipy.ndimage import distance_transform_edt
p=Path(sys.argv[1]);plan=json.loads((p/'manifest.json').read_text());m=next(t for t in plan['materials'] if t['name']=='M_Calcite')['blocks'][0]
a=cv2.imread(str(p/'T_StoneBed.png'),-1);assert a.shape==(2048,4096,4)
mask=a[:,:,3].astype('f')/255.;z=cv2.imread(str(p/'T_WetRim.png'),-1);assert z.shape==(1024,4096,4)
# The two atlases both use 128 pixels per metre. Compare the physically
# registered 8 m strip; the stone bed extends .75 m farther seaward.
h=np.load(p/'channel-profile.npz');x,y=h['x'],h['y'];land=h['ground'];relief=h['bed']-land
band=mask[96:1120];v=distance_transform_edt(relief<.025)*.0625
region=band[4::8,4::8];near=(v<.115)&(v>.012)&(land>-.105)&(abs(x)<14.)
far=(v>.155)&(v<.333)&(land>-.105)&(abs(x)<14.)
print('Pressure footprint, median beside shell, mean at palm width, active in entire field',np.round([np.median(region[near]),np.mean(region[far]),np.mean(mask>.14)],5));assert .14<np.median(region[near]) and np.mean(region[far])<.084 and np.mean(mask>.14)<.049,'a handspan from the rock still receives a conspicuous collar'
assert 'shoulderGrains' in m['code'] and 'occluded' in m['code']
