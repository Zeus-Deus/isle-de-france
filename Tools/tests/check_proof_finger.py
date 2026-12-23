"""Check the loaded diver pad against both installed nickel heads in metres.
Pass a full room library and the fitted player hand directory. Work in the one
slanted plane of the head, not an axis-aligned box in world space.
"""
from pathlib import Path
import sys,re
import numpy as np
from scipy.spatial.transform import Rotation

root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'Tools/expedition'),str(root/'Tools/tests')]
from assets import load
from check_hearth_fit import distances


def run(art,player):
    knock=(root/'Source/Morne/Knock.h').read_text()
    strip=(root/'Source/Morne/ProofBench.h').read_text()
    tip,pin=[np.fromstring(re.search('constexpr FPoint '+name+r'\{([-.,0-9]+)\}',knock)[1],sep=',')*.01 for name in ('Tip','Pin')]
    angle=float(re.search(r'constexpr double PadPitch=([.0-9]+);',knock)[1])
    hand,_=load(player/'SM_ScullHand.bin')
    delta=Rotation.from_euler('y',90.-angle,degrees=True).apply((hand[:,:3].astype(float)-tip)*[1.,-1.,1.])
    assert delta[:,0].max()<.00003
    for part in ('Carbon','ProofLatch'):
        v,idx=load(art/('SM_'+part+'.bin'));front=v[idx,:3].astype(float)
        if part=='ProofLatch':pin[1]=float(re.search(r',Pin=([-0-9.]+);',strip)[1])
        skin=delta+pin
        # First surface reached by a ray from the visitor along the plate
        # normal, including the thin slot rims. Do not ignore penetrations.
        tri=front[(front[:,:,0].min(axis=1)<.01)&(front[:,:,1].min(axis=1)<pin[1]+.072)]
        pts=skin[skin[:,0]>pin[0]-.008]
        gaps=np.array([min(distances(tri,a,a+[1.,0.,0.]),default=np.inf)for a in pts])
        touch=pts[gaps<.0009];assert len(touch)>=8
        assert -.00002<=gaps.min()<.00025,(part,gaps.min())
        assert np.max(np.linalg.norm(touch[:,1:]-pin[1:],axis=1))<.0064,'other fingers press the surround'
        assert np.max(skin[skin[:,1]>pin[1]+.012,0])<-.0164
        print(part,len(touch),'points on pin; gap mm',round(float(gaps.min()*1000),4))


if __name__=='__main__':run(*map(Path,sys.argv[1:]))
