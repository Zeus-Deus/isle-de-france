"""Plant a dry west-facing copse on the triangles that will carry the player's feet.
Pair branch and leaf transforms. Keep small spontaneous clearings, stagger the
canopy across bends and leave the sight line to the outer reef open at the brow.
"""
from pathlib import Path
import sys,json
import numpy as np
from scipy.spatial import cKDTree
from assets import load
from traverse import Thread
from pack import layout

class Field:
    def __init__(self,bed):
        data=json.loads((bed/'manifest.json').read_text());self.q=[]
        for item in data['meshes']:
            if not item['name'].startswith('SM_SpurBed'):continue
            v,t=load(bed/item['file']);tri=v[t,:3].astype(float)
            self.q.append((tri[:,:,1].min(),tri[:,:,1].max(),cKDTree(tri[:,:,:2].mean(1)),tri))
    def surface(self,points):
        points=np.asarray(points);hits=np.full(len(points),-np.inf);normal=np.zeros((len(points),3))
        def det(x,y):return x[:,:,0]*y[:,:,1]-x[:,:,1]*y[:,:,0]
        for lo,hi,tree,tri in self.q:
            k=np.flatnonzero((points[:,1]>=lo)&(points[:,1]<=hi))
            for i in range(0,len(k),3500):
                order=k[i:i+3500]
                for count in (12,160):
                    if not len(order):break
                    group=points[order];index=tree.query(group,k=count)[1];a,b,c=np.moveaxis(tri[index],2,0);b=b-a;c=c-a
                    delta=group[:,None,:]-a[:,:,:2];den=det(b,c);u=det(delta,c)/den;v=det(b,delta)/den
                    ok=(u>=-.00001)&(v>=-.00001)&(u+v<=1.00001)
                    x,y=np.nonzero(ok);p=order[x]
                    hits[p]=a[x,y,2]+u[x,y]*b[x,y,2]+v[x,y]*c[x,y,2]
                    n=np.cross(b[x,y],c[x,y]);normal[p]=n/np.linalg.norm(n,axis=-1)[:,None]
                    order=order[~ok.any(1)]
        return hits,normal

class Landscape:
    def __init__(self,bed,seed=139971):
        self.route=Thread();self.bed=bed;self.field=Field(bed);self.rng=np.random.default_rng(seed)
        self.sets={};self.roots=[];self.occupied={};self.samples=[]
    def add(self,name,at,yaw,scale=1.,pitch=0.,roll=0.,cull=83.,shadow=True,trace=False,collide=False,radius=0.):
        assert np.isfinite(at).all(),(name,at)
        k=(name,int(cull*100),bool(shadow),bool(trace),bool(collide));row=list(np.round(np.r_[np.array(at)*100,yaw,pitch,roll,np.broadcast_to(scale,(3,))],5))
        self.sets.setdefault(k,[]).append(row)
        if radius>0:self.roots.append([at[0],at[1],radius])
    def reserve(self,xy,r):
        x,y=np.floor(xy/4).astype(int)
        for a in range(x-2,x+3):
            for b in range(y-2,y+3):
                for p,R in self.occupied.get((a,b),()):
                    if (xy[0]-p[0])**2+(xy[1]-p[1])**2<(r+R)**2:return False
        self.occupied.setdefault((x,y),[]).append((xy.copy(),r));return True
    def marks(self):
        t=self.route;r=self.rng
        idx=np.argmin(abs(t.plan[:,1]-24.));x,y=t.plan[idx];gate=t.d[idx,:2];h,n=self.field.surface([[x,y]])
        self.add('SM_FieldGate',[x,y,h[0]-.009],np.degrees(np.arctan2(gate[1],gate[0])),trace=True,cull=164)
        for a in (1.,-1.):
            for s in np.linspace(1.08,2.4,6):self.roots.append([*(t.plan[idx]+a*s*t.right[idx]),.103])
        for u in np.linspace(.22,1.9,8):self.roots.append([*(t.plan[idx]+u*gate-1.11*t.right[idx]),.08])
        # Signs at the inside of selected bends. Ties on forked wood mark
        # the stretches where the old survey stakes have rotted through.
        targets=[15.35,27.7,44.,62.,82.,107.,127.,153.,182.,215.,240.,265.,296.,319.,349.,384.,413.,441.,468.]
        for a,b in t.pitches:
            targets.extend([t.s[a]-4.75,t.s[b]+3.13])
        while targets[-1]<t.s[-1]-22:targets.append(targets[-1]+r.uniform(19.,33.))
        times=[]
        for x,y in zip(targets,targets[1:]):
            times.extend(np.linspace(x,y,max(1,int(np.ceil((y-x)/32.))),endpoint=False))
        times.append(targets[-1]);self.signs=[]
        for j,s in enumerate(times):
            k=np.searchsorted(t.s,s);side=1 if (j%3==0 or r.random()<.36)else -1
            if k>=len(t.s)-12 or t.belay[k] or np.min(abs(t.s[t.pitches]-s))<2.6:continue
            if j==0:side=-1
            m=t.plan[k]+side*t.right[k]*r.uniform(1.02,1.51);h,n=self.field.surface(m[None]);yaw=np.degrees(np.arctan2(t.d[k,1],t.d[k,0]))+r.uniform(-23.,23.)
            self.reserve(m,.5);self.add('SM_TrailTie' if side<0 else 'SM_TrailFork',[*m,h[0]-.037],yaw,r.uniform(.91,1.1),r.uniform(-5.,5.),r.uniform(-5.,5.),cull=82.,trace=True,radius=.156)
            self.signs.append(m)
    def canopy(self):
        t=self.route;r=self.rng
        # Side-to-side irregularity opens the view at the wash, the basalt
        # steps, each blind corner and the last twenty metres of the crown.
        for close,count in [(True,2700),(False,7600)]:
            s=r.uniform(22.,t.s[-1]-13.,count);k=np.searchsorted(t.s,s);d=r.uniform(2.35,10.5,count) if close else r.uniform(8.7,69.,count)
            m=t.plan[k]+r.choice([-1,1],count)[:,None]*t.right[k]*d[:,None]+r.normal(0.,2.8,(count,2))
            d,i=t.kd.query(m);station=t.s[i];shelter=.48+.31*np.sin(.043*station+.16*m[:,0])+.22*np.cos(.17*m[:,0]-.31*m[:,1])
            density=np.clip(1.-(station-406)/813.,.07,1.)*(.235+.795*shelter)
            view=(abs(m[:,0]+154.54)<38.)&(m[:,1]>729.)&(m[:,1]<799.)
            mask=(d>(2.46 if close else 9.5))&(m[:,1]>27.5)&(station<1290.)&(t.gully[i]<.24)&(r.random(count)<density)&~view
            m=m[mask];d=d[mask];i=i[mask];h,n=self.field.surface(m)
            for xy,depth,k,z,normal in zip(m,d,i,h,n):
                if normal[2]<( .847 if close else .72) or not np.isfinite(z):continue
                if (abs(t.s[k]-225.)<11.5 and depth<19.) or (depth<3.4 and t.s[k]>840):continue
                if close and depth<7. and min(abs(t.s[k]-s)for s in (41.,95.,328.,397.,705.,855.))<4.2:continue
                scale=r.uniform(.84,1.54) if close else r.uniform(.74,1.78)
                if scale<.98 and depth<4.:continue
                if depth<2.32*scale or not self.reserve(xy,scale*r.uniform(1.125,2.15)):continue
                family=int(r.choice([0,1,2,3])) if close else int(r.choice([4,5]));yaw=r.uniform(41.,172.)
                if depth<6. and scale>=.98 and r.random()<.54:
                    v=t.plan[k]-xy;yaw=np.degrees(np.arctan2(v[1],v[0]))+r.uniform(-60.,60.)
                pitch,roll=r.uniform(-4.2,4.2,2);burial=.045+.37*np.linalg.norm(normal[:2]);base=[*xy,z-burial]
                radius=(.44 if family in (0,1,3) else .34)*scale
                for part in ('Wood','Leaf'):
                    self.add(f'SM_Copse{family}'+part,base,yaw,scale,pitch,roll,cull=91 if close else 172,shadow=True,trace=close and part=='Wood',radius=radius if part=='Wood' else 0)
    def write(self,out):
        out.mkdir(exist_ok=True,parents=True);sets=[]
        for k,poses in self.sets.items():
            key,cull,shadow,trace,collision=k
            sets.append(dict(mesh=key,folder='Spur',cull=cull,shadow=shadow,trace=trace,collision=collision,poses=poses))
            print(key,len(poses),flush=True)
        (out/'placement.json').write_text(json.dumps(dict(solids=[],stands=sets,clearing=self.roots),separators=(',',':')))
        layout(out,self.bed,[out])

if __name__=='__main__':
    out,bed=map(Path,sys.argv[1:3]);land=Landscape(bed);land.marks();land.canopy();land.write(out)
