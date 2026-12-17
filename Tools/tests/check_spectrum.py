"""A closed, dispersive wave train, not a static smeared normal texture.
Verify phase closure, decorrelation and consistent slope, focusing and energy.
"""
from pathlib import Path
import sys,cv2,numpy as np
p=Path(sys.argv[1]);assert (p/'T_Blades.png').is_file(), 'no spectral water data'
a=cv2.imread(str(p/'T_Blades.png'),cv2.IMREAD_UNCHANGED);assert a.shape==(4096,4096,4)
b=a.reshape(16,256,16,256,4).transpose(0,2,1,3,4).reshape(256,256,256,4)
assert np.array_equal(b[:,:8],b[:,240:248]) and np.array_equal(b[:,:,248:],b[:,:,8:16])
assert np.array_equal(b[:,248:],b[:,8:16]) and np.array_equal(b[:,:,:8],b[:,:,240:248])
core=b[:,8:248,8:248];h=(core[:,:,:,0].astype('f')/255.-.5)*.10
energy=((core[:,:,:,3].astype('f')/255.)*2.9)**2
sx=(core[:,:,:,2].astype('f')/255.-.5)*.76;sy=(core[:,:,:,1].astype('f')/255.-.5)*.76
print('RMS height in mm, slope x/y, irradiance mean / sigma / p99:',np.round([1000*h.std(),sx.std(),sy.std(),energy.mean(),energy.std(),np.percentile(energy,99)],5))
assert 3<h.std()*1000<16 and .024<sx.std()<.125 and .041<sy.std()<.127 and .74<sy.std()/sx.std()<1.72
assert .955<energy.mean()<1.04 and .27<energy.std()<1.82 and np.percentile(energy,99)>2.24
for axis,s in [(1,sy),(2,sx)]:
 g=(np.roll(h,-1,axis)-np.roll(h,1,axis))*(.5*240/3.)
 assert np.corrcoef(s[::16].ravel(),g[::16].ravel())[0,1]>.935,'normal and elevation detached'
for v in [h,energy]:
 diff=np.mean(abs(np.roll(v,1,0)-v),axis=(1,2));print('per-frame avg delta and seam',diff.mean(),diff[0]);assert .65<diff[0]/np.mean(diff)<1.46
 assert np.mean(abs(np.roll(v,49,0)-v))>diff.mean()*1.14
# Reconstruct the travelling frequencies directly from the packed texture.
k=np.fft.fftfreq(240)*240*2*np.pi/3.;r=np.hypot(*np.meshgrid(k,k));f=np.fft.fftfreq(256)*32
s=np.fft.fftn(h,axes=(0,1,2));dom=np.abs(f[np.argmax(abs(s),axis=0)])
valid=(r>6.)&(r<72.)&(np.max(abs(s),axis=0)>6.)
expected=np.sqrt((9.81*r+.000073*r**3)*np.tanh(.63*r))/(2.*np.pi)
print('resolved modes, 95th percentile error (Hz):',valid.sum(),np.percentile(abs(expected[valid]-dom[valid]),95))
assert valid.sum()>950 and np.percentile(abs(expected[valid]-dom[valid]),95)<.066
