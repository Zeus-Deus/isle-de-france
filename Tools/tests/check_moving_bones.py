"""Intersect decoded garments against ladder volumes in measured, not rest, boat axes."""
from pathlib import Path
import sys,csv,numpy as np
sys.path.insert(0,str(Path(__file__).parents[1]/'expedition'))
from assets import load
p,coast,digits,case=map(Path,sys.argv[1:]);q=list(csv.DictReader((p/'launch.csv').open()))
labels=('lshin','lthigh','rshin','rthigh','lpalm','rpalm','ltongue','rtongue')
assert labels[0]+'_0' in q[0],'no native shin poses'
poses=np.array([[[float(r[k+'_'+str(i)]) for i in range(12)]for k in labels]for r in q]).reshape(len(q),len(labels),4,3)
assert np.isfinite(poses).all()
leg=np.array([i for i,r in enumerate(q) if r['phase'] in ('boarding','ashore') and .05<float(r['tread'])<7.2]);assert len(leg)>62
assert np.abs(np.linalg.det(poses[leg,:4,1:])-1.).max()<.0001
bad=[]
for j,k in enumerate(labels[:4]):
 name=('Shin','Thigh')[j%2]+'Stride'+('Left' if j<2 else '')
 v,_=load(coast/('SM_'+name+'.bin'));pts=v[:,:3].astype(float)*100
 inside=[]
 for i in leg:
    m=poses[i,j];x,y,z=(pts@m[1:]+m[0]).T
    rung=np.minimum.reduce([22.4-np.abs(x+52.),4.06-np.abs(y+119.4),1.5-np.abs((z+55.)%24.-12.),54.8-z,z+44.5])
    stay=np.minimum.reduce([1.48-np.hypot(abs(x+52.)-27.2,y+119.4),69.7-z,z+47.])
    step=np.minimum.reduce([21.-np.abs(x+52.),5.98-np.abs(y+91.2),.86-np.abs(z-65.4)])
    inside.append(np.maximum.reduce([rung,stay,step]).max())
 peak=np.argmax(inside);print(k,'frames',len(leg),'worst frame',leg[peak],'signed inside cm',round(float(inside[peak]),3))
 if inside[peak]>0:bad.append(k)
# Middle finger on the deployed SM_EdgeGrip with its measured uncurl WPO.
v,_=load(digits/'SM_EdgeGrip.bin');x,y,z=v[57704,:3].astype(float)*100
vertices,_=load(case/'SM_CaseTongue.bin');lip=vertices[:,:3]*100;lip=lip[(lip[:,0]<-.87)&(lip[:,2]>7.2)]
lo=lip.min(0);hi=lip.max(0)
for j,side in enumerate(('left','right')):
 f=[i for i,r in enumerate(q)if 0.<float(r[side+'_tab'])<1.];assert len(f)>9
 samples=[]
 for i in f:
    u=v[57704,13]*float(q[i].get(side+'_flex',.65))*1.18
    point=np.array([1.+(x-1)*np.cos(u)-(z-10.8)*np.sin(u),y,10.8+(x-1)*np.sin(u)+(z-10.8)*np.cos(u)])
    palm=poses[i,j+4];catch=poses[i,j+6];pos=(point@palm[1:]+palm[0]-catch[0])@catch[1:].T
    samples.append(np.linalg.norm(pos-np.clip(pos,lo,hi)))
 print(side,'moving finger to measured rubber bounds cm',np.round(np.percentile(samples,[0,50,100]),3))
 if max(samples)>.49:bad.append(side)
assert not bad,bad
