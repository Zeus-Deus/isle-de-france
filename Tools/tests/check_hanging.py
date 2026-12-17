"""Arms hang from the moving clavicles. Both forearms mustn't translate
as one rigid block: the relaxed limb hangs closer to gravity than its joint.
Check the entire old standing interval plus the opposite transfer of weight.
"""
from pathlib import Path
import subprocess,sys, tempfile,os
import numpy as np
base=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as d:
 exe=Path(d)/'balance'
 subprocess.run([os.environ.get('CXX','c++'),'-O2','-Wall','-Werror','-std=c++20','-I',base/'Source/Morne',Path(__file__).with_name('carry.cc'),'-o',exe],check=True)
 t=np.loadtxt(subprocess.check_output([exe],text=True).splitlines())
 roll,turn,le,_,ri,_=t.T
 # Average roll of the resting two sleeves. With local Z down, a negative
 # angle when the torso is positive displaces the cuffs with the head.
 arm=(le-ri)*.5+roll*.24
 for a in (slice(194,505),slice(None)):
  slope=np.polyfit(roll[a],arm[a],1)[0];print('Upper limb follows shoulder, gain:',round(slope,3))
  assert .04 < slope < .60,'both hands counter-rotate the wrong way for a hanging sleeve'
