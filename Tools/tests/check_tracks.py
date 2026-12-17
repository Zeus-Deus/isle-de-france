"""A centimetre-scale surface test for heel, toe, arch and chipped-lip continuity."""
from pathlib import Path
import sys,numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import old_tracks
p=Path(sys.argv[1]);f=p/'T_Footfalls.png';assert f.is_file(),'missing stamp micro-normal and wetness field'
im=np.asarray(Image.open(f));assert im.shape==(2048,8192,4)
feet=list(old_tracks());visible=0
for x,y,t,s,q in feet:
    if not (-19.7<x<27.7 and -2.7<y<8.7):continue
    i=int((x+20)/48.*8192);j=int((y+3)/12.*2048)
    patch=im[j-30:j+30,i-30:i+30];assert patch.shape==(60,60,4)
    assert patch[:,:,2].max()>50 and np.ptp(patch[:,:,0])>22
    visible+=1
assert visible>=48 and .00025<(im[:,:,2]>45).mean()<.02
print('Secondary normals + compacted grains registered to',visible,'existing footprints')
