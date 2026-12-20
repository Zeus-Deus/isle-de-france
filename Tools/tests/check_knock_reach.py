"""A seated finger is insufficient if the wrist is folded back behind it.
Compare the straight and bent arm at the usable positions on both desks.
"""
from pathlib import Path
import sys,re,numpy as np
from scipy.spatial.transform import Rotation
s=Path(__file__).resolve().parents[2]/'Source/Morne'
source=(s/'Knock.h').read_text()
def constant(key):
    m=re.search(r'constexpr FPoint '+key+r'\{([-.,0-9]+)\}',source);assert m,key
    return np.fromstring(m.group(1),sep=',')
angle=re.search(r'constexpr double PadPitch=([.0-9]+);',source)
pitch=float(angle.group(1))if angle else 0.
tilt=Rotation.from_euler('y',22,degrees=True).as_matrix()
seat=tilt@Rotation.from_euler('y',90-pitch,degrees=True).as_matrix()
pin=tilt@constant('Pin')+[10564.,0.,148.5]
tip=constant('Tip')*[1,-1,1]
wrist=pin-seat@tip
peak=0.
for x in (10494.,10501.,10512.,10520.,10523.):
    shoulder=np.array([x+2.9,-19.67,171.]);span=wrist-shoulder
    d=np.linalg.norm(span);assert 24.<d<58.
    reach=span/d
    angle=np.arccos(np.clip(seat[:,2]@reach,-1,1))
    cone=np.arccos((27.5**2-32.4**2+d*d)/(2.*27.5*d))
    peak=max(peak,np.rad2deg(abs(angle-cone)))
print('minimum necessary peak wrist bend in degrees',round(peak,3),'pitch',pitch)
assert peak<28.,'full-length arms cannot knock without a sharply bent wrist'
