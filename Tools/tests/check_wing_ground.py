"""Verify shader inputs and camera targets for a playable frame. No real coordinates."""
from pathlib import Path
import sys,json,numpy as np,math
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).parents[1]/'expedition'))
from assets import load
from grove import Field

bed,flight,forest,coast=map(Path,sys.argv[1:]);field=Field(bed)
# Tripod B has a 44 cm collision exclusion radius. Vane stays outside the
# 1.26 m strip used for the last steps. The small sack sits on real rock.
anchor=np.array([-154.54,796.41]);exit=np.array([-153.45,794.50]);at=np.array([-153.6,797.63]);vane=np.array([-152.27,797.15]);pack=np.array([-152.69,796.9])
for m,xy,yaw in [('Bag',pack,-82.),('Pole',vane,87.)]:
 v,_=load(flight/('SM_Sail'+m+'.bin'));t=np.deg2rad(yaw);basis=np.array([[np.cos(t),np.sin(t)],[-np.sin(t),np.cos(t)]])
 p=xy+v[:,:2]@basis;h0=field.surface(xy[None])[0][0];root=v[:,2]<(.016 if m=='Bag' else -.09);vertices=np.c_[p[root],h0+v[root,2]]
 z=field.surface(vertices[:,:2])[0];gap=vertices[:,2]-z
 print(m,'h XY gap mm percentiles',round(h0,3),xy,np.round(np.percentile(gap*1000,[0,20,50,80,100]),1));assert np.isfinite(gap).all()
 assert np.min(np.linalg.norm(p-anchor,axis=1))>.85
 if m=='Bag':assert np.min(gap)<.01 and np.max(gap)<.075 and np.min(gap)>-.045
 else:assert np.max(gap)<-.045
line=np.linspace(at,exit,164);measured,n=field.surface(line);d=np.linalg.norm(np.diff(line,axis=0),axis=1)
print('run grade / last 0.30 m fall',np.round(np.percentile(np.diff(measured)/d,[0,50,100]),3),round(measured[-1]-measured[-16],2));assert abs(measured[-1]-246.19)<.08
for prop in (anchor,vane,pack):print('clearance',np.linalg.norm(line-prop,axis=1).min());assert np.linalg.norm(line-prop,axis=1).min()>.72
q=json.loads((forest/'placement.json').read_text());routes=[]
for g in q['stands']:
 p=np.array(g['poses']);close=cKDTree(line).query(p[:,:2]*.01)[0]<.95
 if close.any():routes.extend((g['mesh'],[round(v,3)for v in [*i[:3]*.01,*i[6:]]])for i in p[close])
print('apron inventory',routes)
v,t=load(coast/'SM_Contact.bin');samples=np.linspace([41.,3.55],[43.,5.1],81);h=v[cKDTree(v[:,:2]).query(samples)[1],2];assert h.min()>.10 and h.max()<.64
print('landing height range',h.min(),h.max())
