"""Evaluate the real combined beach relief, not the aperiodic overlay in
isolation. Look for an aliased comb in the directional derivative at 1 cm.
"""
from pathlib import Path
import sys,cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import coast,sand,smooth
from geology import dune
for offset in (0.,-12.5,14.4):
 x,y=np.meshgrid(np.linspace(-4.3,4,832)+offset,np.linspace(3.2,8.2,500)+coast(offset));a=y-coast(x)
 lim=smooth(.6,3,a)*(1.-smooth(7,13,a));q=sand(x,y)+dune(x,y)*lim
 r=np.gradient(q,.01,axis=0);high=r-cv2.GaussianBlur(r,(0,0),6.2);weight=np.outer(np.hanning(len(r)),np.hanning(r.shape[1]))
 spectrum=abs(np.fft.rfft2((high-high.mean())*weight))**2;ratios=np.sort(spectrum.ravel())/spectrum.sum()
 print('Shore x, strongest component and ten highest, slope rms',offset,np.round([ratios[-1],sum(ratios[-10:]),high.std()],5))
 assert ratios[-1]<.05 and ratios[-10:].sum()<.20,'regular crosshatching remains on the dry berm'
 assert .003<high.std()<.04,'improbably flat or stony relief'
