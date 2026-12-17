"""Rasterise the relief of the same two old trails into a 5.86 mm detail field.
Not a screen decal: the mesh carries heel/arch relief, this adds the finer toes and lip.
"""
from pathlib import Path
import sys,numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
from terrain import old_tracks,footfall


def build(d):
    n=2048; pitch=12./n; trails=np.empty((n,n*4,4),'u1');trails[:]=[128,128,0,0]
    r=np.random.default_rng(43315)
    for x,y,a,s,q in old_tracks():
        u=round((x+20.)/pitch);v=round((y+3.)/pitch)
        if u<40 or u>=4*n-40 or v<40 or v>=n-40:continue
        iy,ix=np.mgrid[v-36:v+37,u-36:u+37]; dx=(ix+.5)*pitch-x-20;dy=(iy+.5)*pitch-y-3
        ripple=gaussian_filter(r.normal(size=dx.shape),1.1);ripple/=ripple.std()
        xlocal=dx*np.cos(a)+dy*np.sin(a)+.0023*ripple
        ylocal=dy*np.cos(a)-dx*np.sin(a)+.0017*np.roll(ripple,8,1)
        height=footfall(xlocal,ylocal,s)*q
        cover=np.clip(gaussian_filter(abs(height),3.)*210.,0.,1.)
        height+=.00092*ripple*cover
        # A low-frequency stamp carries the principal hollow in the mesh.
        # Rounded toe impressions ~2 texels in radius merge if their entire
        # area is filtered again. Redistribute the topmost displaced layer
        # into the inter-digital saddles, preserving the filled outer rim.
        height=gaussian_filter(height,.69)
        toe_x=.66*(dx*np.cos(a)+dy*np.sin(a))+.34*xlocal
        toe_y=(.66*(dy*np.cos(a)-dx*np.sin(a))+.34*ylocal)*s
        pads=np.zeros_like(height);banks=np.zeros_like(height)
        for i,(tx,ty,sz) in enumerate(((.110,-.032,.014),(.112,-.008,.011),(.105,.011,.010),(.097,.029,.009),(.088,.044,.008))):
            rad=((toe_x-tx)/(.956*sz))**2+((toe_y-ty)/(.675*sz))**2
            cut=np.exp(-rad**1.14)*(.87+.16*np.cos(i*1.72+x))
            pads=np.maximum(pads,cut)
            banks=np.maximum(banks,np.exp(-((np.sqrt(rad)-1.21)/.57)**2))
        rake=np.exp(-((toe_x+.018)/.037)**2-((toe_y+.022)/.019)**2)
        height+=q*(.00125*rake+(.00226*banks-.00387*pads))
        compaction=np.clip(-height*92,0,1)
        gy,gx=np.gradient(height-gaussian_filter(height,2.1)*.8,pitch)
        # The large hollow fills faster than its millimetre contact detail;
        # preserve the granular lip of the palest, oldest steps at 8 bits.
        gain=.66+.16*np.clip((.56-q)/.18,0.,1.)
        field=np.stack((.5-gain*gx,.5+gain*gy,compaction,cover),axis=-1)
        trails[iy,ix]=np.uint8(np.clip(field*255+.5,0,255))
    Image.fromarray(trails).save(Path(d)/'T_Footfalls.png',compress_level=4)

if __name__=='__main__':build(sys.argv[1])
