"""At the handover, follow actual feet and forearms rather than the ladder clock."""
from pathlib import Path
import sys,json,csv,numpy as np
from scipy.spatial.transform import Rotation
p=Path(sys.argv[1]);m=json.loads((p/'take.json').read_text());fps=m['rate']
rows=lambda key:list(csv.DictReader((p/(key+'.csv')).open()))
q,r,t,s=map(rows,('launch','route','footing','dive'));assert len(q)==len(r)==len(s)==len(t)//2==m['frames']
f=lambda a,k:np.array([float(i[k])for i in a]);v=lambda a,k:np.stack([f(a,k+x)for x in 'xyz'],1)
boat=Rotation.from_euler('ZYX',np.stack([f(q,'yaw'),-f(q,'pitch'),f(q,'roll')],1));camera=Rotation.from_euler('ZYX',np.stack([f(r,'yaw'),-f(r,'pitch'),-f(r,'roll')],1),degrees=True)
shift=v(q,'')*100-v(r,'eye');focal=1./np.tan(np.deg2rad(f(q,'lens')*.5));problems=[]
climb=lambda key:np.array([i['phase']==key for i in q]);up=climb('boarding');down=climb('overboard');swim=climb('swim');assert (up|down).sum()>fps*8
ankles=v(t,'').reshape(-1,2,3);apart=np.linalg.norm(ankles[:,0,:2]-ankles[:,1,:2],axis=1);span=f(t,'span').reshape(-1,2)
step=np.linalg.norm(np.diff(ankles,axis=0),axis=-1)*fps
print('minimum spacing',round(apart.min(),2),'span',span.min(),span.max(),'speed',round(step.max(),2),'highest at',np.argmax(step)//2)
if np.min(apart)<14.:problems.append('crossed toes')
if span.min()<31 or span.max()>=83.:problems.append('leg reach')
if step.max()>594.:problems.append('hard kick')
# The step off the ladder and the step back onto it are the two sea
# transfers. Crossing the indoor stair is a change of gait, not a boat.
if m['route']=='tideline':
    court=climb('court');assert court.sum()>fps*25
    transitions=np.flatnonzero(court[1:]!=court[:-1]);assert len(transitions)==2
    for i in transitions:assert swim[i] or swim[i+1]
    swim=swim|court
edges=np.flatnonzero(swim[1:]!=swim[:-1]);assert len(edges)==2
assert down[edges[0]] and up[edges[1]+1]
for at in edges:
    print('water handover',at,'speed cm/s',step[at].round(1))
    if np.max(step[at])>238.:problems.append('skipped float pose')
for j,k in enumerate(('left','right')):
    rel=camera.inv().apply(shift+boat.apply(np.array([-52.+(1-2*j)*27.2,-109.,92.0])))
    x,y,z=rel.T;u=.5+focal*.5*y/np.maximum(.05,x);w=.5-focal*(8./9.)*z/np.maximum(.05,x)
    hold=f(q,k+'_rail')>.5;visible=(x>0.)&(u>.03)&(u<.97)&(w>.02)&(w<.98)
    for mask,title in ((up,'boarding'),(down,'leaving')):
        load=np.flatnonzero(hold&mask);h=load[0] if title=='boarding' else load[-1]
        print(k,title,'contact',h,'uv',np.round([u[h],w[h]],3),'in frame',np.sum(visible[load]),'/',len(load))
        if len(load)<fps*.52 or abs(f(q,'bar_gap')[load]).max()>.03:problems.append('unloaded '+k)
        if np.sum(visible[load])<fps*.17:problems.append('out of view '+title+' '+k)
assert not problems,problems
print('Loaded handrails, separate shoes and continuous transfer between swimming and the launch.')
