"""A 32 x 16 cm gum-rubber outsole pressing damp sand. Unlike the pre-existing
barefoot trail, this shape is stamped from the runtime player's landing transforms."""
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter
from PIL import Image


def build(d):
    rng=np.random.default_rng(1748); y,x=np.mgrid[:512,:256]; u=(x+.5)/1600-.08;v=.16-(y+.5)/1600
    control=np.array([[-.147,0.,0.],[-.139,.021,-.001],[-.116,.038,.001],[-.061,.04,.004],[-.029,.035,.01],
                      [.005,.038,.012],[.051,.051,.003],[.094,.052,.001],[.127,.037,-.004],[.141,.019,-.009],[.146,0.,-.012]])
    inner=np.clip(v,control[0,0],control[-1,0]);w,c=PchipInterpolator(control[:,0],control[:,1:])(inner).transpose(2,0,1)
    grit=gaussian_filter(rng.normal(size=u.shape),1.2);fine=gaussian_filter(rng.normal(size=u.shape),4.)
    offset=u-c+.0045*grit+.015*fine
    edge=np.minimum(w-abs(offset),np.minimum(v+.147,.146-v))
    def smooth(a,b,p):
        t=np.clip((p-a)/(b-a),0,1);return t*t*(3-2*t)
    contact=smooth(-.004,.008,edge)
    pressure=.36+.43*np.exp(-((v+.106)/.052)**2)+.55*np.exp(-((v-.071)/.053)**2)
    pressure*=1.-.56*np.exp(-((v+.018)/.045)**2-((u+.014)/.043)**2)
    pattern=.5+.5*np.cos((v+.61*abs(offset)+.003*grit)*2*np.pi/.016)
    lugs=smooth(.41,.89,pattern)*smooth(.003,.011,edge)*(1.-smooth(.118,.142,v))
    lip=np.exp(-((edge+.0054)/.0048)**2)*(.73+.2*np.sin(207*v)+.12*np.cos(180*u)+.5*fine)
    margin=smooth(.001,.008,.16-abs(v))*smooth(.001,.007,.08-abs(u))
    mask=np.clip(gaussian_filter(contact+lip,4.3),0.,1.)*margin
    z=gaussian_filter(-.0041*pressure*contact-.00165*lugs*pressure+.0011*lip+.00052*grit*mask,2.1)
    dy,dx=np.gradient(z*margin,1./1600)
    rgba=np.stack([.5-.67*dx,.5-.67*dy,np.clip(-z*191,0,1),mask],axis=2)
    Image.fromarray(np.uint8(np.clip(rgba*255+.5,0,255))).save(Path(d)/'T_Rand.png',compress_level=3)

if __name__=='__main__':
    import sys
    build(sys.argv[1])
