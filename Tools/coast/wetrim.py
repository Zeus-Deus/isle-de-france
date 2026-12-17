"""Project actual coastal rock triangles into a small material field.
Height and a 2D boundary normal at 7.8125 mm intervals guide the thin foam
fringe. The coarse 2D solve supplies air and momentum; this only refines
the sub-grid bathymetry. It cannot generate a static white rock border.
"""
from pathlib import Path
import sys,json
import numpy as np
import numba as nb
from scipy.spatial.transform import Rotation
from scipy.ndimage import distance_transform_edt,gaussian_filter
from PIL import Image
from tideline import Ground


@nb.njit
def project(points,triangles,top):
    ny,nx=top.shape
    for k in range(len(triangles)):
        a,b,c=triangles[k];x,y,z=points[a]
        x1,y1,z1=points[b];x2,y2,z2=points[c]
        u=x1-x;v=y1-y;s=x2-x;t=y2-y
        det=u*t-s*v
        if abs(det)<.00001:continue
        l=max(0,int(np.ceil(min(x,x1,x2))));r=min(nx-1,int(np.floor(max(x,x1,x2))))
        bottom=max(0,int(np.ceil(min(y,y1,y2))));upper=min(ny-1,int(np.floor(max(y,y1,y2))))
        if r<l or upper<bottom:continue
        for i in range(bottom,upper+1):
            for j in range(l,r+1):
                f=(t*(j-x)-s*(i-y))/det;g=(u*(i-y)-v*(j-x))/det
                if f>=-.00001 and g>=-.00001 and f+g<=1.00001:
                    top[i,j]=max(top[i,j],z+f*(z1-z)+g*(z2-z))


def chart(d):
    d=Path(d);poses=json.loads((d/'placement.json').read_text())['stands']
    h=Ground(d).height;top=np.full((1024,4096),-10.,'f');hedge=np.empty_like(top);count=0
    for stand in poses:
        name=stand['mesh']
        if not name.startswith(('SM_Basalt','SM_Reef','SM_Ledge')):continue
        f=d/(name+'.bin');_,n,nt,_=map(int,np.fromfile(f,'<u4',4))
        vertices=np.memmap(f,'<f4',mode='r',offset=16,shape=(n,18))[:,:3]
        tri=np.memmap(f,'<u4',mode='r',offset=16+72*n,shape=(nt,3))
        for px,py,pz,yaw,pitch,roll,sx,sy,sz in stand['poses']:
            if abs(px)>4000 or py>1800 or py<-2600:continue
            v=Rotation.from_euler('ZYX',[yaw,-pitch,-roll],degrees=True).apply(vertices*[sx,sy,sz])
            v+=np.array([px,py,pz])*.01
            v[:,:2]=(v[:,:2]+[16.,5.25])*128.-.5
            if np.any(v[:,:2].max(0)<0) or np.any(v[:,:2].min(0)>[4096,1024]):continue
            project(v,tri,top);count+=1
    for iy in range(0,1024,32):
        x,y=np.meshgrid((np.arange(4096)+.5)/128.-16.,(np.arange(32)+iy+.5)/128.-5.25)
        hedge[iy:iy+32]=h(x,y)
    buried=top<hedge+.009
    outside,ids=distance_transform_edt(buried,return_indices=True)
    # Fetch the nearest rim. A low ledge under a foot of water should not
    # be splashed on a calm day. A higher rock behind the bevel can still
    # redirect a jet; dilate over a short *physical* distance, not per face.
    import cv2
    rim=cv2.dilate(top,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(19,19)))
    z=rim[tuple(ids)]
    signed=outside-distance_transform_edt(~buried)
    dy,dx=np.gradient(gaussian_filter(signed.astype('f'),2.37,mode='nearest'))
    length=np.maximum(.02,np.hypot(dx,dy))
    amount=np.clip(1.-outside/54.,0.,1.);strength=np.clip(amount*3.,0.,1.)
    rgba=np.stack((.5+z/.8,.5+.5*strength*dx/length,.5+.5*strength*dy/length,amount),axis=2)
    Image.fromarray(np.uint8(np.clip(rgba,0.,1.)*255.+.5)).save(d/'T_WetRim.png',compress_level=2)
    print('Local sills',count,'meshes, exposed fraction',np.round(np.mean(~buried),4))


if __name__=='__main__':chart(Path(sys.argv[1]))
