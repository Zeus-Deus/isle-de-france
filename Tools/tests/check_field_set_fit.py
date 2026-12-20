"""Check the book grip against the fitted, moving reader. Independent projection in camera centimetres."""
from pathlib import Path
import sys,re
import numpy as np

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/expedition'))
from assets import load
src=(root/'Source/Morne/Fieldwork.cpp').read_text()
p=Path(sys.argv[1]);reader=load(p/'SM_FieldSet.bin')[0];hand=load(p/'SM_PacketHand.bin')[0]
points=reader[:,:3].astype(float)*100
hand=hand[:,:3]*100+[0,.58,-1.47]
# In the grip the thumb curves around from outside, past the face and both
# edges of the resilient surround. Sample the full swing about the binding.
def vector(name):
    m=re.search(r'const FVector '+name+r'\(([-.\d]+),([-.\d]+),([-.\d]+)\);',src)
    return np.array([float(v)for v in m.groups()]) if m else np.zeros(3)
mount=vector('Cradle');hinge=vector('Hinge')
for angle in np.linspace(0,1.51,65):
    c,s=np.cos(angle),np.sin(angle)
    local=(hand-mount-hinge)@np.array([[c,-s,0],[s,c,0],[0,0,1]])+hinge
    x,y,z=local.T
    # Union of two attached shells, inset past the rounding radii.
    conflict=((x> -1.40)&(x<-.53)&(y>.99)&(y<14.02)&(z>-8.90)&(z<9.44))
    assert not conflict.any(),('thumb through case',round(angle,3),conflict.sum())
screen=points[reader[:,13]>1.9]+mount
for focus in [0.,1.]:
    for bob in [-1,1]:
        for roll in (-1,1):
            p,y,r=np.deg2rad([-6.5+.283*bob,-3.2,1.4+.29*roll])
            ci,cy,cr=np.cos([p,y,r]);si,sy,sr=np.sin([p,y,r])
            R=np.array([[ci*cy,ci*sy,si],[sr*si*cy-cr*sy,sr*si*sy+cr*cy,-sr*ci],[-(cr*si*cy+sr*sy),cy*sr-cr*si*sy,cr*ci]])
            origin=np.array([34-1.6*focus,-7.51+.21*bob,.28+.136*bob])+vector('ReadBias')
            a=screen@R+origin
            uv=.5+a[:,[1,2]]*[1,-16/9]/(2*np.tan(np.deg2rad(56-4*focus)*.5)*a[:,:1])
            assert np.min(uv)>.045 and np.max(uv)<.955,(focus,uv.min(0),uv.max(0))
            assert np.ptp(uv[:,1])>.72 and abs(np.mean(uv[:,0])-.5)<.027
print('Right thumb stays clear over the hinge sweep; whole panel fits normal and close view at 16:9.')
