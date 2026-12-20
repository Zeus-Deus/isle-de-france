"""A refused branch should end at a real closed door rather than empty air.
Check the deployed core sluice, not a bespoke seal from the missing group.
"""
from pathlib import Path
import sys,re
import numpy as np
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Tools/expedition'))
from assets import load

art=Path(sys.argv[1]);q=(root/'Source/Morne/TideCourt.cpp').read_text()
source=q.split('bool FSkiff::PrepareCourt()',1)[1].split('bool FSkiff::PrepareGarden()',1)[0]
body=source.split('Shelf.Branch.Street=PrepareIntake();',1)[1]
# In each failure case use only what was already required on the way in.
assert 'ShutPort(' in body,'an incomplete shift leaves both archways open onto empty space'
assert 'Mount(TEXT("SM_Sluice")' in source.split('const auto ShutPort=',1)[1]
assert 'Stone.Add(Part)' in source and 'Component:Stone' in q.split('void FSkiff::SetWorks(',1)[1]
assert 'Branch.Street)' in body and 'else' in body
calls=re.findall(r'ShutPort\(([0-9.]+),(-?[0-9.]+),(-?[0-9.]+)\)',body)
assert len(calls)==3,calls
v,t=load(art/'SM_Sluice.bin');plate=v[t,:3].astype(float)
assert np.ptp(plate[:,:,0])<=.55
assert np.isfinite(plate).all() and plate[:,:,2].min()>=-.001
# Shoot oblique rays across the reveals from the public side in the plate
# frame. The first point on each ray is the vertical plane on the centreline.
for row,(cx,cy,yaw,low,high,Z) in zip(calls,[(102.59,-6.32,0.,-.66,.67,2.95),
                                        (102.59,-2.,0.,-.77,.77,2.95),
                                        (98.25,3.54,-90.,-1.07,1.09,2.58)]):
    assert tuple(map(float,row))==(cx,cy,yaw),row
    for slope in (-.48,0.,.48):
        f=plate.copy();f[:,:,1]-=slope*f[:,:,0];a,b,c=f[:,:,1:].transpose(1,0,2)
        u=b-a;w=c-a
        def cross(x,y):return x[...,0]*y[...,1]-x[...,1]*y[...,0]
        d=cross(u,w);good=d< -1.e-12;a,u,w,d=(p[good]for p in (a,u,w,d))
        for z in np.linspace(.303,Z,24):
            at=np.column_stack((np.linspace(low,high,99),np.full(99,z)))[:,None]-a
            s=cross(at,w)/d;r=cross(u,at)/d
            assert np.all(((s>=-1.e-8)&(r>=-1.e-8)&(s+r<=1.00000001)).any(1)),(row,slope,z)
print('Two street arches and one return sealed by the original sluice when their next room is missing.')
