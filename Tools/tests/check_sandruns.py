"""Bare patches and broken phase must coexist with visible ripple relief.
Measure the re-exported actual triangles at much finer intervals, not a UV tile.
"""
from pathlib import Path
import sys,numpy as np
from scipy.ndimage import gaussian_filter1d
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'coast'))
from terrain import coast
from tideline import Ground
g=Ground(Path(sys.argv[1]));x=np.arange(-35.,35.,.097)[:,None];off=np.linspace(2.15,5.75,361)[None,:];y=coast(x)-off;s=g.height(x,y)
r=s-gaussian_filter1d(s,8.5,axis=1);f=np.fft.rfftfreq(len(off[0]),.01);p=np.abs(np.fft.rfft(r*np.hanning(r.shape[1])))**2
A=r[:,16:-15].reshape(len(x),-1,33).std(2);corr=np.array([np.median(np.sum(r[:,:-j]*r[:,j:],axis=1)/np.maximum(1e-14,np.sum(r*r,axis=1))) for j in range(13,23)])
print('RMS mm by 33 cm cells (p05/50/95), failed trains, peak repeat',np.round(np.percentile(A*1000,[5,50,95]),3),round(np.mean(A<.0009),4),round(corr.max(),4))
assert .12<np.mean(A<.0009)<.35 and .00145<np.median(A)<.0026,'no smooth troughs or all ripples smeared'
assert corr.max()<.61 and np.percentile(A,99)<.0054,'parallel bands or implausibly deep ridges'
