"""Timed rock diffraction, over a captured local bed. A static strip or a 1D
lookup copied along x must fail. Read both the flow artifact and the encoded bytes.
"""
from pathlib import Path
import sys,json,numpy as np,cv2
p=Path(sys.argv[1]);assert (p/'T_Channels.png').exists(),'missing directed swash chart'
f=np.load(p/'channel-profile.npz');x,y,bed,ground,period=[f[k]for k in ('x','y','bed','ground','period')];assert period==24.
assert bed.shape==ground.shape==(128,512) and np.allclose(np.diff(x),.0625) and np.allclose(np.diff(y),.0625)
a=cv2.imread(str(p/'T_Channels.png'),-1);assert a.shape==(4096,8192,4) and a.dtype==np.uint8
# 512 times, bottom-up in the world, ordinary top-first PNG rows in UE.
a=a.reshape(32,128,16,512,4).transpose(0,2,1,3,4).reshape(512,128,512,4)
eta=(a[:,:,:,2].astype('f')/255.-.5)*.5
u=(a[:,:,:,1].astype('f')/255.-.5)*4.;v=(a[:,:,:,0].astype('f')/255.-.5)*4.;foam=a[:,:,:,3].astype('f')/255.
xx,yy=np.meshgrid(x,y);flat=(ground>-.168)&(ground<.018)&(abs(xx)<5.4);wall=(bed-ground>.07)&(abs(xx)<14.4);assert wall.sum()>300 and np.mean(wall[flat])<.08
from scipy.ndimage import distance_transform_edt
r=distance_transform_edt(~wall)*.0625;apron=(r>.04)&(r<.49)&(ground<.08)&(ground>-.21)&(abs(xx)<14.2)
assert apron.sum()>100
wet=eta[:,flat]>bed[flat]+.01;print('Shallow velocity p90 abs x, y (m/s)',np.round([np.percentile(abs(s[:,flat][wet]),90)for s in (u,v)],3));print('Rocks, wet apron area, foam mean / temporal sd',wall.sum(),apron.sum(),round(float(foam[:,apron].mean()),3),round(float(foam[:,apron].std(0).mean()),3))
assert np.percentile(abs(v[:,flat][wet]),90)>.16 and np.percentile(abs(u[:,apron]),92)>.083,'no moving cross-current'
assert .015<foam[:,apron].mean()<.81 and foam[:,apron].std(0).mean()>.035,'no surge memory near the uneven sill'
assert np.percentile(eta[:,flat].std(0),60)>.012 and eta[:,:,209:290].std()>.024
jumps=np.mean(np.abs(np.diff(eta[:,flat],axis=0)),1);jump=np.mean(abs(eta[0,flat]-eta[-1,flat]));print('Surface time seam mm, ordinary p50/99 mm',round(float(jump*1000),3),np.round(1000*np.percentile(jumps,[50,99]),3));assert jump<1.46*np.percentile(jumps,99)
# Wet extent at the centre of multiple along-shore strips.
wet=(eta>bed[None]+.004);reach=np.max(np.where(wet,yy[None],-8.),axis=1);sel=(abs(x)<5.4);reach=reach[:,sel];sigma=np.std(reach,axis=0);p50=np.median(sigma);assert .082<p50<.86
print('Central tread run-up range p05/50/95 m',np.round(np.percentile(np.ptp(reach,axis=0),[5,50,95]),3));assert np.median(np.ptp(reach,axis=0))>.49
assert np.std(reach-reach.mean(0)-reach.mean(1)[:,None])>.036,'single rigid wave curtain'
