"""A patch of draining bubbles; not a photograph of foam.

Each periodic cell is a domain bounded by films between adjacent bubbles.
Thin films persist on short-lived turbulent mottles at the front; the water
material stretches and transports them using signed swash flow. Two scales
keep bright rims identifiable at walking distance without a pile of sprites.
"""
from pathlib import Path
import sys
import cv2
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from PIL import Image

N=2048

def periodic(rng,scale,stretch=1.):
    z=rng.standard_normal((N,N),dtype='f')
    z=gaussian_filter(z,(scale,scale*stretch),mode='wrap',truncate=3.)
    return (z-z.mean())/z.std()


def films(rng,x,y,count,width):
    # The second-nearest distance gives a smooth function of film thickness
    # on either side of an edge. A periodic tree avoids stretched seams.
    seeds=rng.uniform(0.,N,(count,2));tree=cKDTree(seeds,boxsize=N)
    result=np.empty_like(x)
    for i in range(0,N,64):
        query=np.stack((x[i:i+64],y[i:i+64]),axis=2).reshape(-1,2)%N
        d=tree.query(query,k=2,workers=3)[0];gap=(d[:,1]-d[:,0]).reshape(64,N)
        result[i:i+64]=np.exp(-.5*(gap/width)**2)
    return result


def build(d):
    rng=np.random.default_rng(41387);cv2.setNumThreads(3)
    y,x=np.mgrid[:N,:N].astype('f')
    x+=5.2*periodic(rng,17.)+1.3*periodic(rng,7.3)
    y+=5.8*periodic(rng,23.)+1.7*periodic(rng,5.1)
    webs=films(rng,x,y,2940,2.38)
    tiny=films(rng,x,y,22571,1.52)
    aeration=.5+.153*periodic(rng,35.,1.34)+.138*periodic(rng,11.)+.084*periodic(rng,4.35)
    crest=.5+.162*periodic(rng,16.3,2.8)+.11*periodic(rng,6.6,1.51)+.047*periodic(rng,1.83)
    q=np.stack((webs,tiny,aeration,crest),axis=2)
    Image.fromarray(np.uint8(np.clip(q,0.,1.)*255.+.5)).save(d/'T_Rafts.png',compress_level=2)
    print('Film coverage over 60%, two scales',np.mean(q[:,:,:2]>.60,axis=(0,1)))

if __name__=='__main__':build(Path(sys.argv[1]))
