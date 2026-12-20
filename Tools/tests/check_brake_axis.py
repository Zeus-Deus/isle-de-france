"""Check the real head bearing, including spokes in motion, not only the brake pad."""
from pathlib import Path
import sys
import numpy as np
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).parent.resolve()))
from check_neri_contact import Tree,mesh


def check(iron):
    bits={};bad={}
    for tag in ('Wheel','Tray','Rings','Frame','Line','Shoe','Fork'):
        v,f=mesh(iron/('SM_Freight'+tag+'.bin'));p=v[:,:3].astype(float)
        bits[tag]=(p,f)
        a,b,c=p[f].transpose(1,0,2);n=np.cross(b-a,c-a)
        back=(np.einsum('ijk,ik->ij',v[f,3:6],n)<=0.).any(1)
        if back.any():bad[tag]=int(back.sum())
    x=np.array([105.959,6.30,2.50]);p,f=bits['Frame'];points=p[f]-x
    # The bush turns about a stationary pin inside its bore. Test the
    # outer drum, rim and spokes; the pin and the turning hub share an axis.
    mask=(points.min(1)<[.075,.38,.38]).all(1)&(points.max(1)>[-.16,-.38,-.38]).all(1)
    hold=Tree(p,f[mask]);v,t=bits['Wheel'];radius=np.linalg.norm(v[t,1:],axis=-1)
    sweep=Tree(v,t[radius.min(1)>.069]);hit=[]
    for i in range(120):
        sweep.move(Rotation.from_rotvec([2*np.pi*i/120.,0,0]).apply(v)+x)
        count,a,b=sweep.against(hold)
        if count:hit.append((i,count,hold.p[hold.t[b]].mean(0).round(5)))
    print('wrong corners',bad,'wheel obstructions',len(hit),hit[:2],flush=True)
    assert not bad and not hit
    assert len(hold.t)>120 and len(sweep.t)>1800
    print('Working head clears one full turn, all seven surfaces front facing.')


if __name__=='__main__':check(Path(sys.argv[-1]))
