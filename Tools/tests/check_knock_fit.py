"""Check the existing mirrored diver hand against the seated left contact.
The front slot, its surrounding pin and the paper have different depths.
"""
from pathlib import Path
import sys,re
import numpy as np
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/expedition'))
from assets import load
roll,palm=map(Path,sys.argv[1:3])
plate,faces=load(roll/'SM_Carbon.bin');hand,_=load(palm/'SM_ScullHand.bin')
source=root/'Source/Morne/Knock.h'
assert source.is_file(),'the register can answer without a hand'
text=source.read_text()
def constant(key):
    m=re.search(r'constexpr FPoint '+key+r'\{([-.,0-9]+)\}',text);assert m,key
    return np.fromstring(m.group(1),sep=',')
# Local Z of the mirrored, open hand goes into the page; the thumb points
# inboard. The contact is on the left nickel screw, not on the printed word.
tip=constant('Tip');pin=constant('Pin')
pitch=np.deg2rad(float(re.search(r'constexpr double PadPitch=([.0-9]+);',text).group(1)))
c,s=np.cos(pitch),np.sin(pitch)
p=(hand[:,:3].astype(float)*100-tip)*[1.,-1.,1.]
contact=p@np.array([[s,0.,-c],[0.,1.,0.],[c,0.,s]])+pin
front=plate[:,:3].astype(float)*100
support=hand[:,0]*s+hand[:,2]*c
assert np.linalg.norm(tip-hand[support.argmax(),:3]*100)<.003
assert abs(pin[1]+26.3)<.03 and abs(pin[2])<.03
# Independent short rays through the pin, shaft, raised slot and paper.
# Only skin points near the front can touch. Keep box and far-side controls.
tri=front[faces];close=tri[(tri[:,:,1].min(1)<-21.)&(tri[:,:,0].min(1)<-.3)&(abs(tri[:,:,2]).min(1)<6.)]
a,b,c=close.transpose((1,0,2));u,v=b-a,c-a
det=u[:,1]*v[:,2]-v[:,1]*u[:,2]
active=abs(det)>1.e-10
a,u,v,det=(part[active] for part in (a,u,v,det))
q=contact[contact[:,0]>-1.76];mins=[];seen=[]
for points in np.array_split(q,max(1,len(q)//64)):
    delta=points[:,None,:]-a
    i=(delta[:,:,1]*v[:,2]-delta[:,:,2]*v[:,1])/det
    j=(delta[:,:,2]*u[:,1]-delta[:,:,1]*u[:,2])/det
    hit=(i>=0)&(j>=0)&(i+j<=1.)
    d=np.where(hit,a[:,0]+i*u[:,0]+j*v[:,0],np.inf).min(1)-points[:,0]
    mins.extend(d);seen.extend(points[d<.09])
gap=10*min(mins)
assert -.02<=gap<.25,('gap mm',gap)
assert len(seen)>=8 and np.max(np.linalg.norm(np.asarray(seen)[:,1:]-pin[1:],axis=1))<.64
assert not ((contact[:,1]>-25.10)&(contact[:,0]>-1.64)).any()
assert (contact[:,0]<-1.).all()
print(len(seen),'points on pin; gap mm',round(gap,4),'fingertips clear of paper')
