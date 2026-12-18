"""Contact-driven outcrops, succession and forest floor for the whole west spur.
Every placement queries the final triangles. Scales and offsets in metres.
"""
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import cKDTree
from grove import Landscape
from assets import load
from terrain import coast,smooth


def align(normal,yaw):
    # Inverse of FRotator(yaw, pitch, roll), local Z maps to hit normal.
    a=np.deg2rad(yaw);x,y,z=normal
    return -np.rad2deg(np.arctan2(np.cos(a)*x+np.sin(a)*y,z)),np.rad2deg(np.arcsin(np.clip(np.cos(a)*y-np.sin(a)*x,-1.,1.)))


def cover(field):
    # A distant second canopy continues down to the belt of real filao.
    # No tree card can intersect the human-size traverse or the high rig.
    r=field.rng;t=field.route
    points=r.uniform([-790.,31.],[725.,825.],(13400,2));x,y=points.T
    thicket=.58+.16*np.sin(.028*x+.013*y)+.19*np.sin(.021*x-.043*y)+.11*np.sin(.058*x+.071*y)
    u,i=t.kd.query(points);mask=(u>23.)&(y>coast(x)+28.)&~((abs(x+154.)<46.)&(y>652.))
    mask&=(r.random(len(y))<thicket*(1.-.72*smooth(456.,801.,y)))
    # Retain low, salt-scorched clearings and a sunny gap on the survey track.
    mask&=~(((x+61.)**2*.46+(y-134.)**2<34.**2)|((x+154.)**2*.61+(y-185.)**2<22.**2))
    mask&=(y>93.)|((abs(x)>35.)&(abs(x)<600.))
    points=points[mask];h,n=field.field.surface(points)
    for xy,z,normal in zip(points,h,n):
        if normal[2]<.643 or z<.57 or not np.isfinite(z):continue
        size=r.uniform(.71,1.58)*(.97-.31*smooth(93.,253.,z))
        field.add('SM_Islet%d'%r.integers(4),[*xy,z-.53*size-.39*(1.-normal[2])],r.uniform(-164.,174.),size,cull=1630.,shadow=False)


class Habitat:
    def __init__(self,bed,habitat,cliffs,canopy):
        self.f=Landscape(bed);self.t=self.f.route;self.r=self.f.rng;self.lib={}
        for path,types in [(habitat,['Pad','Bell','Tussock']),(cliffs,['Skarn']),(canopy,['Skirt'])]:
            for k in types:
                for mesh in sorted(path.glob('SM_'+k+'*.bin')):
                    v,_=load(mesh);p=v[:,:3 if k=='Skarn' else 2];self.lib[mesh.stem]=np.linalg.norm(p,axis=1).max()+.005
    def band(self,length,inner,outer,spread,cluster=1,span=(16.,1308.),level=.38,near_ropes=False):
        r=self.r;t=self.t
        k=np.searchsorted(t.s,r.uniform(*span,length));w=r.uniform(inner,outer,length)*r.choice([-1.,1.],length)
        seeds=t.plan[k]+w[:,None]*t.right[k]
        if cluster>1:seeds=seeds.repeat(cluster,axis=0)
        p=seeds+r.normal(0.,spread,seeds.shape);u,idx=t.kd.query(p);arc=t.s[idx]
        mask=(u>inner)&(p[:,1]>20.4)&(u<outer+spread*1.65)&(arc>span[0]-.12)&(arc<span[1])
        if not near_ropes:mask&=t.gully[idx]<.5
        else:mask&=(t.gully[idx]<.3)|(u>1.65)
        mask&=(arc<1304.)|(u>1.45)
        p=p[mask];u=u[mask];idx=idx[mask];h,n=self.f.field.surface(p)
        for xy,d,k,z,N in zip(p,u,idx,h,n):
            if not np.isfinite(z) or N[2]<level:continue
            v=t.plan[k]-xy;yield xy,d,k,z,N,np.rad2deg(np.arctan2(v[1],v[0]))
    def stone(self):
        f=self.f;r=self.r;t=self.t
        for lo,hi,n in [(1.88,12.4,1478),(.74,4.7,1356),(.62,2.4,1839)]:
            for xy,d,k,h,normal,aim in self.band(n,lo,hi,.57,cluster=2,near_ropes=True):
                s=t.s[k];talus=.38+.25*np.sin(.092*s)+.17*np.sin(.38*s)+.22*smooth(235.,720.,s)
                if abs(s-225.)<12. or t.gully[k]>.05:talus=.97
                if r.random()>talus:continue
                idx=r.integers(7);name='SM_Skarn%d'%idx
                reach=min((d-.562)/self.lib[name],(hi-1.6)*r.uniform(.185,.52))
                if reach<.133:continue
                scale=reach*r.uniform(.387,.98)
                axes=scale*np.r_[r.uniform(.83,1.),r.uniform(.65,.97),r.uniform(.58,1.)]
                if not f.reserve(xy,.273*scale):continue
                bearing=r.uniform(-43,43)+23.*np.sin(.041*s)+.37*aim
                pitch,roll=align(normal,bearing)
                f.add(name,[*xy,h-.123*axes[2]],bearing,axes,pitch*.68+r.uniform(-11.,11.),roll*.57+r.uniform(-9.,9.),
                      cull=183 if scale>.96 else 72,shadow=True,trace=scale>.39 and d<6.,radius=scale*.68 if scale>.285 else 0.)
    def gardens(self):
        f=self.f;r=self.r;t=self.t
        # Open patches of pear on the lee side; no rows, no red bells below the rock.
        for plant,count,span,lo,hi,group,limit in [('Pad',136,(23.,448.),1.81,6.6,3,200),('Bell',103,(920.,1295.),1.52,4.51,2,31),('Skirt',2456,(17.,1298.),1.24,10.7,4,5110),('Tussock',3204,(16.,1307.),.937,6.9,3,4630)]:
            placed=0
            for xy,d,k,z,N,aim in self.band(count,lo,hi,.75,group,span,level=.822 if plant=='Pad'else .72,near_ropes=True):
                if placed>=limit:break
                s=t.s[k];elev=smooth(72.,186.,z)
                if plant=='Pad' and (z>=50. or (s>82. and r.random()<.673)):continue
                if plant=='Bell' and z<122.:continue
                if (plant=='Skirt' and r.random()<.2+.49*elev) or (plant=='Tussock' and r.random()<.49-.365*elev):continue
                family=r.integers(4 if plant=='Skirt'else 2);key=f'SM_{plant}{family}';size=r.uniform(.71,1.19)
                if plant=='Skirt':size*=r.uniform(.65,1.54)
                if plant=='Tussock':size*=r.uniform(.62,1.1)
                reach=size*self.lib[key]
                if d-reach<.51 or not f.reserve(xy,reach*(.405 if plant=='Tussock' else .58)):continue
                a=aim+r.uniform(53.,127.) if plant in ('Bell','Pad') else (r.normal(109.,33.) if plant=='Tussock' else r.uniform(-166,169))
                pitch,roll=align(N,a);tilt=.846 if plant=='Tussock'else .24
                f.add(key,[*xy,z-size*(.022 if plant=='Tussock'else .044)],a,size,tilt*pitch,tilt*roll,cull=34 if plant=='Tussock'else 77,
                      shadow=True,trace=plant in ('Pad','Bell'),radius=.34*size if plant=='Pad' else 0.)
                placed+=1
    def ground(self):
        r=self.r;f=self.f;t=self.t
        # Landward tangents. Keep fallen leaves in mats swept around roots,
        # thin sheaves on the brighter side, nests of spalls on the bends.
        for tag,num,cluster,lo,hi,jitter in [('Hay',4786,6,.68,5.1,.33),('Pumice',4268,3,.13,2.62,.26),('CurlDuff',3651,4,.34,3.8,.29),('Brush',2067,2,.61,4.5,.57)]:
            for xy,d,k,z,N,aim in self.band(num,lo,hi,jitter,cluster,level=.68):
                s=t.s[k];weather=.51+.24*np.sin(.143*s+.59*xy[1])+.21*np.sin(.163*xy[0])+.11*np.cos(.925*s)
                mountain=smooth(395.,982.,s)
                if tag=='Hay':
                    if r.random()>.43+.41*mountain+.39*(weather-.46):continue
                    pitch0=.019;size=r.uniform(.42,1.28);angle=r.normal(136.,48.)
                else:
                    if tag!='Pumice' and r.random()<.18+.67*mountain:continue
                    if tag=='Pumice' and d<.4 and r.random()<.66:continue
                    pitch0=.0038 if tag=='Pumice'else .0061
                    size=r.uniform(.52,1.21) if d>.45 else r.uniform(.37,.69);angle=r.uniform(-155.,191.)
                pitch,roll=align(N,angle)
                f.add('SM_'+tag+str(r.integers(3)),[*xy,z-pitch0*size],angle,size,pitch,roll,cull=33 if tag=='Hay'else 23,shadow=tag!='CurlDuff')
    def compile(self,out):
        self.f.marks();self.f.canopy();self.stone();self.gardens();self.ground();cover(self.f);self.f.write(out)

if __name__=='__main__':
    out,bed,plants,rocks,shrubs=map(Path,sys.argv[1:]);Habitat(bed,plants,rocks,shrubs).compile(out)
