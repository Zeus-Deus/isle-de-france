"""The two relaxed hands shouldn't clamp to a common hip silhouette. Test the
real resting rig through a minute with a time-dependent change of opening.
Demand subtle changes of arm clearance without restless flapping or foot drift.
"""
import os, tempfile, subprocess
from pathlib import Path
import numpy as np
p=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as d:
 f=Path(d)/'rest'
 subprocess.run([os.environ.get('CXX','c++'),'-O2','-Wall','-Werror','-std=c++20','-I',p/'Source/Morne',Path(__file__).with_name('carry.cc'),'-o',f],check=True)
 x=np.loadtxt(subprocess.check_output([f],text=True).splitlines())
 roll,twist,lo,li,ro,ri=x.T
 # Projection at 56 cm from the shoulder to the relaxed wrist. Angles in degrees.
 left,right=560*np.sin(np.deg2rad(np.array([lo+roll*.24, ro-roll*.24])))
 span=left+right
 print('Combined wrist opening (mm) p05/50/95',np.round(np.percentile(span,[5,50,95]),2),'Peak wrist velocity mm/s',np.max(abs(np.diff(span)))*60)
 assert np.ptp(np.percentile(span,[5,95]))>18.,'rigid bilateral wrist span'
 assert min(left.min(),right.min())>24 and max(left.max(),right.max())<82
 assert np.max(abs(np.diff(span)))*60<32 and np.ptp(span)<45
 assert np.ptp(np.percentile(span[194:505],[5,95]))>13.,'hands freeze through the first rest'
