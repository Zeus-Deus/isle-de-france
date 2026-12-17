"""Contact transfer from moving water to the exposed flanks of a rock.
A surface texel on an emergent sill is physically 'dry' in the depth solver.
Store the displacement to a nearby wet cell with sustained velocity, not
its lighting or instantaneous height. Sample live velocity there during play.
"""
from pathlib import Path
import sys
import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt,maximum_filter
from PIL import Image


def export(d):
    z=np.load(d/'channel-profile.npz');hedge=z['ground'];bed=z['bed']
    packed=cv2.imread(str(d/'T_Channels.png'),-1)
    cells=packed.reshape(32,128,16,512,4).transpose(0,2,1,3,4).reshape(512,128,512,4)
    speed=np.zeros(bed.shape,'f');wet=np.zeros_like(speed)
    for layer in cells:
        u=(layer[:,:,:2].astype('f')-127.5)*(4./255.)
        speed+=np.sum(u*u,axis=2)/len(cells)
        wet+=np.float32((layer[:,:,2].astype('f')-127.5)*(.5/255.)>bed+.009)/len(cells)
    speed=np.sqrt(speed);run=(speed>.168)&(bed<.13)
    dist,ids=distance_transform_edt(~run,return_indices=True)
    row,col=np.indices(run.shape);dx,dy=ids[1]-col,ids[0]-row
    # The resolved toe has an independent survey origin and 8:1 step.
    # Near the centre of a large ledge, exposure decays to zero before
    # clamping can falsely connect the dry crown to water behind it.
    length=np.maximum(.00001,np.hypot(dx,dy));scale=np.minimum(1.,21.45/length)
    origin=np.stack((dx,dy),axis=-1)*scale[:,:,None]
    q=np.clip(np.round(origin*8.),-126,126)
    weight=np.clip(1.-dist*.0625/1.557,0,1.)
    weight*=np.clip((maximum_filter(bed-hedge,5)-.006)/.026,0.,1.)
    # Reconstruct a continuous field except at the watershed between
    # unrelated sides. Pull opposite banks independently in that case.
    values=np.concatenate((q/127.,wet[tuple(ids)][:,:,None],weight[:,:,None]),axis=2).astype('f')
    feather=cv2.resize(values,(4096,1024),interpolation=cv2.INTER_LINEAR)
    sharp=cv2.resize(values,(4096,1024),interpolation=cv2.INTER_NEAREST)
    stripe=np.linalg.norm(feather[:,:,:2]-sharp[:,:,:2],axis=2)
    choose=np.clip((stripe-.044)*16.,0.,1.)
    out=feather+(sharp-feather)*choose[:,:,None]
    out[:,:,:2]=out[:,:,:2]*127.+128.
    out[:,:,2:]*=255.
    out=np.uint8(np.clip(out+.5,0,255));out[out[:,:,3]==0]=[128,128,0,0]
    Image.fromarray(out).save(d/'T_FootingWater.png',compress_level=3)
    print('Nonzero rock perimeter exposure',round(float((out[:,:,3]>0).mean()),4), 'sustained active cells',run.sum())


if __name__=='__main__':export(Path(sys.argv[1]))
