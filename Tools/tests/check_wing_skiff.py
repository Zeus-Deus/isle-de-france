"""One segment of a real final approach must not cross the moving boat.
Test the seat envelope against the exact shell, appendages, helm, binnacle
and motor in its original moored state. Do not waive manual detours.
"""
from pathlib import Path
import sys,numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).parents[1]/'expedition'))
from assets import load
import launch
kit,legs=map(Path,sys.argv[1:3]);x,y,r=map(float,sys.argv[3:]);r=np.deg2rad(r)
c,s=np.cos(r),np.sin(r);R=np.array([[c,-s,0],[s,c,0],[0,0,1.]])
gear=[]
for m,at in [('SM_LaunchFit',[0,0,0]),('SM_Launch',[0,0,0]),*launch.MOUNTS.items(),('SM_RunningBoard',[.752,.025,1.558])]:
    v,f=load(kit/(m+'.bin'));gear.append(v[:,:3]+at)
k=cKDTree(np.vstack(gear));cases=[]
for f in sorted(legs.glob('leg-*.csv')):
    h=np.genfromtxt(f,names=True,delimiter=',');w=np.c_[h['x'],h['y'],h['z']];q=(w-[x,y,0])@R
    z=q[(np.abs(q[:,0])<7)&(np.abs(q[:,1])<7)&(q[:,2]<5)]
    if len(z)>1:
        swept=np.vstack([z[:-1]*(1.-u)+z[1:]*u for u in np.linspace(0,1,7)])
        d=min(k.query(swept+[0,0,a])[0].min() for a in (0.,.32,.56,1.05,1.58))
        cases.append((round(float(d),5),f.name))
    else:cases.append((9.,f.name))
print('Legs',len(cases),'least seat-to-kit distances m',sorted(cases)[:4]);assert len(cases)>=19 and min(cases)[0]>.94,'skiff inside the final approach reserve'
