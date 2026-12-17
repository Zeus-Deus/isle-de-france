"""Small saltation steps should survive a grazing view; no blanket noise.
Quantify unfiltered grains vs coverage-weighted slope of the tiling sand
pockets seen 4–12 m away. A reference is optional for the paired test.
"""
from pathlib import Path
import sys,cv2,numpy as np

def field(d):
    a=cv2.imread(str(d/'T_Crumble.png'),-1);assert a.shape==(2048,2048,4)
    grad=(a[:,:,1:3].astype('f')/255.-.5)*.97
    slope=[]
    for scale in [2,16,32,64]:
        n=2048//scale;g=cv2.resize(grad,(n,n),interpolation=cv2.INTER_AREA)
        slope.append(np.percentile(np.linalg.norm(g,axis=2),[15,50,90,98,99.8]))
    slope=np.asarray(slope);clip=(np.isin(a[:,:,:3],[0,255])).mean()
    print('Local gradient q15,50,90,98,99.8 at 4.5 / 36 / 72 / 144mm, saturation',slope.round(4),round(clip,5))
    return slope,clip,a[:,:,3]

b,clip,grit=field(Path(sys.argv[-1]))
assert b[2,2]>.067 and b[3,2]>.039 and b[1,2]>.105,'medium-scale relief washes out at glancing angle'
assert b[2,0]<.023 and b[3,0]<.017 and b[0,2]<.207 and b[1,4]<.38 and clip<.0035,'carved or noisy everywhere'
if len(sys.argv)==3:
 a,_,ref=field(Path(sys.argv[1]));assert np.array_equal(ref,grit),'moved the actual flecks'
 assert .94<b[0,2]/a[0,2]<1.13 and b[2,2]>1.23*a[2,2],'higher grain gain instead of coherent slumps'
