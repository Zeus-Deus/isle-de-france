"""Dress the broken faces below the instruments and the wind-bent lee side.
Do not change the path or its support. Re-sample every new root and toe against
the actual triangulated surface, including those in the middle distance.
"""
from pathlib import Path
import sys,json
import numpy as np
from assets import load
from traverse import Thread
from grove import Field
from pack import layout
from terrain import smooth


def plant(out,bed,source,rock,leaf):
    out.mkdir(exist_ok=False,parents=True)
    t=Thread();g=Field(bed);r=np.random.default_rng(95261);u=r.uniform
    q=json.loads((source/'placement.json').read_text());data={};bounds={}
    for key,folder,num in [('Skarn',rock,7),('Islet',leaf,6)]:
        for i in range(num):
            name=f'SM_{key}{i}';v,_=load(folder/(name+'.bin'))
            bounds[name]=float(np.linalg.norm(v[:,:3],axis=1).max())
    # The salt-exposed apron stays short. Distinguish the sunlit edges of
    # the woods and tall sheltered hollows with different crown profiles.
    for group in q['stands']:
        if not group['mesh'].startswith('SM_Islet') or group['folder']!='Spur':continue
        poses=np.array(group['poses']);x,y,z=poses[:,:3].T*.01
        shelter=.51+.23*np.sin(.037*x-.061*y)+.19*np.sin(.063*x+.019*y)+r.normal(0.,.061,len(x))
        poses[:,6]*=u(.76,1.21,len(x));poses[:,7]*=u(.81,1.17,len(x))
        poses[:,8]*=.69+.67*shelter
        # All growth beyond the walkable strip remains clear of the route.
        sep=t.kd.query(np.c_[x,y])[0]
        poses[:,6:]*=np.minimum(1.,(sep-3.)/(poses[:,6:].max(1)*bounds[group['mesh']]))[:,None]
        group['poses']=poses.round(5).tolist()
    def add(name,xy,h,angles,scale,d):
        rad=max(scale)*bounds[name]
        if d<rad+2.55:return
        x,y=xy;dx=x+154.54;dy=y-796.41;along=-.1834*dx-.983*dy
        if np.hypot(dx,dy)<rad+9.:return
        if along>0. and abs(.983*dx-.1834*dy)<rad+7. and h+rad>247.6-.177*along:return
        # Clear the short outward run and the flight path through the notch.
        if y>700. and abs(dx+.17*dy)<rad+8. and h+rad>244.+.23*dy:return
        data.setdefault(name,[]).append(np.round(np.r_[x*100,y*100,h*100,angles,scale],5).tolist())
    # Parallel and cross-cutting joints with missing sections, not a row of
    # evenly spaced boulders. Offset smaller fallen blocks downslope.
    origins=np.vstack((u([-327.,503.],[89.,797.],(146,2)),u([-251.,617.],[-65.,783.],(112,2)),
        [[-207.,686.],[-85.,696.],[-92.,591.],[-124.,782.],[-134.,674.]]))
    slots=[]
    for x,y in origins:
        phi=u(-.35,.35)+(.25 if r.random()<.65 else 1.52)+.23*np.sin(.031*x+.055*y)
        axis=np.r_[np.cos(phi),np.sin(phi)];width=u(1.71,4.52);n=r.integers(6,15)
        for i in range(n):
            if r.random()<.16:continue
            across=(i/n-.5)*width*n*.66
            point=[x,y]+axis*across+np.r_[r.normal(0,.39),1.27*np.cos(.17*across)+r.normal(0,.74)]
            size=width*u(.55,1.14)*(.82+.18*np.sin(i*1.41));slots.append([*point,phi,size])
            if r.random()<.46:slots.append([*(point+[u(-1.6,1.6),-u(1.7,4.6)]),phi+u(-.51,.72),size*u(.28,.65)])
    slots=np.array(slots);xy=slots[:,:2];h,n=g.surface(xy);distance=t.kd.query(xy)[0]
    for point,z,N,d,(_,_,angle,s) in zip(xy,h,n,distance,slots):
        if not np.isfinite(z) or not .245<N[2]<.999 or z<79.:continue
        exposure=smooth(.19,.62,1.-N[2]);up=u(.53,1.09)+.26*exposure
        scale=[s,u(.43,.88)*s,up*s];yaw=np.rad2deg(angle)+r.normal(0,6.)
        add('SM_Skarn%d'%r.integers(7),point,z-.123*s-.055,[yaw,u(-12.,10.),u(-21.,-4.)],scale,d)
    # Basins green in long, branched strips. Clearings define the rock ribs.
    candidates=np.vstack((u([-355.,435.],[148.,807.],(3240,2)),u([-248.,632.],[-72.,775.],(1094,2))))
    x,y=candidates.T;lane=x+13.*np.sin(.041*y+.025*x)+8.7*np.sin(.096*x-.031*y)-.16*y
    density=.47+.23*np.sin(.073*lane+.27*np.cos(.143*y))+.18*np.sin(.121*lane-.061*y)
    xy=candidates[r.random(len(y))<density];h,n=g.surface(xy);distance=t.kd.query(xy)[0]
    for point,z,N,d in zip(xy,h,n,distance):
        if not np.isfinite(z) or N[2]<.66 or z<55. or d<16.:continue
        x,y=point;lee=.49+.32*np.cos(.043*x+.031*y)+.16*np.sin(.051*x-.072*y)
        height=smooth(85.,225.,z);family=int(r.choice((1,3,4))) if r.random()<lee*.86*(1.-height) else int(r.choice((0,2,5)))
        size=u(.58,1.31)*(1.-.44*height)
        scale=[size,u(.69,1.21)*size,size*u(.51,1.12)*(.76+.42*lee)]
        add('SM_Islet%d'%family,point,z-size*(.49+.53*(1.-N[2])),[r.normal(93.,62.),r.normal(0.,4.),u(-8.,8.)],scale,d)
    for key,poses in data.items():
        q['stands'].append(dict(mesh=key,folder='Ravine',cull=119000,shadow=True,trace=False,collision=False,poses=poses))
    (out/'placement.json').write_text(json.dumps(q,separators=(',',':')))
    layout(out,bed,[out])

if __name__=='__main__':plant(*map(Path,sys.argv[1:]))
