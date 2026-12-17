"""Unlit foam morphology. Packed, periodically warped cell walls, small
inclusions, film drainage and the fraction of surviving cells. One tile
represents about 0.94 m. No illumination or sun direction lives in this data.
"""
from pathlib import Path
import sys
import cv2
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates
from PIL import Image


def membranes(d):
    n=2048; rng=np.random.default_rng(601715);cv2.setNumThreads(3)
    y,x=np.indices((n,n),dtype='f')/n
    def noise(k):
        knots=rng.standard_normal((k,k)).astype('f')
        a=map_coordinates(knots,(y*k,x*k),order=3,mode='grid-wrap');return a/a.std()
    def warped():return .0067*noise(13)+.0023*noise(32)+.00074*noise(64)+.00025*noise(175)
    points=np.stack(((x+warped())%1.,(y+warped())%1.),axis=-1)
    def cells(count):
        centers=rng.random((count,2));tree=cKDTree(centers,boxsize=1.)
        dist=np.empty((n,n,2),'f');idx=np.empty((n,n),'i')
        for i in range(0,n,128):
            v,u=tree.query(points[i:i+128],k=2,workers=4)
            dist[i:i+128]=v*n;idx[i:i+128]=u[:,:,0]
        return dist[:,:,0],(dist[:,:,1]-dist[:,:,0])*.5,idx
    pad,margin,key=cells(6230);pin,filament,dot=cells(32513)
    # Closed polygonal bubbles round off under surface tension. Keep dark
    # openings and irregular thicker Plateau borders at the vertices.
    lifetime=rng.uniform(size=6230).astype('f')[key];r=np.clip(.53+.21*noise(9)+.16*noise(24)+.089*noise(97),0.,1.)
    width=.81+.73*r+.16*noise(41)
    wall=np.exp(-np.square(margin/np.maximum(width,.53)))
    tiny=np.clip(1.-(abs(pin-1.44)-.42)*1.73,0.,1.)
    sparse=np.exp(-np.square(filament/.95));lace=np.maximum(wall,tiny*(.08+.91*r))
    foam=cv2.GaussianBlur(np.maximum(tiny,sparse*.85),(3,3),.52,borderType=cv2.BORDER_REFLECT_101)
    thinned=np.clip(.49+.224*noise(6)+.16*noise(15)+.132*noise(37)+.067*noise(98),0.,1.)
    film=np.clip(.44*r+.33*thinned+.32*lifetime+.081*noise(49),0.,1.)
    tex=np.stack((lace,foam,thinned,film),axis=2)
    Image.fromarray(np.uint8(np.clip(tex*255.+.5,0,255))).save(Path(d)/'T_WetLace.png',compress_level=3)
    print('Wet lace: mean and SD',np.round([tex.mean((0,1)),tex.std((0,1))],4))


if __name__=='__main__':membranes(Path(sys.argv[1]))
